"""
Agentic RAG endpoints: multi-file ingest and grounded question answering.
"""

import logging

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user, require_roles
from app.core.retry import retry_async
from app.db.models.user import User, UserRole
from app.db.session import get_db
from app.rag.agentic import run_agentic_rag
from app.rag.ingest import ingest_files

router = APIRouter(prefix="/api/rag", tags=["rag"])
logger = logging.getLogger(__name__)


class RagQueryRequest(BaseModel):
    question: str
    contract_id: int | None = None


@router.post("/ingest")
async def ingest_documents(
    contract_id: int = Form(...),
    files: list[UploadFile] = File(...),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.FINANCE_ANALYST, UserRole.FINANCE_MANAGER)),
):
    if not files:
        raise HTTPException(status_code=400, detail="Upload at least one file")

    payload: list[tuple[str, bytes]] = []
    for item in files:
        content = await item.read()
        payload.append((item.filename or "unknown.txt", content))

    logger.info(
        "RAG ingest started by %s. files=%s contract_id=%s",
        current_user.email,
        len(payload),
        contract_id,
    )
    return await ingest_files(session=db, contract_id=contract_id, files=payload)


@router.post("/query")
async def query_documents(
    body: RagQueryRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if not body.question.strip():
        raise HTTPException(status_code=400, detail="Question is required")

    logger.info("RAG query by %s contract_id=%s", current_user.email, body.contract_id)

    async def _run():
        return await run_agentic_rag(
            session=db,
            question=body.question.strip(),
            contract_id=body.contract_id,
        )

    try:
        result = await retry_async(_run, retries=2, delay_seconds=0.6, label="rag.query")
        logger.info("RAG query mode=%s", result.get("mode"))
        return result
    except HTTPException:
        raise
    except Exception:
        logger.exception("RAG query failed")
        raise HTTPException(status_code=502, detail="RAG query failed after retries")