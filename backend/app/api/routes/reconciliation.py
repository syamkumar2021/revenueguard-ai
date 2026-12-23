"""
Reconciliation and event simulation endpoints.
"""

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.kafka.producer import publish_event
from app.kafka.topics import BILLING_EVENTS, CONTRACT_EVENTS, PAYMENT_EVENTS, USAGE_EVENTS
from app.services.reconciliation import reconcile_all_active_contracts, reconcile_contract

router = APIRouter(prefix="/api/reconciliation", tags=["reconciliation"])

TOPIC_MAP = {
    "contract": CONTRACT_EVENTS,
    "usage": USAGE_EVENTS,
    "billing": BILLING_EVENTS,
    "payment": PAYMENT_EVENTS,
}


class SimulateEventRequest(BaseModel):
    event_type: str = "invoice.updated"
    contract_id: int
    source: str = "billing"


@router.post("/run")
async def run_reconciliation(db: AsyncSession = Depends(get_db)):
    results = await reconcile_all_active_contracts(session=db, trigger="manual")
    return {"scanned": len(results), "results": results}


@router.post("/contracts/{contract_id}")
async def run_contract_reconciliation(contract_id: int, db: AsyncSession = Depends(get_db)):
    result = await reconcile_contract(session=db, contract_id=contract_id, trigger="manual")
    if result is None:
        raise HTTPException(status_code=404, detail="Contract not found")
    return result


@router.post("/simulate-event")
async def simulate_event(payload: SimulateEventRequest):
    topic = TOPIC_MAP.get(payload.source, BILLING_EVENTS)
    event = {
        "event_type": payload.event_type,
        "contract_id": payload.contract_id,
        "source": payload.source,
    }
    await publish_event(topic, event, key=str(payload.contract_id))
    return {"published": True, "topic": topic, "event": event}