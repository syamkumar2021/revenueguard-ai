"""
Background worker.

Consumes Kafka events and triggers reconciliation for the contract on that event.
Does NOT scan all contracts on a timer — that would open cases without a source event.
"""

import asyncio
import logging
import sys
from pathlib import Path

# Allow "python workers/variance_worker.py" to find the app package
sys.path.append(str(Path(__file__).resolve().parents[1]))

from app.core.logging import setup_logging
from app.db.session import init_db
from app.kafka.consumer import consume_events
from app.services.reconciliation import handle_incoming_event

setup_logging()
logger = logging.getLogger(__name__)


async def main() -> None:
    logger.info("Starting RevenueGuard variance worker (event-driven only)")
    try:
        await init_db()
    except Exception as e:
        logger.error("Worker database init failed: %s", e)

    # Only Kafka events open / update cases. No scheduled full-ledger scan.
    await consume_events(handle_incoming_event)


if __name__ == "__main__":
    asyncio.run(main())