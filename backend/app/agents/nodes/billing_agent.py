"""
Billing Agent – checks invoices and billed amounts.
"""

from sqlalchemy import select

from app.agents.state import InvestigationState
from app.agents.tools.persist import save_agent_run, save_evidence
from app.db.models import Invoice, InvoiceLine
from app.db.session import AsyncSessionLocal


async def billing_agent(state: InvestigationState) -> InvestigationState:
    async with AsyncSessionLocal() as session:
        result = await session.execute(
            select(Invoice).where(Invoice.contract_id == state["contract_id"])
        )
        invoices = result.scalars().all()

        lines = []
        for invoice in invoices:
            line_result = await session.execute(
                select(InvoiceLine).where(InvoiceLine.invoice_id == invoice.id)
            )
            invoice_lines = line_result.scalars().all()
            for line in invoice_lines:
                lines.append(
                    {
                        "invoice_number": invoice.invoice_number,
                        "description": line.description,
                        "quantity": str(line.quantity),
                        "unit_price": str(line.unit_price),
                        "line_amount": str(line.line_amount),
                    }
                )
                await save_evidence(
                    session,
                    investigation_id=state["investigation_id"],
                    evidence_type="invoice",
                    source=f"billing:{invoice.invoice_number}",
                    content=f"{line.description} | billed {line.line_amount}",
                )

        findings = {
            "invoice_count": len(invoices),
            "actual_amount": state["actual_amount"],
            "lines": lines,
        }
        await save_agent_run(session, state["investigation_id"], "billing_agent", findings)
        await session.commit()

    return {"billing_findings": findings, "status": "billing_reviewed"}