"""
Ingest APIs. Demo data is loaded from backend/sample_data/bundle.json.
"""

import json
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import require_roles
from app.core.cache import cache_clear
from app.db.models.user import User, UserRole
from app.db.session import get_db
from app.services.ingest_service import ingest_bundle, reset_demo_ledger

router = APIRouter(prefix="/api/ingest", tags=["ingest"])

BUNDLE_FILE = Path(__file__).resolve().parents[3] / "sample_data" / "bundle.json"


def _summarize(results: dict) -> dict:
    summary = {}
    for name, rows in results.items():
        counts = {"created": 0, "exists": 0, "skipped": 0}
        for row in rows:
            action = row.get("action")
            if action in counts:
                counts[action] += 1
        summary[name] = counts
    return summary


@router.post("/reset")
async def reset_and_reload_demo(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.FINANCE_MANAGER, UserRole.FINANCE_ANALYST)),
):
    """Clear cases, invoices, periods, then reload backend/sample_data/bundle.json."""
    import json

    await reset_demo_ledger(db)
    if not BUNDLE_FILE.exists():
        raise HTTPException(status_code=404, detail=f"Missing {BUNDLE_FILE}")
    payload = json.loads(BUNDLE_FILE.read_text(encoding="utf-8"))
    result = await ingest_bundle(db, payload)
    cache_clear()
    return {"resource": "reset", "cleared": True, "results": result}

@router.post("/demo")
async def load_demo_bundle(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.FINANCE_ANALYST, UserRole.FINANCE_MANAGER)),
):
    """
    Load packaged demo data.
    Safe to run again: existing customers/contracts/invoices/periods are not duplicated.
    """
    if not BUNDLE_FILE.exists():
        raise HTTPException(status_code=404, detail="sample_data/bundle.json not found")

    payload = json.loads(BUNDLE_FILE.read_text(encoding="utf-8"))
    results = await ingest_bundle(db, payload)
    cache_clear()
    return {
        "resource": "demo",
        "source": "sample_data/bundle.json",
        "summary": _summarize(results),
        "results": results,
    }