"""
Investigation and human-approval endpoints.
"""

from fastapi import APIRouter, Depends, HTTPException
from app.api.deps import get_current_user, require_roles
from app.db.models.user import User, UserRole
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models.enums import ApprovalDecision
from app.db.session import get_db
from app.schemas.investigation import (
    ApprovalRequest,
    InvestigationDetail,
    StartInvestigationRequest,
)
from app.services.investigation_service import (
    apply_decision,
    get_investigation,
    get_latest_for_variance,
    start_investigation,
    to_detail,
)

router = APIRouter(prefix="/api/investigations", tags=["investigations"])


@router.post("/start", response_model=InvestigationDetail)
async def start(payload: StartInvestigationRequest, db: AsyncSession = Depends(get_db), current_user: User = Depends(require_roles(UserRole.FINANCE_ANALYST, UserRole.FINANCE_MANAGER))):
    try:
        investigation = await start_investigation(session=db, variance_id=payload.variance_id)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e)) from e

    loaded = await get_investigation(db, investigation.id)
    return to_detail(loaded)


@router.get("/by-variance/{variance_id}", response_model=InvestigationDetail)
async def get_by_variance(variance_id: int, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    investigation = await get_latest_for_variance(db, variance_id)
    if investigation is None:
        raise HTTPException(status_code=404, detail="No investigation for this variance")
    return to_detail(investigation)


@router.get("/{investigation_id}", response_model=InvestigationDetail)
async def get_one(investigation_id: int, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    investigation = await get_investigation(db, investigation_id)
    if investigation is None:
        raise HTTPException(status_code=404, detail="Investigation not found")
    return to_detail(investigation)


@router.post("/{investigation_id}/approve", response_model=InvestigationDetail)
async def approve(
    investigation_id: int,
    payload: ApprovalRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.FINANCE_MANAGER)),
):
    try:
        await apply_decision(
            session=db,
            investigation_id=investigation_id,
            decision=ApprovalDecision.APPROVE,
            decided_by=payload.decided_by,
            comments=payload.comments,
        )
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e)) from e
    investigation = await get_investigation(db, investigation_id)
    return to_detail(investigation)


@router.post("/{investigation_id}/reject", response_model=InvestigationDetail)
async def reject(
    investigation_id: int,
    payload: ApprovalRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.FINANCE_MANAGER)),
):
    try:
        await apply_decision(
            session=db,
            investigation_id=investigation_id,
            decision=ApprovalDecision.REJECT,
            decided_by=payload.decided_by,
            comments=payload.comments,
        )
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e)) from e
    investigation = await get_investigation(db, investigation_id)
    return to_detail(investigation)