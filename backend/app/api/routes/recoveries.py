"""
Recovery execution endpoints.
"""

from fastapi import APIRouter, Depends, HTTPException
from app.api.deps import require_roles, get_current_user
from app.db.models.user import User, UserRole
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.schemas.recovery import RecoveryExecuteResponse
from app.services.recovery_service import execute_recovery, get_recovery

router = APIRouter(prefix="/api/recoveries", tags=["recoveries"])


@router.post("/{recovery_id}/execute", response_model=RecoveryExecuteResponse)
async def execute(recovery_id: int, db: AsyncSession = Depends(get_db), current_user: User = Depends(require_roles(UserRole.FINANCE_MANAGER))):
    try:
        recovery = await execute_recovery(session=db, recovery_id=recovery_id)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e)) from e
    if recovery is None:
        recovery = await get_recovery(db, recovery_id)
    if recovery is None:
        raise HTTPException(status_code=500, detail="Recovery did not return a row")

    return RecoveryExecuteResponse(
        recovery_id=recovery.id,
        status=recovery.status,
        recommended_amount=recovery.recommended_amount,
        executed_at=recovery.executed_at,
        message="Recovery executed. Billing adjustment created.",
    )


@router.get("/{recovery_id}", response_model=RecoveryExecuteResponse)
async def get_one(recovery_id: int, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    recovery = await get_recovery(db, recovery_id)
    if recovery is None:
        raise HTTPException(status_code=404, detail="Recovery action not found")
    return RecoveryExecuteResponse(
        recovery_id=recovery.id,
        status=recovery.status,
        recommended_amount=recovery.recommended_amount,
        executed_at=recovery.executed_at,
        message="Recovery action loaded",
    )