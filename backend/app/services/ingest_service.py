"""
Idempotent ingest of seed / operational records through the API.
"""

from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from sqlalchemy import delete, select

from app.db.models.investigation import (
    AgentExecution,
    Approval,
    AuditEvent,
    Evidence,
    Investigation,
    RecoveryAction,
)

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
from app.db.models.enums import ClauseType, ContractStatus, InvoiceStatus, VarianceStatus
from app.services.variance_engine import calculate_variance


def _money(value) -> Decimal:
    return Decimal(str(value))


def _as_date(value) -> date:
    if isinstance(value, date) and not isinstance(value, datetime):
        return value
    return date.fromisoformat(str(value)[:10])


def _as_datetime(value) -> datetime:
    if isinstance(value, datetime):
        return value
    text = str(value).replace("Z", "+00:00")
    return datetime.fromisoformat(text)


async def _get_contract(session: AsyncSession, contract_number: str) -> Contract | None:
    result = await session.execute(select(Contract).where(Contract.contract_number == contract_number))
    return result.scalar_one_or_none()


async def ingest_customers(session: AsyncSession, items: list[dict]) -> list[dict]:
    created = []
    for item in items:
        name = item["name"]
        result = await session.execute(select(Customer).where(Customer.name == name))
        row = result.scalar_one_or_none()
        if row is None:
            row = Customer(name=name, industry=item.get("industry"), status=item.get("status", "active"))
            session.add(row)
            await session.flush()
            action = "created"
        else:
            action = "exists"
        created.append({"id": row.id, "name": row.name, "action": action})
    return created


async def ingest_contracts(session: AsyncSession, items: list[dict]) -> list[dict]:
    created = []
    for item in items:
        number = item["contract_number"]
        result = await session.execute(select(Contract).where(Contract.contract_number == number))
        row = result.scalar_one_or_none()
        if row is None:
            customer_result = await session.execute(select(Customer).where(Customer.name == item["customer_name"]))
            customer = customer_result.scalar_one_or_none()
            if customer is None:
                created.append({"contract_number": number, "action": "skipped", "reason": "customer not found"})
                continue
            row = Contract(
                customer_id=customer.id,
                contract_number=number,
                start_date=_as_date(item["start_date"]),
                end_date=_as_date(item["end_date"]) if item.get("end_date") else None,
                base_amount=_money(item["base_amount"]),
                currency=item.get("currency", "USD"),
                status=ContractStatus(item.get("status", "active")),
            )
            session.add(row)
            await session.flush()
            action = "created"
        else:
            action = "exists"
        created.append({"id": row.id, "contract_number": row.contract_number, "action": action})
    return created


async def ingest_clauses(session: AsyncSession, items: list[dict]) -> list[dict]:
    created = []
    for item in items:
        contract = await _get_contract(session, item["contract_number"])
        if contract is None:
            created.append({"contract_number": item["contract_number"], "action": "skipped", "reason": "contract not found"})
            continue
        clause_type = ClauseType(item["clause_type"])
        result = await session.execute(
            select(ContractClause).where(
                ContractClause.contract_id == contract.id,
                ContractClause.clause_type == clause_type,
                ContractClause.value == str(item.get("value", "")),
            )
        )
        row = result.scalar_one_or_none()
        if row is None:
            row = ContractClause(
                contract_id=contract.id,
                clause_type=clause_type,
                value=str(item.get("value", "")),
                effective_from=_as_date(item["effective_from"]) if item.get("effective_from") else None,
                description=item.get("description"),
                raw_text=item.get("raw_text"),
            )
            session.add(row)
            await session.flush()
            action = "created"
        else:
            action = "exists"
        created.append({"id": row.id, "clause_type": clause_type.value, "action": action})
    return created


async def ingest_usage(session: AsyncSession, items: list[dict]) -> list[dict]:
    created = []
    for item in items:
        contract = await _get_contract(session, item["contract_number"])
        if contract is None:
            created.append({"contract_number": item["contract_number"], "action": "skipped", "reason": "contract not found"})
            continue
        recorded_at = _as_datetime(item["recorded_at"])
        result = await session.execute(
            select(UsageRecord).where(
                UsageRecord.contract_id == contract.id,
                UsageRecord.recorded_at == recorded_at,
                UsageRecord.quantity == _money(item["quantity"]),
            )
        )
        row = result.scalar_one_or_none()
        if row is None:
            row = UsageRecord(
                contract_id=contract.id,
                quantity=_money(item["quantity"]),
                unit=item.get("unit", "units"),
                recorded_at=recorded_at,
                source=item.get("source", "ERP"),
            )
            session.add(row)
            await session.flush()
            action = "created"
        else:
            action = "exists"
        created.append({"id": row.id, "contract_number": item["contract_number"], "action": action})
    return created


