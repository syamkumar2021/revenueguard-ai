"""Small money helpers used by the coverage gate and the tower."""

from decimal import Decimal, ROUND_HALF_UP


def format_money(amount: Decimal | int | float | str) -> str:
    value = Decimal(str(amount)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    return f"{value:,.2f}"


def leak_label(variance_amount: Decimal) -> str:
    amount = Decimal(str(variance_amount))
    if amount > 0:
        return "underbilled"
    if amount < 0:
        return "overbilled"
    return "matched"


def recoverable_portion(variance_amount: Decimal) -> Decimal:
    amount = Decimal(str(variance_amount)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    if amount <= 0:
        return Decimal("0.00")
    return amount