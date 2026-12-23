"""
Root Cause Agent – explains WHY the variance happened.

Numbers are not calculated here. This agent only interprets evidence.
"""

from app.agents.llm import polish_text
from app.agents.state import InvestigationState
from app.agents.tools.persist import save_agent_run
from app.db.session import AsyncSessionLocal


def _detect_root_cause(state: InvestigationState) -> tuple[str, float]:
    notes = (state.get("notes") or "").lower()
    clauses = state.get("contract_findings", {}).get("clauses", [])
    clause_types = {item.get("type") for item in clauses}

    if "escalation" in notes or "escalation" in clause_types:
        return (
            "Contract escalation clause was not propagated to the billing configuration. "
            f"Expected {state['expected_amount']} but billed {state['actual_amount']}.",
            96.0,
        )

    if "unbilled" in notes or state.get("erp_findings", {}).get("usage_count", 0) > 0:
        return (
            "Delivered usage was not fully invoiced. "
            "ERP shows consumption that billing did not bill in full.",
            92.0,
        )

    if "discount" in notes or "discount" in clause_types:
        return (
            "An unauthorized or incorrect discount was applied in billing. "
            "The billed amount is lower than the authorized contract price.",
            90.0,
        )

    return (
        "Revenue variance exists between expected contract value and actual billed amount. "
        "Review contract terms and billing configuration.",
        75.0,
    )


async def root_cause_agent(state: InvestigationState) -> InvestigationState:
    raw_cause, confidence = _detect_root_cause(state)
    root_cause = await polish_text(
        prompt=(
            f"Customer {state.get('customer_name')} contract {state.get('contract_number')}. "
            f"Variance {state.get('variance_amount')}. Notes: {state.get('notes')}"
        ),
        fallback=raw_cause,
    )

    output = {"root_cause": root_cause, "confidence": confidence}

    async with AsyncSessionLocal() as session:
        await save_agent_run(session, state["investigation_id"], "root_cause_agent", output)
        await session.commit()

    return {
        "root_cause": root_cause,
        "confidence": confidence,
        "status": "root_cause_identified",
    }