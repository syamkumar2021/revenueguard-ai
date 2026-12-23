"""Extra unit tests to cover remaining core branches."""

from decimal import Decimal

from app.core.cache import cache_clear, cache_get, cache_set
from app.core.observability import setup_observability
from app.db.models.enums import VarianceSeverity
from app.rag.agentic import grade_documents
from app.rag.loaders import extract_text
from app.services.variance_engine import calculate_expected_from_base, calculate_severity


def test_severity_low_medium_high_critical():
    assert calculate_severity(Decimal("1000.00"), Decimal("100000.00")) == VarianceSeverity.LOW
    assert calculate_severity(Decimal("4000.00"), Decimal("100000.00")) == VarianceSeverity.MEDIUM
    assert calculate_severity(Decimal("20000.00"), Decimal("500000.00")) == VarianceSeverity.HIGH
    assert calculate_severity(Decimal("50000.00"), Decimal("100000.00")) == VarianceSeverity.CRITICAL


def test_expected_with_discount():
    amount = calculate_expected_from_base(
        Decimal("100000.00"),
        escalation_pct=Decimal("0"),
        quantity=Decimal("1"),
        authorized_discount_pct=Decimal("10"),
    )
    assert amount == Decimal("90000.00")


def test_observability_runs_without_key():
    setup_observability()


def test_cache_clear():
    cache_set("x", 1, ttl_seconds=30)
    cache_clear()
    assert cache_get("x") is None


def test_extract_json_and_csv():
    assert "acme" in extract_text("c.json", b'{"customer":"acme"}')
    assert "qty" in extract_text("u.csv", b"qty,amount\n1,10")


def test_grade_drops_other_customer():
    docs = [
        {"content": "Globex unit price USD 10", "score": 0.9, "file_name": "globex.txt"},
    ]
    accepted = grade_documents("What escalation applies to Acme?", docs)
    assert accepted == []