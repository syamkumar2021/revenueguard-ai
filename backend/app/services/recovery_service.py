"""
Recovery execution service.

Runs only after a human has approved the recommendation.
Creates a billing adjustment, posts a mock ERP update, writes an audit event,
and marks the variance as recovered.
"""

import logging
import asyncio
from datetime import datetime, timezone
from typing import Optional
from decimal import Decimal
from app.db.models import Contract, RevenueActual, RevenueExpectation, RevenueVariance

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.db.models import RevenueVariance
from app.db.models.enums import RecoveryStatus, VarianceStatus
from app.db.models.investigation import AuditEvent, RecoveryAction
from app.kafka.producer import publish_event
from app.mocks.billing import create_adjustment_invoice
from app.mocks.erp import post_revenue_adjustment
from app.services.notification import notify
from app.db.models import RevenueActual, RevenueVariance

logger = logging.getLogger(__name__)
RECOVERY_EVENTS = "recovery-events"


async def execute_recovery(session: AsyncSession, recovery_id: int) -> RecoveryAction:
    result = await session.execute(
        select(RecoveryAction)
        .options(selectinload(RecoveryAction.investigation))
        .where(RecoveryAction.id == recovery_id)
    )
    recovery = result.scalar_one_or_none()
    if recovery is None:
        raise ValueError("Recovery action not found")

    if recovery.status == RecoveryStatus.EXECUTED:
        return recovery

    if recovery.status != RecoveryStatus.APPROVED:
        raise ValueError("Recovery action is not approved")

    investigation = recovery.investigation
    variance_result = await session.execute(
        select(RevenueVariance).where(RevenueVariance.id == investigation.variance_id)
    )
    variance = variance_result.scalar_one()

    invoice = await create_adjustment_invoice(
        session=session,
        contract_id=variance.contract_id,
        amount=recovery.recommended_amount,
        description=recovery.description or "RevenueGuard approved billing adjustment",
    )

    erp_result = await post_revenue_adjustment(
        contract_id=variance.contract_id,
        amount=recovery.recommended_amount,
        reference=invoice.invoice_number,
    )

        # Close the leak only. Do not add the fee on top of the old bill.
    if variance.expectation_id:
        expectation = await session.get(RevenueExpectation, variance.expectation_id)
        if expectation is not None and variance.actual_id:
            actual_row = await session.get(RevenueActual, variance.actual_id)
            if actual_row is not None:
                actual_row.actual_amount = expectation.expected_amount
    variance.variance_amount = Decimal("0.00")

    recovery.status = RecoveryStatus.EXECUTED
    recovery.executed_at = datetime.now(timezone.utc)
    variance.status = VarianceStatus.RECOVERED

    session.add(
        AuditEvent(
            entity_type="recovery_action",
            entity_id=recovery.id,
            action="recovery.executed",
            actor="system",
            details=(
                f"Adjustment invoice {invoice.invoice_number} created for "
                f"{recovery.recommended_amount}. ERP status={erp_result['status']}"
            ),
        )
    )
    await session.commit()

    customer_name = "Customer"
    contract_number = f"Contract {variance.contract_id}"
    contract_row = await session.get(Contract, variance.contract_id)
    if contract_row is not None:
        contract_number = contract_row.contract_number
        if contract_row.customer_id:
            from app.db.models import Customer
            customer_row = await session.get(Customer, contract_row.customer_id)
            if customer_row is not None:
                customer_name = customer_row.name

    event = {
        "event_type": "recovery.executed",
        "recovery_id": recovery.id,
        "variance_id": variance.id,
        "contract_id": variance.contract_id,
        "customer_name": customer_name,
        "contract_number": contract_number,
        "amount": str(recovery.recommended_amount),
        "invoice_number": invoice.invoice_number,
    }
    try:
        await asyncio.wait_for(publish_event(RECOVERY_EVENTS, event, key=str(variance.contract_id)), timeout=2)
    except Exception as e:
        logger.warning("Could not publish recovery event: %s", e)

    try:
        await asyncio.wait_for(notify("recovery.completed", event), timeout=2)
    except Exception as e:
        logger.warning("Recovery mail skipped: %s", e)

    try:
        await notify("recovery.completed", event)
    except Exception as e:
        logger.warning("Recovery mail failed: %s", e)
    logger.info("Recovery %s executed. Invoice %s", recovery.id, invoice.invoice_number)

    return recovery

async def get_recovery(session: AsyncSession, recovery_id: int) -> Optional[RecoveryAction]:
    result = await session.execute(
        select(RecoveryAction).where(RecoveryAction.id == recovery_id)
    )
    return result.scalar_one_or_none()