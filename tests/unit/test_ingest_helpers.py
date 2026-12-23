"""Unit tests for ingest date/money helpers."""

from datetime import date, datetime, timezone
from decimal import Decimal

from app.services.ingest_service import _as_date, _as_datetime, _money


def test_money_from_string_and_int():
    assert _money("1050000.00") == Decimal("1050000.00")
    assert _money(10) == Decimal("10")


def test_as_date_from_iso_and_date():
    assert _as_date("2026-07-01") == date(2026, 7, 1)
    assert _as_date(date(2026, 7, 1)) == date(2026, 7, 1)


def test_as_datetime_from_iso():
    value = _as_datetime("2026-03-31T00:00:00+00:00")
    assert value.year == 2026
    assert value.month == 3
    assert isinstance(value, datetime)


def test_as_datetime_keeps_datetime():
    now = datetime.now(timezone.utc)
    assert _as_datetime(now) is now