"""
Import all models so that Base.metadata is aware of them.
"""

from app.db.models.customer import Customer
from app.db.models.contract import Contract, ContractClause
from app.db.models.order import Order, UsageRecord
from app.db.models.invoice import Invoice, InvoiceLine, Payment
from app.db.models.variance import RevenueExpectation, RevenueActual, RevenueVariance
from app.db.models.investigation import (
    Investigation,
    Evidence,
    RecoveryAction,
    Approval,
    AuditEvent,
    AgentExecution,
)
from app.db.models.embedding import ContractEmbedding
from app.db.models.user import User, UserRole
from app.db.models.enums import (
    ContractStatus,
    ClauseType,
    InvoiceStatus,
    VarianceSeverity,
    VarianceStatus,
    InvestigationStatus,
    RecoveryStatus,
    ApprovalDecision,
)

__all__ = [
    "Customer",
    "Contract",
    "ContractClause",
    "Order",
    "UsageRecord",
    "Invoice",
    "InvoiceLine",
    "Payment",
    "RevenueExpectation",
    "RevenueActual",
    "RevenueVariance",
    "Investigation",
    "Evidence",
    "RecoveryAction",
    "Approval",
    "AuditEvent",
    "AgentExecution",
    "ContractEmbedding",
    "User",
    "UserRole",
    "ContractStatus",
    "ClauseType",
    "InvoiceStatus",
    "VarianceSeverity",
    "VarianceStatus",
    "InvestigationStatus",
    "RecoveryStatus",
    "ApprovalDecision",
]