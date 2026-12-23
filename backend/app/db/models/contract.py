"""
Contract and ContractClause models.
"""

from datetime import date, datetime
from decimal import Decimal
from typing import TYPE_CHECKING, List, Optional

from sqlalchemy import (
    String, Text, Date, DateTime, Numeric, ForeignKey, func, Enum as SAEnum
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.db.models.enums import ContractStatus, ClauseType

if TYPE_CHECKING:
    from app.db.models.customer import Customer
    from app.db.models.invoice import Invoice
    from app.db.models.order import Order, UsageRecord
    from app.db.models.variance import RevenueExpectation, RevenueActual, RevenueVariance


class Contract(Base):
    __tablename__ = "contracts"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    customer_id: Mapped[int] = mapped_column(ForeignKey("customers.id"), nullable=False, index=True)
    contract_number: Mapped[str] = mapped_column(String(100), unique=True, nullable=False, index=True)
    start_date: Mapped[date] = mapped_column(Date, nullable=False)
    end_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    base_amount: Mapped[Decimal] = mapped_column(Numeric(15, 2), nullable=False)
    currency: Mapped[str] = mapped_column(String(10), default="USD")
    status: Mapped[ContractStatus] = mapped_column(
        SAEnum(ContractStatus), default=ContractStatus.ACTIVE
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    # Relationships
    customer: Mapped["Customer"] = relationship("Customer", back_populates="contracts")
    clauses: Mapped[List["ContractClause"]] = relationship(
        "ContractClause", back_populates="contract", cascade="all, delete-orphan"
    )
    orders: Mapped[List["Order"]] = relationship("Order", back_populates="contract")
    usage_records: Mapped[List["UsageRecord"]] = relationship("UsageRecord", back_populates="contract")
    invoices: Mapped[List["Invoice"]] = relationship("Invoice", back_populates="contract")
    expectations: Mapped[List["RevenueExpectation"]] = relationship(
        "RevenueExpectation", back_populates="contract"
    )
    actuals: Mapped[List["RevenueActual"]] = relationship(
        "RevenueActual", back_populates="contract"
    )
    variances: Mapped[List["RevenueVariance"]] = relationship(
        "RevenueVariance", back_populates="contract"
    )

    def __repr__(self) -> str:
        return f"<Contract(id={self.id}, number={self.contract_number})>"


class ContractClause(Base):
    __tablename__ = "contract_clauses"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    contract_id: Mapped[int] = mapped_column(ForeignKey("contracts.id"), nullable=False, index=True)
    clause_type: Mapped[ClauseType] = mapped_column(SAEnum(ClauseType), nullable=False)
    value: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    effective_from: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    raw_text: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    # Relationships
    contract: Mapped["Contract"] = relationship("Contract", back_populates="clauses")

    def __repr__(self) -> str:
        return f"<ContractClause(id={self.id}, type={self.clause_type})>"