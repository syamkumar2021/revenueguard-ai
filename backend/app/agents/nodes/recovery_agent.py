"""
Recovery Agent – recommends an action. It does not execute it.
Human approval is required before any financial change.
"""

from app.agents.state import InvestigationState
from app.agents.tools.persist import save_agent_run
from app.db.session import AsyncSessionLocal


async def recovery_agent(state: InvestigationState) -> InvestigationState:
    recommendation = {
        "action_type": "billing_adjustment",
        "recommended_amount": state.get("recoverable_amount") or state.get("variance_amount"),
        "description": (
            f"Generate a billing adjustment of {state.get('recoverable_amount')} "
            f"for {state.get('customer_name')} / {state.get('contract_number')}."
        ),
        "requires_human_approval": True,
    }

    async with AsyncSessionLocal() as session:
        await save_agent_run(
            session,
            state["investigation_id"],
            "recovery_agent",
            recommendation,
        )
        await session.commit()

    return {
        "recommendation": recommendation,
        "status": "pending_approval",
        "human_decision": None,
    }