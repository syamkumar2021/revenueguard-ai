"""
Variance API endpoints.
"""

import logging
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.core.cache import cache_get, cache_set
from app.db.models.enums import VarianceSeverity, VarianceStatus
from app.db.models.user import User
from app.db.session import get_db
from app.schemas.variance import VarianceDetail, VarianceListResponse
from app.services.variance_service import get_variance_by_id, list_variances

router = APIRouter(prefix="/api/variances", tags=["variances"])
logger = logging.getLogger(__name__)


@router.get("", response_model=VarianceListResponse)
async def get_variances(
    status: Optional[VarianceStatus] = Query(default=None),
    severity: Optional[VarianceSeverity] = Query(default=None),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    cache_key = f"variances:{status}:{severity}"
    cached = cache_get(cache_key)
    if cached is not None:
        logger.info("Variance list cache hit for %s", cache_key)
        return cached

    logger.info("Variance list cache miss for %s", cache_key)
    data = await list_variances(session=db, status=status, severity=severity)
    cache_set(cache_key, data, ttl_seconds=20)
    return data


@router.get("/{variance_id}", response_model=VarianceDetail)
async def get_variance(
    variance_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    logger.info("User %s requested variance %s", current_user.email, variance_id)
    try:
        variance = await get_variance_by_id(session=db, variance_id=variance_id)
        if variance is None:
            raise HTTPException(status_code=404, detail="Variance not found")
        return variance
    except HTTPException:
        raise
    except Exception:
        logger.exception("Failed to load variance %s", variance_id)
        raise HTTPException(status_code=500, detail="Could not load variance")