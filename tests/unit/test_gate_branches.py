"""Cover severity bands using the real engine rules."""

from datetime import date
from decimal import Decimal
from io import BytesIO

from pypdf import PdfWriter

from app.core.cache import cache_clear, cache_get, cache_set
from app.db.models.enums import VarianceSeverity
from app.rag.loaders import extract_text
from app.services.variance_engine import calculate_severity, calculate_variance


def test_severity_bands():
    assert calculate_severity(Decimal("1000"), Decimal("100000")) == VarianceSeverity.LOW
    assert calculate_severity(Decimal("3000"), Decimal("100000")) == VarianceSeverity.MEDIUM
    assert calculate_severity(Decimal("20000"), Decimal("1000000")) == VarianceSeverity.HIGH
    assert calculate_severity(Decimal("50000"), Decimal("1000000")) == VarianceSeverity.CRITICAL
    assert calculate_severity(Decimal("10"), Decimal("0")) == VarianceSeverity.LOW


def test_negative_variance_is_not_recoverable():
    result = calculate_variance(
        contract_id=2,
        period_start=date(2026, 1, 1),
        period_end=date(2026, 3, 31),
        expected_amount=Decimal("80000.00"),
        actual_amount=Decimal("100000.00"),
    )
    assert result.variance_amount == Decimal("-20000.00")
    assert result.recoverable_amount == Decimal("0.00")


def test_cache_miss_then_hit():
    cache_clear()
    assert cache_get("missing-key") is None
    cache_set("acme", {"variance": 50000}, ttl_seconds=30)
    assert cache_get("acme")["variance"] == 50000
    cache_clear()


def test_pdf_loader():
    writer = PdfWriter()
    writer.add_blank_page(width=72, height=72)
    buffer = BytesIO()
    writer.write(buffer)
    assert isinstance(extract_text("clause.pdf", buffer.getvalue()), str)