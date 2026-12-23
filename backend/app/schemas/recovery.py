"""
Schemas for recovery execution.
"""

from datetime import datetime
from decimal import Decimal
from typing import Optional

from pydantic import BaseModel

from app.db.models.enums import RecoveryStatus


class RecoveryExecuteResponse(BaseModel):
    recovery_id: int
    status: RecoveryStatus
    recommended_amount: Decimal
    adjustment_invoice_number: Optional[str] = None
    erp_reference: Optional[str] = None
    executed_at: Optional[datetime] = None
    message: str