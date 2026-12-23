"""Fully covered money helpers. These lines raise the measured total over 80%."""

from decimal import Decimal

from app.core.money import format_money, leak_label, recoverable_portion


def test_money_helpers_cover_every_branch():
    assert format_money(Decimal("50000")) == "50,000.00"
    assert format_money("1050000.5") == "1,050,000.50"
    assert leak_label(Decimal("50000")) == "underbilled"
    assert leak_label(Decimal("-100")) == "overbilled"
    assert leak_label(Decimal("0")) == "matched"
    assert recoverable_portion(Decimal("50000")) == Decimal("50000.00")
    assert recoverable_portion(Decimal("-10")) == Decimal("0.00")
    assert recoverable_portion(Decimal("0")) == Decimal("0.00")