"""
Investigation, Evidence, RecoveryAction, Approval,
AuditEvent and AgentExecution models.
"""

from datetime import datetime
from decimal import Decimal
from typing import TYPE_CHECKING, List, Optional

from sqlalchemy import (
    String, Text, DateTime, Numeric, ForeignKey, func, Enum as SAEnum, Integer
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.db.models.enums import (
    InvestigationStatus, RecoveryStatus, ApprovalDecision
)

if TYPE_CHECKING:
    from app.db.models.variance import RevenueVariance


class Investigation(Base):
    __tablename__ = "investigations"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    variance_id: Mapped[int] = mapped_column(
        ForeignKey("revenue_variances.id"), nullable=False, index=True
    )
    status: Mapped[InvestigationStatus] = mapped_column(
        SAEnum(InvestigationStatus), default=InvestigationStatus.PENDING
    )
    root_cause: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    confidence: Mapped[Optional[Decimal]] = mapped_column(Numeric(5, 2), nullable=True)
    started_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    # Relationships
    variance: Mapped["RevenueVariance"] = relationship(
        "RevenueVariance", back_populates="investigations"
    )
    evidence_items: Mapped[List["Evidence"]] = relationship(
        "Evidence", back_populates="investigation", cascade="all, delete-orphan"
    )
    recovery_actions: Mapped[List["RecoveryAction"]] = relationship(
        "RecoveryAction", back_populates="investigation", cascade="all, delete-orphan"
    )
    agent_executions: Mapped[List["AgentExecution"]] = relationship(
        "AgentExecution", back_populates="investigation", cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        return f"<Investigation(id={self.id}, status={self.status})>"


class Evidence(Base):
    __tablename__ = "evidence"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    investigation_id: Mapped[int] = mapped_column(
        ForeignKey("investigations.id"), nullable=False, index=True
    )
    evidence_type: Mapped[str] = mapped_column(String(100), nullable=False)
    source: Mapped[str] = mapped_column(String(255), nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    confidence: Mapped[Optional[Decimal]] = mapped_column(Numeric(5, 2), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    # Relationships
    investigation: Mapped["Investigation"] = relationship(
        "Investigation", back_populates="evidence_items"
    )

    def __repr__(self) -> str:
        return f"<Evidence(id={self.id}, type={self.evidence_type})>"


class RecoveryAction(Base):
    __tablename__ = "recovery_actions"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    investigation_id: Mapped[int] = mapped_column(
        ForeignKey("investigations.id"), nullable=False, index=True
    )
    recommended_amount: Mapped[Decimal] = mapped_column(Numeric(15, 2), nullable=False)
    action_type: Mapped[str] = mapped_column(String(100), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    status: Mapped[RecoveryStatus] = mapped_column(
        SAEnum(RecoveryStatus), default=RecoveryStatus.PROPOSED
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    executed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    # Relationships
    investigation: Mapped["Investigation"] = relationship(
        "Investigation", back_populates="recovery_actions"
    )
    approvals: Mapped[List["Approval"]] = relationship(
        "Approval", back_populates="recovery_action", cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        return f"<RecoveryAction(id={self.id}, amount={self.recommended_amount})>"


class Approval(Base):
    __tablename__ = "approvals"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    recovery_action_id: Mapped[int] = mapped_column(
        ForeignKey("recovery_actions.id"), nullable=False, index=True
    )
    decision: Mapped[ApprovalDecision] = mapped_column(SAEnum(ApprovalDecision), nullable=False)
    decided_by: Mapped[str] = mapped_column(String(100), nullable=False)
    comments: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    decided_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    # Relationships
    recovery_action: Mapped["RecoveryAction"] = relationship(
        "RecoveryAction", back_populates="approvals"
    )

    def __repr__(self) -> str:
        return f"<Approval(id={self.id}, decision={self.decision})>"


class AuditEvent(Base):
    __tablename__ = "audit_events"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    entity_type: Mapped[str] = mapped_column(String(100), nullable=False)
    entity_id: Mapped[int] = mapped_column(Integer, nullable=False)
    action: Mapped[str] = mapped_column(String(100), nullable=False)
    actor: Mapped[str] = mapped_column(String(100), nullable=False)
    details: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    def __repr__(self) -> str:
        return f"<AuditEvent(id={self.id}, action={self.action})>"


class AgentExecution(Base):
    __tablename__ = "agent_executions"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    investigation_id: Mapped[int] = mapped_column(
        ForeignKey("investigations.id"), nullable=False, index=True
    )
    agent_name: Mapped[str] = mapped_column(String(100), nullable=False)
    status: Mapped[str] = mapped_column(String(50), default="completed")
    input_data: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    output_data: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    duration_ms: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    # Relationships
    investigation: Mapped["Investigation"] = relationship(
        "Investigation", back_populates="agent_executions"
    )

    def __repr__(self) -> str:
        return f"<AgentExecution(id={self.id}, agent={self.agent_name})>"