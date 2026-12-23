"""
Health and root endpoints.
"""

from fastapi import APIRouter

from config import get_settings

router = APIRouter(tags=["health"])
settings = get_settings()


@router.get("/")
async def root():
    return {
        "message": "RevenueGuard AI is running",
        "docs": "/docs",
    }


@router.get("/health")
async def health_check():
    return {
        "status": "ok",
        "service": settings.APP_NAME,
        "environment": settings.APP_ENV,
    }