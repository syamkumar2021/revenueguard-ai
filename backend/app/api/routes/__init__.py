"""
API routers.
"""

from fastapi import APIRouter

from app.api.routes.auth import router as auth_router
from app.api.routes.dashboard import router as dashboard_router
from app.api.routes.health import router as health_router
from app.api.routes.investigations import router as investigations_router
from app.api.routes.rag import router as rag_router
from app.api.routes.reconciliation import router as reconciliation_router
from app.api.routes.recoveries import router as recoveries_router
from app.api.routes.variances import router as variances_router
from app.api.routes.ingest import router as ingest_router

api_router = APIRouter()
api_router.include_router(health_router)
api_router.include_router(auth_router)
api_router.include_router(dashboard_router)
api_router.include_router(variances_router)
api_router.include_router(reconciliation_router)
api_router.include_router(investigations_router)
api_router.include_router(recoveries_router)
api_router.include_router(rag_router)
api_router.include_router(ingest_router)