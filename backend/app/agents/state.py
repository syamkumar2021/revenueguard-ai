from typing import Any, Optional, TypedDict


class InvestigationState(TypedDict, total=False):
    investigation_id: int
    variance_id: int
    contract_id: int
    customer_name: str
    contract_number: str
    expected_amount: str
    actual_amount: str
    variance_amount: str
    notes: str
    contract_findings: dict[str, Any]
    billing_findings: dict[str, Any]
    erp_findings: dict[str, Any]
    evidence: list[dict[str, Any]]
    root_cause: str
    confidence: float
    recoverable_amount: str
    recommendation: dict[str, Any]
    human_decision: Optional[str]
    status: str