"""
Deterministic Revenue Variance Engine.

This is the financial heart of RevenueGuard.
NO LLM is involved here. All calculations are pure Python business logic.
"""

from datetime import date
from decimal import Decimal, ROUND_HALF_UP
from typing import Optional

from app.db.models.enums import VarianceSeverity
from app.schemas.variance import VarianceResult


def calculate_severity(variance_amount: Decimal, expected_amount: Decimal) -> VarianceSeverity:
    """
    Simple severity rules based on absolute amount and percentage.
    Easy to explain and adjust later.
    """
    if expected_amount <= 0:
        return VarianceSeverity.LOW

    pct = (variance_amount / expected_amount) * Decimal("100")

    if variance_amount >= Decimal("50000") or pct >= Decimal("10"):
        return VarianceSeverity.CRITICAL
    if variance_amount >= Decimal("20000") or pct >= Decimal("5"):
        return VarianceSeverity.HIGH
    if variance_amount >= Decimal("5000") or pct >= Decimal("2"):
        return VarianceSeverity.MEDIUM
    return VarianceSeverity.LOW


def calculate_variance(
    contract_id: int,
    period_start: date,
    period_end: date,
    expected_amount: Decimal,
    actual_amount: Decimal,
    notes: Optional[str] = None,
) -> VarianceResult:
    """
    Core deterministic calculation.

    Expected - Actual = Variance
    Positive variance = revenue leakage (under-billing / under-collection)
    """
    expected = Decimal(str(expected_amount)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    actual = Decimal(str(actual_amount)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

    variance_amount = (expected - actual).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

    if expected > 0:
        variance_pct = ((variance_amount / expected) * Decimal("100")).quantize(
            Decimal("0.0001"), rounding=ROUND_HALF_UP
        )
    else:
        variance_pct = Decimal("0.0000")

    severity = calculate_severity(variance_amount, expected)

    recoverable = variance_amount if variance_amount > 0 else Decimal("0.00")

    return VarianceResult(
        contract_id=contract_id,
        period_start=period_start,
        period_end=period_end,
        expected_amount=expected,
        actual_amount=actual,
        variance_amount=variance_amount,
        variance_pct=variance_pct,
        severity=severity,
        recoverable_amount=recoverable,
        notes=notes,
    )


def calculate_expected_from_base(
    base_amount: Decimal,
    escalation_pct: Decimal = Decimal("0"),
    quantity: Decimal = Decimal("1"),
    authorized_discount_pct: Decimal = Decimal("0"),
) -> Decimal:
    """
    Helper to compute expected revenue from contract terms.

    Formula:
        Expected = base_amount
                 * (1 + escalation_pct / 100)
                 * quantity
                 * (1 - authorized_discount_pct / 100)
    """
    base = Decimal(str(base_amount))
    escalation = Decimal(str(escalation_pct))
    qty = Decimal(str(quantity))
    discount = Decimal(str(authorized_discount_pct))

    escalated = base * (Decimal("1") + (escalation / Decimal("100")))
    after_qty = escalated * qty
    after_discount = after_qty * (Decimal("1") - (discount / Decimal("100")))

    return after_discount.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)