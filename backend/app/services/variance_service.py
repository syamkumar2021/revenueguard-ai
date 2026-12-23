"""
Async database queries for variances and dashboard KPIs.

This layer only reads/writes data. Money math stays in variance_engine.py.
"""

import logging
from decimal import Decimal
from typing import Optional

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.db.models import Contract, Customer, RevenueExpectation, RevenueVariance
from app.db.models.investigation import RecoveryAction
from app.db.models.enums import RecoveryStatus, VarianceSeverity, VarianceStatus
from app.schemas.variance import (
    DashboardSummary,
    VarianceDetail,
    VarianceListItem,
    VarianceListResponse,
)

logger = logging.getLogger(__name__)


def _recoverable_amount(variance_amount: Decimal) -> Decimal:
    """MVP rule: positive variance is recoverable."""
    amount = variance_amount or Decimal("0.00")
    return amount if amount > 0 else Decimal("0.00")


def _customer_and_contract(variance: RevenueVariance) -> tuple[str, str]:
    customer_name = "Unknown"
    contract_number = "UNKNOWN"
    if variance.contract is not None:
        contract_number = variance.contract.contract_number
        if variance.contract.customer is not None:
            customer_name = variance.contract.customer.name
    return customer_name, contract_number


async def list_variances(
    session: AsyncSession,
    status: Optional[VarianceStatus] = None,
    severity: Optional[VarianceSeverity] = None,
) -> VarianceListResponse:
    """Return all variances, newest first."""
    query = (
        select(RevenueVariance, RevenueExpectation)
        .outerjoin(
            RevenueExpectation,
            RevenueVariance.expectation_id == RevenueExpectation.id,
        )
        .options(selectinload(RevenueVariance.contract).selectinload(Contract.customer))
        .order_by(RevenueVariance.detected_at.desc())
    )

    if status is not None:
        query = query.where(RevenueVariance.status == status)
    if severity is not None:
        query = query.where(RevenueVariance.severity == severity)

    result = await session.execute(query)
    rows = result.all()

    items: list[VarianceListItem] = []
    for variance, expectation in rows:
        customer_name, contract_number = _customer_and_contract(variance)
        expected_amount = expectation.expected_amount if expectation else Decimal("0.00")
        actual_amount = (
            expected_amount - variance.variance_amount
            if expectation
            else Decimal("0.00")
        )

        items.append(
            VarianceListItem(
                id=variance.id,
                customer_name=customer_name,
                contract_number=contract_number,
                variance_amount=variance.variance_amount,
                variance_pct=variance.variance_pct,
                expected_amount=expected_amount,
                actual_amount=actual_amount,
                severity=variance.severity,
                status=variance.status,
                detected_at=variance.detected_at,
                notes=variance.notes,
            )
        )

    return VarianceListResponse(total=len(items), items=items)


async def get_variance_by_id(
    session: AsyncSession,
    variance_id: int,
) -> Optional[VarianceDetail]:
    """Return one variance case, or None if not found."""
    query = (
        select(RevenueVariance, RevenueExpectation)
        .outerjoin(
            RevenueExpectation,
            RevenueVariance.expectation_id == RevenueExpectation.id,
        )
        .options(selectinload(RevenueVariance.contract).selectinload(Contract.customer))
        .where(RevenueVariance.id == variance_id)
    )
    result = await session.execute(query)
    row = result.one_or_none()
    if row is None:
        return None

    variance, expectation = row
    customer_name, contract_number = _customer_and_contract(variance)

    expected_amount = expectation.expected_amount if expectation else Decimal("0.00")
    actual_amount = (
        expected_amount - variance.variance_amount if expectation else Decimal("0.00")
    )
    period_start = expectation.period_start if expectation else None
    period_end = expectation.period_end if expectation else None

    return VarianceDetail(
        id=variance.id,
        customer_name=customer_name,
        contract_number=contract_number,
        variance_amount=variance.variance_amount,
        variance_pct=variance.variance_pct,
        expected_amount=expected_amount,
        actual_amount=actual_amount,
        severity=variance.severity,
        status=variance.status,
        detected_at=variance.detected_at,
        notes=variance.notes,
        contract_id=variance.contract_id,
        period_start=period_start,
        period_end=period_end,
        recoverable_amount=_recoverable_amount(variance.variance_amount),
    )


async def get_dashboard_summary(session: AsyncSession) -> DashboardSummary:
    """Calculate Control Tower KPIs from current database values."""
    customer_count = (
        await session.execute(select(func.count()).select_from(Customer))
    ).scalar_one()
    contract_count = (
        await session.execute(select(func.count()).select_from(Contract))
    ).scalar_one()
    open_statuses = [
        VarianceStatus.DETECTED,
        VarianceStatus.INVESTIGATING,
        VarianceStatus.PENDING_APPROVAL,
    ]
    open_rows = (
        await session.execute(
            select(RevenueVariance)
            .where(RevenueVariance.status.in_(open_statuses))
            .order_by(RevenueVariance.id.desc())
        )
    ).scalars().all()
    latest_by_contract: dict[int, RevenueVariance] = {}
    for row in open_rows:
        latest_by_contract.setdefault(row.contract_id, row)
    open_cases = list(latest_by_contract.values())
    variance_count = len(open_cases)
    revenue_at_risk = sum((row.variance_amount or 0) for row in open_cases)
    recoverable = sum(
        (row.variance_amount or 0)
        for row in open_cases
        if row.variance_amount and row.variance_amount > 0
    )

    revenue_tracked = (
        await session.execute(select(func.coalesce(func.sum(Contract.base_amount), 0)))
    ).scalar_one()

    recovered_query = select(
        func.coalesce(func.sum(RecoveryAction.recommended_amount), 0)
    ).where(RecoveryAction.status == RecoveryStatus.EXECUTED)
    recovered = (await session.execute(recovered_query)).scalar_one()

    logger.info(
        "Dashboard summary calculated: customers=%s contracts=%s variances=%s",
        customer_count,
        contract_count,
        variance_count,
    )

    return DashboardSummary(
        customer_count=int(customer_count or 0),
        contract_count=int(contract_count or 0),
        variance_count=int(variance_count or 0),
        revenue_tracked=Decimal(str(revenue_tracked or 0)),
        revenue_at_risk=Decimal(str(revenue_at_risk or 0)),
        recoverable=Decimal(str(recoverable or 0)),
        recovered=Decimal(str(recovered or 0)),
    )