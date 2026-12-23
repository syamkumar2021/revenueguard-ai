"""
Schemas for investigation and HITL approval.
"""

from datetime import datetime
from decimal import Decimal
from typing import Optional

from pydantic import BaseModel

from app.db.models.enums import InvestigationStatus, RecoveryStatus


class StartInvestigationRequest(BaseModel):
    variance_id: int


class EvidenceItem(BaseModel):
    id: int
    evidence_type: str
    source: str
    content: str
    confidence: Optional[Decimal] = None

    model_config = {"from_attributes": True}


class AgentRunItem(BaseModel):
    id: int
    agent_name: str
    status: str
    output_data: Optional[str] = None
    created_at: datetime

    model_config = {"from_attributes": True}


class RecoveryItem(BaseModel):
    id: int
    recommended_amount: Decimal
    action_type: str
    description: Optional[str] = None
    status: RecoveryStatus

    model_config = {"from_attributes": True}


class InvestigationDetail(BaseModel):
    id: int
    variance_id: int
    status: InvestigationStatus
    root_cause: Optional[str] = None
    confidence: Optional[Decimal] = None
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    evidence: list[EvidenceItem]
    agent_runs: list[AgentRunItem]
    recovery_actions: list[RecoveryItem]


class ApprovalRequest(BaseModel):
    decided_by: str = "finance_manager"
    comments: Optional[str] = None