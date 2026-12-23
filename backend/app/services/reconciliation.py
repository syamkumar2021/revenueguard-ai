"""
Continuous reconciliation service.

Two ways variance is detected:
1. Event-triggered  – a Kafka event arrives, we reconcile one contract
2. Scheduled / manual – we scan active contracts

The LLM is not used here. Numbers come from the variance engine.
"""

import logging
from datetime import datetime, timezone
from decimal import Decimal
from typing import Any, Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Contract, RevenueActual, RevenueExpectation, RevenueVariance
from app.db.models.enums import ContractStatus, VarianceStatus
from app.kafka.producer import publish_event
from app.kafka.topics import VARIANCE_EVENTS
from app.services.variance_engine import calculate_variance

logger = logging.getLogger(__name__)


async def _latest_expectation(session: AsyncSession, contract_id: int):
    result = await session.execute(
        select(RevenueExpectation)
        .where(RevenueExpectation.contract_id == contract_id)
        .order_by(RevenueExpectation.period_start.desc())
    )
    return result.scalars().first()


async def _latest_actual(session: AsyncSession, contract_id: int):
    result = await session.execute(
        select(RevenueActual)
        .where(RevenueActual.contract_id == contract_id)
        .order_by(RevenueActual.period_start.desc())
    )
    return result.scalars().first()


async def _existing_variance(session: AsyncSession, contract_id: int, expectation_id: int):
    result = await session.execute(
        select(RevenueVariance).where(
            RevenueVariance.contract_id == contract_id,
            RevenueVariance.expectation_id == expectation_id,
        )
    )
    return result.scalar_one_or_none()


async def reconcile_contract(
    session: AsyncSession,
    contract_id: int,
    trigger: str = "manual",
) -> Optional[dict[str, Any]]:
    contract_result = await session.execute(
        select(Contract).where(Contract.id == contract_id)
    )
    contract = contract_result.scalar_one_or_none()
    if contract is None:
        logger.warning("Reconcile skipped. Contract %s not found", contract_id)
        return None

    expectation = await _latest_expectation(session, contract_id)
    actual = await _latest_actual(session, contract_id)

    if expectation is None or actual is None:
        logger.info(
            "Reconcile skipped for contract %s. Missing expectation or actual",
            contract.contract_number,
        )
        return {
            "contract_id": contract_id,
            "contract_number": contract.contract_number,
            "status": "skipped",
            "reason": "missing_expectation_or_actual",
        }

    calc = calculate_variance(
        contract_id=contract.id,
        period_start=expectation.period_start,
        period_end=expectation.period_end,
        expected_amount=expectation.expected_amount,
        actual_amount=actual.actual_amount,
        notes=f"Reconciled via {trigger}",
    )

    existing = await _existing_variance(session, contract.id, expectation.id)
    if existing is None:
        prior = await session.execute(
            select(RevenueVariance)
            .where(
                RevenueVariance.contract_id == contract.id,
                RevenueVariance.status.in_(
                    [
                        VarianceStatus.DETECTED,
                        VarianceStatus.INVESTIGATING,
                        VarianceStatus.PENDING_APPROVAL,
                    ]
                ),
            )
            .order_by(RevenueVariance.id.desc())
        )
        existing = prior.scalars().first()
    if calc.variance_amount == Decimal("0.00") and existing is None:
        return {
            "contract_id": contract.id,
            "contract_number": contract.contract_number,
            "status": "ok",
            "variance_amount": "0.00",
        }
    if existing is not None and existing.status in {
        VarianceStatus.RECOVERED,
        VarianceStatus.REJECTED,
        VarianceStatus.APPROVED,
        VarianceStatus.CLOSED,
    }:
        if calc.variance_amount <= Decimal("0.00"):
            existing.variance_amount = Decimal("0.00")
            existing.variance_pct = Decimal("0.00")
            await session.commit()
            return {
                "contract_id": contract.id,
                "contract_number": contract.contract_number,
                "status": "ok",
                "variance_id": existing.id,
                "variance_amount": "0.00",
                "reason": "already_adjusted",
            }

    created = False
    if existing is None:
        existing = RevenueVariance(
            contract_id=contract.id,
            expectation_id=expectation.id,
            actual_id=actual.id,
            variance_amount=calc.variance_amount,
            variance_pct=calc.variance_pct,
            severity=calc.severity,
            status=VarianceStatus.DETECTED,
            notes=calc.notes,
        )
        session.add(existing)
        await session.flush()
        created = True
        logger.info("New variance detected for %s: %s", contract.contract_number, calc.variance_amount)
    else:
        existing.variance_amount = calc.variance_amount
        existing.variance_pct = calc.variance_pct
        existing.severity = calc.severity
        existing.actual_id = actual.id
        if existing.status == VarianceStatus.CLOSED:
            existing.status = VarianceStatus.DETECTED
        logger.info("Variance updated for %s: %s", contract.contract_number, calc.variance_amount)

    event = {
        "event_type": "variance.detected" if created else "variance.updated",
        "variance_id": existing.id,
        "contract_id": contract.id,
        "contract_number": contract.contract_number,
        "expected_amount": str(calc.expected_amount),
        "actual_amount": str(calc.actual_amount),
        "variance_amount": str(calc.variance_amount),
        "severity": calc.severity.value,
        "trigger": trigger,
        "detected_at": datetime.now(timezone.utc).isoformat(),
    }
    await publish_event(VARIANCE_EVENTS, event, key=str(contract.id))

    return {
        "contract_id": contract.id,
        "contract_number": contract.contract_number,
        "status": "created" if created else "updated",
        "variance_id": existing.id,
        "variance_amount": str(calc.variance_amount),
        "severity": calc.severity.value,
    }


async def reconcile_all_active_contracts(
    session: AsyncSession,
    trigger: str = "scheduled",
) -> list[dict[str, Any]]:
    result = await session.execute(
        select(Contract).where(Contract.status == ContractStatus.ACTIVE)
    )
    contracts = result.scalars().all()
    logger.info("Scheduled reconciliation started. Active contracts: %s", len(contracts))

    results: list[dict[str, Any]] = []
    for contract in contracts:
        item = await reconcile_contract(session, contract.id, trigger=trigger)
        if item is not None:
            results.append(item)
    return results


async def handle_incoming_event(topic: str, event: dict[str, Any]) -> None:
    contract_id = event.get("contract_id")
    if contract_id is None:
        logger.warning("Ignored event from %s. No contract_id", topic)
        return

    from app.db.session import AsyncSessionLocal

    async with AsyncSessionLocal() as session:
        try:
            await reconcile_contract(
                session=session,
                contract_id=int(contract_id),
                trigger=f"event:{event.get('event_type', topic)}",
            )
            await session.commit()
        except Exception:
            await session.rollback()
            logger.exception("Event reconciliation failed for contract_id=%s", contract_id)
            raise