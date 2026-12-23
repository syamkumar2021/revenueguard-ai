"""
Seed script for RevenueGuard AI – Phase 2 / Phase 3

Creates the canonical Acme Corp scenario + additional leakage cases.
Safe to run multiple times (idempotent checks).

Usage (Docker):
    docker compose exec backend python scripts_seed_data.py
"""

import asyncio
import logging
from datetime import date, datetime, timezone
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.logging import setup_logging
from app.db.models import (
    Contract,
    ContractClause,
    Customer,
    Invoice,
    InvoiceLine,
    RevenueActual,
    RevenueExpectation,
    RevenueVariance,
    UsageRecord,
)
from app.db.models.enums import (
    ClauseType,
    ContractStatus,
    InvoiceStatus,
    VarianceStatus,
)
from app.db.session import AsyncSessionLocal
from app.services.variance_engine import calculate_expected_from_base, calculate_variance

setup_logging()
logger = logging.getLogger(__name__)


async def get_or_create_customer(session: AsyncSession, name: str, industry: str) -> Customer:
    result = await session.execute(select(Customer).where(Customer.name == name))
    customer = result.scalar_one_or_none()
    if customer:
        return customer

    customer = Customer(name=name, industry=industry, status="active")
    session.add(customer)
    await session.flush()
    logger.info("Created customer: %s", name)
    return customer


async def seed_acme_scenario(session: AsyncSession) -> None:
    """
    Canonical scenario:
    Contract base $1,000,000 + 5% escalation from July 2026
    → Expected $1,050,000
    Billing still uses old price → Actual $1,000,000
    → Variance $50,000
    """
    customer = await get_or_create_customer(session, "Acme Corp", "Technology")

    result = await session.execute(
        select(Contract).where(Contract.contract_number == "CNT-2026-0012")
    )
    contract = result.scalar_one_or_none()

    if not contract:
        contract = Contract(
            customer_id=customer.id,
            contract_number="CNT-2026-0012",
            start_date=date(2025, 7, 1),
            end_date=date(2028, 6, 30),
            base_amount=Decimal("1000000.00"),
            currency="USD",
            status=ContractStatus.ACTIVE,
        )
        session.add(contract)
        await session.flush()

        clause = ContractClause(
            contract_id=contract.id,
            clause_type=ClauseType.ESCALATION,
            value="5",
            effective_from=date(2026, 7, 1),
            description="Annual subscription fee shall increase by five percent beginning July 1, 2026.",
            raw_text="The annual subscription fee shall increase by five percent beginning July 1, 2026.",
        )
        session.add(clause)

        base_clause = ContractClause(
            contract_id=contract.id,
            clause_type=ClauseType.BASE_PRICE,
            value="1000000",
            effective_from=date(2025, 7, 1),
            description="Base annual subscription fee",
            raw_text="Base annual subscription fee is One Million US Dollars ($1,000,000).",
        )
        session.add(base_clause)
        logger.info("Created contract CNT-2026-0012 with escalation clause")

    period_start = date(2026, 7, 1)
    period_end = date(2027, 6, 30)

    expected_amount = calculate_expected_from_base(
        base_amount=Decimal("1000000.00"),
        escalation_pct=Decimal("5"),
    )
    actual_amount = Decimal("1000000.00")

    result = await session.execute(
        select(RevenueExpectation).where(
            RevenueExpectation.contract_id == contract.id,
            RevenueExpectation.period_start == period_start,
        )
    )
    expectation = result.scalar_one_or_none()
    if not expectation:
        expectation = RevenueExpectation(
            contract_id=contract.id,
            period_start=period_start,
            period_end=period_end,
            expected_amount=expected_amount,
            notes="Base $1M + 5% escalation",
        )
        session.add(expectation)
        await session.flush()

    result = await session.execute(
        select(RevenueActual).where(
            RevenueActual.contract_id == contract.id,
            RevenueActual.period_start == period_start,
        )
    )
    actual = result.scalar_one_or_none()
    if not actual:
        actual = RevenueActual(
            contract_id=contract.id,
            period_start=period_start,
            period_end=period_end,
            actual_amount=actual_amount,
            source="invoice",
        )
        session.add(actual)
        await session.flush()

        invoice = Invoice(
            contract_id=contract.id,
            invoice_number="INV-2026-ACME-001",
            invoice_date=date(2026, 7, 5),
            total_amount=actual_amount,
            status=InvoiceStatus.ISSUED,
        )
        session.add(invoice)
        await session.flush()

        line = InvoiceLine(
            invoice_id=invoice.id,
            description="Annual Subscription (old price – escalation not applied)",
            quantity=Decimal("1"),
            unit_price=actual_amount,
            line_amount=actual_amount,
        )
        session.add(line)

    result = await session.execute(
        select(RevenueVariance).where(
            RevenueVariance.contract_id == contract.id,
            RevenueVariance.expectation_id == expectation.id,
        )
    )
    variance = result.scalar_one_or_none()
    if not variance:
        result_obj = calculate_variance(
            contract_id=contract.id,
            period_start=period_start,
            period_end=period_end,
            expected_amount=expected_amount,
            actual_amount=actual_amount,
            notes="Missed price escalation – billing system still using old rate",
        )
        variance = RevenueVariance(
            contract_id=contract.id,
            expectation_id=expectation.id,
            actual_id=actual.id,
            variance_amount=result_obj.variance_amount,
            variance_pct=result_obj.variance_pct,
            severity=result_obj.severity,
            status=VarianceStatus.DETECTED,
            notes=result_obj.notes,
        )
        session.add(variance)
        logger.info(
            "Created variance for Acme Corp: $%s (%s)",
            result_obj.variance_amount,
            result_obj.severity.value,
        )


