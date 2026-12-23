"""
Lightweight Playwright evidence service.
Serves mock portals and collects screenshots.
"""

import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1]))

import uvicorn
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from app.services.evidence_playwright import collect_portal_evidence

app = FastAPI(title="RevenueGuard Evidence Service", version="0.1.0")

PORTALS = Path(__file__).resolve().parents[1] / "app" / "mocks" / "portals"
PORTALS.mkdir(parents=True, exist_ok=True)
app.mount("/portals", StaticFiles(directory=str(PORTALS)), name="portals")


class CollectRequest(BaseModel):
    contract_number: str = "CNT-2026-0012"


@app.get("/health")
async def health():
    return {"status": "ok", "service": "evidence"}


@app.post("/collect")
async def collect(payload: CollectRequest):
    return await collect_portal_evidence(payload.contract_number)


if __name__ == "__main__":
    uvicorn.run("workers.evidence_server:app", host="0.0.0.0", port=8090, reload=False)