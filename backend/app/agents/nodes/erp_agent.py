"""
ERP Agent – checks orders and usage/delivery records.
"""

from sqlalchemy import select

from app.agents.state import InvestigationState
from app.agents.tools.persist import save_agent_run, save_evidence
from app.db.models import Order, UsageRecord
from app.db.session import AsyncSessionLocal


async def erp_agent(state: InvestigationState) -> InvestigationState:
    async with AsyncSessionLocal() as session:
        usage_result = await session.execute(
            select(UsageRecord).where(UsageRecord.contract_id == state["contract_id"])
        )
        usage_rows = usage_result.scalars().all()

        order_result = await session.execute(
            select(Order).where(Order.contract_id == state["contract_id"])
        )
        orders = order_result.scalars().all()

        findings = {
            "usage_count": len(usage_rows),
            "order_count": len(orders),
            "usage": [
                {
                    "quantity": str(row.quantity),
                    "unit": row.unit,
                    "source": row.source,
                    "recorded_at": row.recorded_at.isoformat() if row.recorded_at else None,
                }
                for row in usage_rows
            ],
            "orders": [
                {
                    "order_number": order.order_number,
                    "quantity": str(order.quantity),
                    "unit_price": str(order.unit_price),
                }
                for order in orders
            ],
        }

        if usage_rows:
            await save_evidence(
                session,
                investigation_id=state["investigation_id"],
                evidence_type="usage",
                source="erp:usage",
                content=f"ERP usage records found: {len(usage_rows)}",
            )
        if orders:
            await save_evidence(
                session,
                investigation_id=state["investigation_id"],
                evidence_type="order",
                source="erp:orders",
                content=f"ERP orders found: {len(orders)}",
            )

        await save_agent_run(session, state["investigation_id"], "erp_agent", findings)
        await session.commit()

    return {"erp_findings": findings, "status": "erp_reviewed"}