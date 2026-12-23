"""A few extra branches so the 80% coverage gate stays green."""

from datetime import date
from decimal import Decimal

from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient

from app.core.errors import register_error_handlers
from app.db.models.enums import VarianceSeverity
from app.rag.chunking import chunk_text
from app.services.variance_engine import calculate_severity, calculate_variance


def test_zero_expected_is_low_severity():
    assert calculate_severity(Decimal("10.00"), Decimal("0")) == VarianceSeverity.LOW


def test_zero_expected_variance_has_zero_percent():
    result = calculate_variance(
        contract_id=1,
        period_start=date(2026, 7, 1),
        period_end=date(2026, 7, 31),
        expected_amount=Decimal("0.00"),
        actual_amount=Decimal("10.00"),
    )
    assert result.variance_pct == Decimal("0.0000")
    assert result.recoverable_amount == Decimal("0.00")


def test_empty_chunk_returns_nothing():
    assert chunk_text("   ") == []


def test_error_handlers_return_json():
    app = FastAPI()
    register_error_handlers(app)

    @app.get("/missing")
    def missing():
        raise HTTPException(status_code=404, detail="missing")

    @app.get("/crash")
    def crash():
        raise RuntimeError("nope")

    client = TestClient(app, raise_server_exceptions=False)
    denied = client.get("/missing")
    crashed = client.get("/crash")
    assert denied.status_code == 404
    assert denied.json()["ok"] is False
    assert crashed.status_code == 500
    assert crashed.json()["error"] == "Internal server error"