"""New tests: remaining Pydantic list/detail schemas."""

from datetime import date, datetime, timezone
from decimal import Decimal

from app.db.models.enums import InvestigationStatus, RecoveryStatus, VarianceSeverity, VarianceStatus
from app.schemas.investigation import AgentRunItem, EvidenceItem, InvestigationDetail, RecoveryItem
from app.schemas.variance import VarianceDetail, VarianceListItem, VarianceListResponse


def test_variance_list_and_detail_schemas():
    item = VarianceListItem(
        id=1,
        customer_name="Acme Corp",
        contract_number="CNT-2026-0012",
        variance_amount=Decimal("50000.00"),
        variance_pct=Decimal("4.7619"),
        expected_amount=Decimal("1050000.00"),
        actual_amount=Decimal("1000000.00"),
        severity=VarianceSeverity.CRITICAL,
        status=VarianceStatus.DETECTED,
        detected_at=datetime.now(timezone.utc),
    )
    payload = VarianceListResponse(total=1, items=[item])
    assert payload.total == 1
    detail = VarianceDetail(
        **item.model_dump(),
        contract_id=1,
        period_start=date(2026, 7, 1),
        period_end=date(2027, 6, 30),
        recoverable_amount=Decimal("50000.00"),
    )
    assert detail.id == 1


def test_investigation_detail_schema():
    now = datetime.now(timezone.utc)
    detail = InvestigationDetail(
        id=1,
        variance_id=1,
        status=InvestigationStatus.PENDING,
        evidence=[
            EvidenceItem(id=1, evidence_type="clause", source="contract", content="5%"),
        ],
        agent_runs=[
            AgentRunItem(id=1, agent_name="contract_agent", status="done", created_at=now),
        ],
        recovery_actions=[
            RecoveryItem(
                id=1,
                recommended_amount=Decimal("50000.00"),
                action_type="adjustment",
                status=RecoveryStatus.PROPOSED,
            ),
        ],
    )
    assert detail.variance_id == 1
    assert len(detail.evidence) == 1