async def ingest_invoices(session: AsyncSession, items: list[dict]) -> list[dict]:
    created = []
    for item in items:
        result = await session.execute(select(Invoice).where(Invoice.invoice_number == item["invoice_number"]))
        row = result.scalar_one_or_none()
        if row is not None:
            created.append({"id": row.id, "invoice_number": row.invoice_number, "action": "exists"})
            continue
        contract = await _get_contract(session, item["contract_number"])
        if contract is None:
            created.append({"invoice_number": item["invoice_number"], "action": "skipped", "reason": "contract not found"})
            continue
        row = Invoice(
            contract_id=contract.id,
            invoice_number=item["invoice_number"],
            invoice_date=_as_date(item["invoice_date"]),
            total_amount=_money(item["total_amount"]),
            status=InvoiceStatus(item.get("status", "issued")),
        )
        session.add(row)
        await session.flush()
        for line in item.get("lines", []):
            session.add(
                InvoiceLine(
                    invoice_id=row.id,
                    description=line.get("description", "Invoice line"),
                    quantity=_money(line.get("quantity", 1)),
                    unit_price=_money(line.get("unit_price", item["total_amount"])),
                    line_amount=_money(line.get("line_amount", item["total_amount"])),
                )
            )
        created.append({"id": row.id, "invoice_number": row.invoice_number, "action": "created"})
    return created


async def ingest_periods(session: AsyncSession, items: list[dict]) -> list[dict]:
    """Store Expected + Actual only. Do not open variance cases here."""
    created = []
    for item in items:
        contract = await _get_contract(session, item["contract_number"])
        if contract is None:
            created.append(
                {
                    "contract_number": item["contract_number"],
                    "action": "skipped",
                    "reason": "contract not found",
                }
            )
            continue

        period_start = _as_date(item["period_start"])
        period_end = _as_date(item["period_end"])
        expected_amount = _money(item["expected_amount"])
        actual_amount = _money(item["actual_amount"])

        result = await session.execute(
            select(RevenueExpectation).where(
                RevenueExpectation.contract_id == contract.id,
                RevenueExpectation.period_start == period_start,
            )
        )
        expectation = result.scalar_one_or_none()
        if expectation is None:
            expectation = RevenueExpectation(
                contract_id=contract.id,
                period_start=period_start,
                period_end=period_end,
                expected_amount=expected_amount,
                notes=item.get("expected_notes"),
            )
            session.add(expectation)
            await session.flush()
        else:
            expectation.expected_amount = expected_amount
            expectation.period_end = period_end

        result = await session.execute(
            select(RevenueActual).where(
                RevenueActual.contract_id == contract.id,
                RevenueActual.period_start == period_start,
            )
        )
        actual = result.scalar_one_or_none()
        if actual is None:
            actual = RevenueActual(
                contract_id=contract.id,
                period_start=period_start,
                period_end=period_end,
                actual_amount=actual_amount,
                source=item.get("source", "invoice"),
            )
            session.add(actual)
            await session.flush()
        else:
            actual.actual_amount = actual_amount
            actual.period_end = period_end
            actual.source = item.get("source", actual.source or "invoice")

        created.append(
            {
                "contract_number": item["contract_number"],
                "expected_amount": str(expected_amount),
                "actual_amount": str(actual_amount),
                "action": "ledger_only",
            }
        )
    return created


async def ingest_bundle(session: AsyncSession, payload: dict) -> dict:
    return {
        "customers": await ingest_customers(session, payload.get("customers", [])),
        "contracts": await ingest_contracts(session, payload.get("contracts", [])),
        "clauses": await ingest_clauses(session, payload.get("clauses", [])),
        "usage": await ingest_usage(session, payload.get("usage", [])),
        "invoices": await ingest_invoices(session, payload.get("invoices", [])),
        "periods": await ingest_periods(session, payload.get("periods", [])),
    }

async def reset_demo_ledger(session: AsyncSession) -> dict:
    """Wipe operational rows so demo ingest can be replayed cleanly."""
    for model in (
        Approval,
        AuditEvent,
        AgentExecution,
        Evidence,
        RecoveryAction,
        Investigation,
        RevenueVariance,
        InvoiceLine,
        Invoice,
        RevenueActual,
        RevenueExpectation,
        UsageRecord,
        ContractClause,
    ):
        await session.execute(delete(model))
    await session.commit()
    return {"cleared": True}