async def seed_additional_scenarios(session: AsyncSession) -> None:
    """Additional realistic leakage scenarios."""

    # Scenario B – Unbilled Usage
    customer_b = await get_or_create_customer(session, "Globex Industries", "Manufacturing")
    result = await session.execute(
        select(Contract).where(Contract.contract_number == "CNT-2026-0045")
    )
    contract_b = result.scalar_one_or_none()
    if not contract_b:
        contract_b = Contract(
            customer_id=customer_b.id,
            contract_number="CNT-2026-0045",
            start_date=date(2026, 1, 1),
            end_date=date(2026, 12, 31),
            base_amount=Decimal("100000.00"),
            currency="USD",
            status=ContractStatus.ACTIVE,
        )
        session.add(contract_b)
        await session.flush()

        usage = UsageRecord(
            contract_id=contract_b.id,
            quantity=Decimal("10000"),
            unit="units",
            recorded_at=datetime(2026, 3, 31, tzinfo=timezone.utc),
            source="ERP",
        )
        session.add(usage)

        period_start = date(2026, 1, 1)
        period_end = date(2026, 3, 31)
        expected = Decimal("100000.00")
        actual = Decimal("80000.00")

        expectation = RevenueExpectation(
            contract_id=contract_b.id,
            period_start=period_start,
            period_end=period_end,
            expected_amount=expected,
            notes="10,000 units delivered @ $10",
        )
        session.add(expectation)
        await session.flush()

        actual_rec = RevenueActual(
            contract_id=contract_b.id,
            period_start=period_start,
            period_end=period_end,
            actual_amount=actual,
            source="invoice",
        )
        session.add(actual_rec)
        await session.flush()

        result_obj = calculate_variance(
            contract_id=contract_b.id,
            period_start=period_start,
            period_end=period_end,
            expected_amount=expected,
            actual_amount=actual,
            notes="Unbilled usage – 2,000 units not invoiced",
        )
        variance = RevenueVariance(
            contract_id=contract_b.id,
            expectation_id=expectation.id,
            actual_id=actual_rec.id,
            variance_amount=result_obj.variance_amount,
            variance_pct=result_obj.variance_pct,
            severity=result_obj.severity,
            status=VarianceStatus.DETECTED,
            notes=result_obj.notes,
        )
        session.add(variance)
        logger.info("Created Globex unbilled usage variance: $%s", result_obj.variance_amount)

    # Scenario C – Unauthorized Discount
    customer_c = await get_or_create_customer(session, "Initech Solutions", "Software")
    result = await session.execute(
        select(Contract).where(Contract.contract_number == "CNT-2026-0078")
    )
    contract_c = result.scalar_one_or_none()
    if not contract_c:
        contract_c = Contract(
            customer_id=customer_c.id,
            contract_number="CNT-2026-0078",
            start_date=date(2026, 2, 1),
            end_date=date(2027, 1, 31),
            base_amount=Decimal("90000.00"),
            currency="USD",
            status=ContractStatus.ACTIVE,
        )
        session.add(contract_c)
        await session.flush()

        clause = ContractClause(
            contract_id=contract_c.id,
            clause_type=ClauseType.DISCOUNT,
            value="10",
            effective_from=date(2026, 2, 1),
            description="Authorized discount 10%",
            raw_text="Customer is entitled to a maximum discount of ten percent (10%).",
        )
        session.add(clause)

        period_start = date(2026, 2, 1)
        period_end = date(2026, 2, 28)
        expected = Decimal("90000.00")
        actual = Decimal("80000.00")

        expectation = RevenueExpectation(
            contract_id=contract_c.id,
            period_start=period_start,
            period_end=period_end,
            expected_amount=expected,
            notes="Base after authorized 10% discount",
        )
        session.add(expectation)
        await session.flush()

        actual_rec = RevenueActual(
            contract_id=contract_c.id,
            period_start=period_start,
            period_end=period_end,
            actual_amount=actual,
            source="invoice",
        )
        session.add(actual_rec)
        await session.flush()

        result_obj = calculate_variance(
            contract_id=contract_c.id,
            period_start=period_start,
            period_end=period_end,
            expected_amount=expected,
            actual_amount=actual,
            notes="Unauthorized discount – system applied 20% instead of authorized 10%",
        )
        variance = RevenueVariance(
            contract_id=contract_c.id,
            expectation_id=expectation.id,
            actual_id=actual_rec.id,
            variance_amount=result_obj.variance_amount,
            variance_pct=result_obj.variance_pct,
            severity=result_obj.severity,
            status=VarianceStatus.DETECTED,
            notes=result_obj.notes,
        )
        session.add(variance)
        logger.info("Created Initech unauthorized discount variance: $%s", result_obj.variance_amount)


async def main() -> None:
    logger.info("Starting data seed ...")
    async with AsyncSessionLocal() as session:
        try:
            await seed_acme_scenario(session)
            await seed_additional_scenarios(session)
            await session.commit()
            logger.info("Seed completed successfully")
        except Exception as e:
            await session.rollback()
            logger.exception("Seed failed: %s", e)
            raise


if __name__ == "__main__":
    asyncio.run(main())