"""
RevenueGuard AI - FastAPI entry point.
"""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text

from app.api.routes import api_router
from app.core.logging import setup_logging
from app.db.session import engine, init_db
from app.services.user_seed import seed_demo_users
from config import get_settings

from app.core.errors import register_error_handlers
from app.core.observability import setup_observability

setup_logging()
setup_observability()
logger = logging.getLogger(__name__)
settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application startup and shutdown events."""
    logger.info("Starting %s ...", settings.APP_NAME)

    try:
        async with engine.begin() as conn:
            await conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
        await init_db()
        from app.services.user_seed import seed_demo_users
        await seed_demo_users()
        
        logger.info("Database ready")
    except Exception as e:
        logger.error("Database initialization failed: %s", e)

    yield

    logger.info("Shutting down %s ...", settings.APP_NAME)
    await engine.dispose()


app = FastAPI(
    title=settings.APP_NAME,
    description="Autonomous Contract-to-Cash Revenue Protection & Recovery Platform",
    version="0.3.0",
    lifespan=lifespan,
)

register_error_handlers(app)
app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_router)