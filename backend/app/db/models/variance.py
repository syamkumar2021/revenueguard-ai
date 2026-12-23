"""
RevenueExpectation, RevenueActual and RevenueVariance models.
These form the financial heart of RevenueGuard.
"""

from datetime import date, datetime
from decimal import Decimal
from typing import TYPE_CHECKING, List, Optional

from sqlalchemy import (
    String, Date, DateTime, Numeric, ForeignKey, func, Enum as SAEnum, Text
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.db.models.enums import VarianceSeverity, VarianceStatus

if TYPE_CHECKING:
    from app.db.models.contract import Contract
    from app.db.models.investigation import Investigation


class RevenueExpectation(Base):
    __tablename__ = "revenue_expectations"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    contract_id: Mapped[int] = mapped_column(ForeignKey("contracts.id"), nullable=False, index=True)
    period_start: Mapped[date] = mapped_column(Date, nullable=False)
    period_end: Mapped[date] = mapped_column(Date, nullable=False)
    expected_amount: Mapped[Decimal] = mapped_column(Numeric(15, 2), nullable=False)
    calculated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # Relationships
    contract: Mapped["Contract"] = relationship("Contract", back_populates="expectations")

    def __repr__(self) -> str:
        return f"<RevenueExpectation(id={self.id}, amount={self.expected_amount})>"


class RevenueActual(Base):
    __tablename__ = "revenue_actuals"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    contract_id: Mapped[int] = mapped_column(ForeignKey("contracts.id"), nullable=False, index=True)
    period_start: Mapped[date] = mapped_column(Date, nullable=False)
    period_end: Mapped[date] = mapped_column(Date, nullable=False)
    actual_amount: Mapped[Decimal] = mapped_column(Numeric(15, 2), nullable=False)
    source: Mapped[str] = mapped_column(String(100), default="invoice")
    calculated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    # Relationships
    contract: Mapped["Contract"] = relationship("Contract", back_populates="actuals")

    def __repr__(self) -> str:
        return f"<RevenueActual(id={self.id}, amount={self.actual_amount})>"


class RevenueVariance(Base):
    __tablename__ = "revenue_variances"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    contract_id: Mapped[int] = mapped_column(ForeignKey("contracts.id"), nullable=False, index=True)
    expectation_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("revenue_expectations.id"), nullable=True
    )
    actual_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("revenue_actuals.id"), nullable=True
    )
    variance_amount: Mapped[Decimal] = mapped_column(Numeric(15, 2), nullable=False)
    variance_pct: Mapped[Decimal] = mapped_column(Numeric(8, 4), nullable=False)
    severity: Mapped[VarianceSeverity] = mapped_column(
        SAEnum(VarianceSeverity), default=VarianceSeverity.MEDIUM
    )
    status: Mapped[VarianceStatus] = mapped_column(
        SAEnum(VarianceStatus), default=VarianceStatus.DETECTED
    )
    detected_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # Relationships
    contract: Mapped["Contract"] = relationship("Contract", back_populates="variances")
    investigations: Mapped[List["Investigation"]] = relationship(
        "Investigation", back_populates="variance", cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        return f"<RevenueVariance(id={self.id}, amount={self.variance_amount})>"