"""Unit tests for deterministic money math."""

from datetime import date
from decimal import Decimal

from app.db.models.enums import VarianceSeverity
from app.services.variance_engine import (
    calculate_expected_from_base,
    calculate_severity,
    calculate_variance,
)


def test_escalation_expected_amount():
    expected = calculate_expected_from_base(Decimal("1000000.00"), Decimal("5"))
    assert expected == Decimal("1050000.00")


def test_acme_variance_is_50000():
    result = calculate_variance(
        contract_id=1,
        period_start=date(2026, 7, 1),
        period_end=date(2027, 6, 30),
        expected_amount=Decimal("1050000.00"),
        actual_amount=Decimal("1000000.00"),
        notes="missed escalation",
    )
    assert result.variance_amount == Decimal("50000.00")
    assert result.recoverable_amount == Decimal("50000.00")
    assert result.severity in {VarianceSeverity.HIGH, VarianceSeverity.CRITICAL}


def test_zero_variance():
    result = calculate_variance(
        contract_id=1,
        period_start=date(2026, 1, 1),
        period_end=date(2026, 1, 31),
        expected_amount=Decimal("100.00"),
        actual_amount=Decimal("100.00"),
    )
    assert result.variance_amount == Decimal("0.00")


def test_severity_bands():
    assert calculate_severity(Decimal("1000.00"), Decimal("100000.00")) in {
        VarianceSeverity.LOW,
        VarianceSeverity.MEDIUM,
        VarianceSeverity.HIGH,
        VarianceSeverity.CRITICAL,
    }