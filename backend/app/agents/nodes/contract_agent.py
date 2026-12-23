"""
Contract Agent – reads pricing clauses from PostgreSQL and RAG.
"""

from sqlalchemy import select

from app.agents.state import InvestigationState
from app.agents.tools.persist import save_agent_run, save_evidence
from app.db.models import ContractClause
from app.db.session import AsyncSessionLocal
from app.rag.agentic import run_agentic_rag


async def contract_agent(state: InvestigationState) -> InvestigationState:
    async with AsyncSessionLocal() as session:
        result = await session.execute(
            select(ContractClause).where(ContractClause.contract_id == state["contract_id"])
        )
        clauses = result.scalars().all()

        findings = {
            "clause_count": len(clauses),
            "clauses": [
                {
                    "type": clause.clause_type.value,
                    "value": clause.value,
                    "effective_from": str(clause.effective_from) if clause.effective_from else None,
                    "text": clause.raw_text or clause.description,
                }
                for clause in clauses
            ],
        }

        for clause in clauses:
            await save_evidence(
                session,
                investigation_id=state["investigation_id"],
                evidence_type="contract_clause",
                source=f"contract:{state['contract_number']}",
                content=clause.raw_text or clause.description or clause.clause_type.value,
            )

        question = (
            f"What pricing, escalation or discount terms apply to contract "
            f"{state.get('contract_number')}?"
        )
        try:
            rag = await run_agentic_rag(
                session=session,
                question=question,
                contract_id=state["contract_id"],
            )
            findings["rag_answer"] = rag.get("answer")
            findings["rag_mode"] = rag.get("mode")
        except Exception:
            findings["rag_answer"] = None

        await save_agent_run(session, state["investigation_id"], "contract_agent", findings)
        await session.commit()

    return {"contract_findings": findings, "status": "contract_reviewed"}