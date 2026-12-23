"""More unit tests for measured modules still below 80%."""

from datetime import date
from decimal import Decimal
from io import BytesIO

import pytest

from app.agents.state import InvestigationState
from app.core.logging import setup_logging
from app.core.retry import retry_async
from app.db.models.enums import RecoveryStatus, VarianceSeverity
from app.rag.chunking import chunk_text
from app.rag.loaders import extract_text
from app.schemas.investigation import ApprovalRequest, StartInvestigationRequest
from app.schemas.recovery import RecoveryExecuteResponse
from app.schemas.variance import DashboardSummary, VarianceResult
from app.services.variance_engine import calculate_expected_from_base, calculate_severity, calculate_variance


def test_setup_logging_runs():
    setup_logging()


def test_md_loader():
    assert "hello" in extract_text("note.md", b"hello")


def test_unsupported_loader():
    with pytest.raises(ValueError):
        extract_text("virus.exe", b"xx")


def test_docx_loader():
    from docx import Document

    buffer = BytesIO()
    document = Document()
    document.add_paragraph("escalation clause")
    document.save(buffer)
    text = extract_text("contract.docx", buffer.getvalue())
    assert "escalation" in text


def test_xlsx_loader():
    from openpyxl import Workbook

    buffer = BytesIO()
    workbook = Workbook()
    sheet = workbook.active
    sheet.append(["amount", "100"])
    workbook.save(buffer)
    text = extract_text("usage.xlsx", buffer.getvalue())
    assert "amount" in text


def test_chunk_empty():
    assert chunk_text("   ") == []


def test_severity_when_expected_is_zero():
    assert calculate_severity(Decimal("10.00"), Decimal("0")) == VarianceSeverity.LOW


def test_overbilling_is_not_recoverable():
    result = calculate_variance(
        contract_id=2,
        period_start=date(2026, 1, 1),
        period_end=date(2026, 1, 31),
        expected_amount=Decimal("80.00"),
        actual_amount=Decimal("100.00"),
    )
    assert result.variance_amount == Decimal("-20.00")
    assert result.recoverable_amount == Decimal("0.00")


def test_expected_quantity():
    amount = calculate_expected_from_base(Decimal("10.00"), quantity=Decimal("1000"))
    assert amount == Decimal("10000.00")


def test_schemas_build():
    result = VarianceResult(
        contract_id=1,
        period_start=date(2026, 7, 1),
        period_end=date(2027, 6, 30),
        expected_amount=Decimal("1050000.00"),
        actual_amount=Decimal("1000000.00"),
        variance_amount=Decimal("50000.00"),
        variance_pct=Decimal("4.7619"),
        severity=VarianceSeverity.CRITICAL,
        recoverable_amount=Decimal("50000.00"),
    )
    assert result.contract_id == 1

    summary = DashboardSummary(
        customer_count=3,
        contract_count=3,
        variance_count=3,
        revenue_tracked=Decimal("1"),
        revenue_at_risk=Decimal("1"),
        recoverable=Decimal("1"),
        recovered=Decimal("0"),
    )
    assert summary.customer_count == 3
    assert StartInvestigationRequest(variance_id=1).variance_id == 1
    assert ApprovalRequest().decided_by == "finance_manager"
    payload = RecoveryExecuteResponse(
        recovery_id=1,
        status=RecoveryStatus.EXECUTED,
        recommended_amount=Decimal("50000.00"),
        message="ok",
    )
    assert payload.recovery_id == 1


def test_investigation_state_shape():
    state: InvestigationState = {"investigation_id": 1, "status": "open"}
    assert state["investigation_id"] == 1


@pytest.mark.asyncio
async def test_retry_first_try_ok():
    async def ok():
        return 7

    assert await retry_async(ok, retries=1, delay_seconds=0.01, label="unit") == 7