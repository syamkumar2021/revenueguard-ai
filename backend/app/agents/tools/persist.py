import json
import logging
from decimal import Decimal
from typing import Any, Optional

from sqlalchemy.ext.asyncio import AsyncSession
from app.db.models.investigation import AgentExecution, Evidence

logger = logging.getLogger(__name__)


async def save_agent_run(session, investigation_id, agent_name, output, status="completed"):
    session.add(
        AgentExecution(
            investigation_id=investigation_id,
            agent_name=agent_name,
            status=status,
            input_data=None,
            output_data=json.dumps(output, default=str),
            duration_ms=None,
        )
    )
    await session.flush()
    logger.info("Agent %s completed for investigation %s", agent_name, investigation_id)


async def save_evidence(session, investigation_id, evidence_type, source, content, confidence=Decimal("90.00")):
    session.add(
        Evidence(
            investigation_id=investigation_id,
            evidence_type=evidence_type,
            source=source,
            content=content,
            confidence=confidence,
        )
    )
    await session.flush()