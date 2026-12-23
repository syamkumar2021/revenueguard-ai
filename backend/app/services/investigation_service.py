"""
Start investigations, run the LangGraph workflow, and apply HITL decisions.
"""

import logging
from datetime import datetime, timezone
from decimal import Decimal
from typing import Optional

from app.services.notification import notify
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.agents.graph import investigation_graph
from app.db.models import Contract, RevenueExpectation, RevenueVariance
from app.db.models.enums import (
    ApprovalDecision,
    InvestigationStatus,
    RecoveryStatus,
    VarianceStatus,
)
from app.db.models.investigation import Approval, Investigation, RecoveryAction
from app.kafka.producer import publish_event
from app.schemas.investigation import InvestigationDetail
from app.services.recovery_service import execute_recovery

logger = logging.getLogger(__name__)


async def _variance_context(session: AsyncSession, variance: RevenueVariance) -> dict:
    contract = variance.contract
    customer_name = contract.customer.name if contract and contract.customer else "Unknown"
    contract_number = contract.contract_number if contract else "UNKNOWN"

    expected_amount = Decimal("0.00")
    actual_amount = Decimal("0.00")
    if variance.expectation_id:
        result = await session.execute(
            select(RevenueExpectation).where(RevenueExpectation.id == variance.expectation_id)
        )
        expectation = result.scalar_one_or_none()
        if expectation:
            expected_amount = expectation.expected_amount
            actual_amount = expected_amount - variance.variance_amount

    return {
        "customer_name": customer_name,
        "contract_number": contract_number,
        "contract_id": variance.contract_id,
        "expected_amount": str(expected_amount),
        "actual_amount": str(actual_amount),
        "variance_amount": str(variance.variance_amount),
        "notes": variance.notes or "",
    }


async def start_investigation(session: AsyncSession, variance_id: int) -> Investigation:
    result = await session.execute(
        select(RevenueVariance)
        .options(selectinload(RevenueVariance.contract).selectinload(Contract.customer))
        .where(RevenueVariance.id == variance_id)
    )
    variance = result.scalar_one_or_none()
    if variance is None:
        raise ValueError("Variance not found")

    if variance.status in {
        VarianceStatus.PENDING_APPROVAL,
        VarianceStatus.APPROVED,
        VarianceStatus.REJECTED,
        VarianceStatus.RECOVERED,
        VarianceStatus.CLOSED,
        VarianceStatus.INVESTIGATING,
    }:
        latest = await get_latest_for_variance(session, variance.id)
        if latest is not None:
            logger.info("Reuse investigation %s for variance %s", latest.id, variance.id)
            return latest

    investigation = Investigation(
        variance_id=variance.id,
        status=InvestigationStatus.IN_PROGRESS,
        started_at=datetime.now(timezone.utc),
    )
    session.add(investigation)
    variance.status = VarianceStatus.INVESTIGATING
    await session.flush()

    context = await _variance_context(session, variance)
    await session.commit()

    initial_state = {
        "investigation_id": investigation.id,
        "variance_id": variance.id,
        **context,
        "status": "started",
    }

    logger.info("Starting LangGraph investigation %s for variance %s", investigation.id, variance_id)
    final_state = await investigation_graph.ainvoke(initial_state)

    result = await session.execute(
        select(Investigation).where(Investigation.id == investigation.id)
    )
    investigation = result.scalar_one()

    investigation.root_cause = final_state.get("root_cause")
    investigation.confidence = (
        Decimal(str(final_state["confidence"])) if final_state.get("confidence") is not None else None
    )
    investigation.status = InvestigationStatus.COMPLETED
    investigation.completed_at = datetime.now(timezone.utc)

    recommendation = final_state.get("recommendation") or {}
    recovery = RecoveryAction(
        investigation_id=investigation.id,
        recommended_amount=Decimal(
            str(recommendation.get("recommended_amount") or variance.variance_amount)
        ),
        action_type=recommendation.get("action_type", "billing_adjustment"),
        description=recommendation.get("description"),
        status=RecoveryStatus.PROPOSED,
    )
    session.add(recovery)

    variance.status = VarianceStatus.PENDING_APPROVAL
    await session.commit()

    try:
        await publish_event(
            "investigation-events",
            {
                "event_type": "investigation.completed",
                "investigation_id": investigation.id,
                "variance_id": variance.id,
                "root_cause": investigation.root_cause,
            },
            key=str(variance.id),
        )
    except Exception as e:
            logger.warning("Could not publish investigation event: %s", e)

    try:
        await notify(
            "investigation.completed",
            {
                "investigation_id": investigation.id,
                "variance_id": variance.id,
                "root_cause": investigation.root_cause,
                "customer_name": context.get("customer_name"),
                "contract_number": context.get("contract_number"),
                "expected_amount": context.get("expected_amount"),
                "actual_amount": context.get("actual_amount"),
                "variance_amount": context.get("variance_amount"),
            },
        )
    except Exception as e:
        logger.warning("Approval-needed mail failed: %s", e)

    return investigation


async def get_investigation(session: AsyncSession, investigation_id: int) -> Optional[Investigation]:
    result = await session.execute(
        select(Investigation)
        .options(
            selectinload(Investigation.evidence_items),
            selectinload(Investigation.agent_executions),
            selectinload(Investigation.recovery_actions),
        )
        .where(Investigation.id == investigation_id)
    )
    return result.scalar_one_or_none()


async def get_latest_for_variance(session: AsyncSession, variance_id: int):
    result = await session.execute(
        select(Investigation)
        .options(
            selectinload(Investigation.evidence_items),
            selectinload(Investigation.agent_executions),
            selectinload(Investigation.recovery_actions),
        )
        .where(Investigation.variance_id == variance_id)
        .order_by(Investigation.id.desc())
    )
    return result.scalars().first()


def to_detail(investigation: Investigation) -> InvestigationDetail:
    return InvestigationDetail(
        id=investigation.id,
        variance_id=investigation.variance_id,
        status=investigation.status,
        root_cause=investigation.root_cause,
        confidence=investigation.confidence,
        started_at=investigation.started_at,
        completed_at=investigation.completed_at,
        evidence=investigation.evidence_items,
        agent_runs=investigation.agent_executions,
        recovery_actions=investigation.recovery_actions,
    )


async def apply_decision(
    session: AsyncSession,
    investigation_id: int,
    decision: ApprovalDecision,
    decided_by: str,
    comments: Optional[str] = None,
) -> Investigation:
    investigation = await get_investigation(session, investigation_id)
    if investigation is None:
        raise ValueError("Investigation not found")

    recovery = investigation.recovery_actions[-1] if investigation.recovery_actions else None
    if recovery is None:
        raise ValueError("No recovery action to approve")

    session.add(
        Approval(
            recovery_action_id=recovery.id,
            decision=decision,
            decided_by=decided_by,
            comments=comments,
        )
    )

    variance_result = await session.execute(
        select(RevenueVariance).where(RevenueVariance.id == investigation.variance_id)
    )
    variance = variance_result.scalar_one()

    if decision == ApprovalDecision.APPROVE:
        recovery.status = RecoveryStatus.APPROVED
        variance.status = VarianceStatus.APPROVED
        await session.commit()
        # One place only: execute + recovery mail. Frontend must not call /execute again.
        await execute_recovery(session=session, recovery_id=recovery.id)
        return investigation
    elif decision == ApprovalDecision.REJECT:
        recovery.status = RecoveryStatus.REJECTED
        variance.status = VarianceStatus.REJECTED
    else:
        variance.status = VarianceStatus.INVESTIGATING

    await session.commit()
    return investigation