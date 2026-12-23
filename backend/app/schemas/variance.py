"""
Pydantic schemas for variance calculations and API responses.
"""

from datetime import date, datetime
from decimal import Decimal
from typing import Optional

from pydantic import BaseModel, Field

from app.db.models.enums import VarianceSeverity, VarianceStatus


class VarianceResult(BaseModel):
    """Result of a deterministic variance calculation."""

    contract_id: int
    period_start: date
    period_end: date
    expected_amount: Decimal = Field(..., description="What the company should have earned")
    actual_amount: Decimal = Field(..., description="What was actually billed/collected")
    variance_amount: Decimal = Field(..., description="Expected - Actual (positive = leakage)")
    variance_pct: Decimal = Field(..., description="Variance as percentage of expected")
    severity: VarianceSeverity
    recoverable_amount: Decimal = Field(..., description="Amount we believe can be recovered")
    notes: Optional[str] = None

    model_config = {"from_attributes": True}


class VarianceListItem(BaseModel):
    """One row on the variances list / dashboard queue."""

    id: int
    customer_name: str
    contract_number: str
    variance_amount: Decimal
    variance_pct: Decimal
    expected_amount: Decimal
    actual_amount: Decimal
    severity: VarianceSeverity
    status: VarianceStatus
    detected_at: datetime
    notes: Optional[str] = None

    model_config = {"from_attributes": True}


class VarianceDetail(VarianceListItem):
    """Single investigation-ready variance case."""

    contract_id: int
    period_start: Optional[date] = None
    period_end: Optional[date] = None
    recoverable_amount: Decimal


class VarianceListResponse(BaseModel):
    total: int
    items: list[VarianceListItem]


class DashboardSummary(BaseModel):
    """Executive Control Tower KPI numbers."""

    customer_count: int
    contract_count: int
    variance_count: int
    revenue_tracked: Decimal
    revenue_at_risk: Decimal
    recoverable: Decimal
    recovered: Decimal