"""
Revenue Impact Agent – uses deterministic numbers only.
"""

from datetime import date
from decimal import Decimal

from app.agents.state import InvestigationState
from app.agents.tools.persist import save_agent_run
from app.db.session import AsyncSessionLocal
from app.services.variance_engine import calculate_variance


async def impact_agent(state: InvestigationState) -> InvestigationState:
    calc = calculate_variance(
        contract_id=state["contract_id"],
        period_start=date.today(),
        period_end=date.today(),
        expected_amount=Decimal(state["expected_amount"]),
        actual_amount=Decimal(state["actual_amount"]),
        notes=state.get("notes"),
    )

    output = {
        "expected_amount": str(calc.expected_amount),
        "actual_amount": str(calc.actual_amount),
        "variance_amount": str(calc.variance_amount),
        "recoverable_amount": str(calc.recoverable_amount),
        "severity": calc.severity.value,
    }

    async with AsyncSessionLocal() as session:
        await save_agent_run(session, state["investigation_id"], "impact_agent", output)
        await session.commit()

    return {
        "recoverable_amount": str(calc.recoverable_amount),
        "status": "impact_calculated",
    }