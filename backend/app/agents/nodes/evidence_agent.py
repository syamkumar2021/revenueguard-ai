"""
Evidence Agent – DB records plus optional Playwright portal capture.
"""

import logging

import httpx

from app.agents.state import InvestigationState
from app.agents.tools.persist import save_agent_run, save_evidence
from app.core.retry import retry_async
from app.db.session import AsyncSessionLocal
from config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()


async def _collect_from_portals(contract_number: str) -> dict | None:
    base_url = getattr(settings, "EVIDENCE_SERVICE_URL", "") or ""
    if not base_url:
        return None

    async def _call():
        async with httpx.AsyncClient(timeout=20.0) as client:
            response = await client.post(
                f"{base_url}/collect",
                json={"contract_number": contract_number},
            )
            response.raise_for_status()
            return response.json()

    try:
        return await retry_async(_call, retries=2, delay_seconds=0.5, label="playwright.collect")
    except Exception as e:
        logger.warning("Playwright evidence skipped: %s", e)
        return None


async def evidence_agent(state: InvestigationState) -> InvestigationState:
    evidence = []

    for clause in state.get("contract_findings", {}).get("clauses", []):
        evidence.append(
            {
                "type": "contract_clause",
                "source": "contract_agent",
                "content": clause.get("text") or clause.get("type"),
            }
        )

    for line in state.get("billing_findings", {}).get("lines", []):
        evidence.append(
            {
                "type": "invoice_line",
                "source": "billing_agent",
                "content": f"{line.get('invoice_number')}: {line.get('description')}",
            }
        )

    for usage in state.get("erp_findings", {}).get("usage", []):
        evidence.append(
            {
                "type": "usage",
                "source": "erp_agent",
                "content": f"{usage.get('quantity')} {usage.get('unit')} from {usage.get('source')}",
            }
        )

    portal = await _collect_from_portals(state.get("contract_number") or "CNT-2026-0012")
    if portal:
        evidence.append(
            {
                "type": "portal_capture",
                "source": "playwright",
                "content": (
                    f"Billing billed={portal.get('billed_amount')} "
                    f"escalation_applied={portal.get('escalation_applied')}; "
                    f"ERP expected={portal.get('expected_amount')}"
                ),
            }
        )

    evidence.append(
        {
            "type": "variance_note",
            "source": "variance_engine",
            "content": state.get("notes") or "No note recorded",
        }
    )

    async with AsyncSessionLocal() as session:
        if portal:
            await save_evidence(
                session,
                investigation_id=state["investigation_id"],
                evidence_type="portal",
                source="playwright",
                content=(
                    f"billed={portal.get('billed_amount')} "
                    f"expected={portal.get('expected_amount')} "
                    f"screenshots={portal.get('screenshots')}"
                ),
            )
        await save_evidence(
            session,
            investigation_id=state["investigation_id"],
            evidence_type="evidence_pack",
            source="evidence_agent",
            content=f"Evidence items compiled: {len(evidence)}",
        )
        await save_agent_run(
            session,
            state["investigation_id"],
            "evidence_agent",
            {"count": len(evidence), "portal": portal},
        )
        await session.commit()

    return {"evidence": evidence, "status": "evidence_collected"}