"""
Simple async Kafka producer.
"""

import json
import logging
from typing import Any, Optional

from aiokafka import AIOKafkaProducer

from config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()

_producer: Optional[AIOKafkaProducer] = None


async def get_producer() -> AIOKafkaProducer:
    global _producer
    if _producer is None:
        _producer = AIOKafkaProducer(
            bootstrap_servers=settings.KAFKA_BOOTSTRAP_SERVERS,
            client_id=settings.KAFKA_CLIENT_ID,
            value_serializer=lambda v: json.dumps(v).encode("utf-8"),
            key_serializer=lambda v: v.encode("utf-8") if v else None,
        )
        await _producer.start()
        logger.info("Kafka producer started: %s", settings.KAFKA_BOOTSTRAP_SERVERS)
    return _producer


async def publish_event(topic: str, event: dict[str, Any], key: Optional[str] = None) -> None:
    producer = await get_producer()
    await producer.send_and_wait(topic, event, key=key)
    logger.info("Published event to %s: %s", topic, event.get("event_type", "unknown"))


async def stop_producer() -> None:
    global _producer
    if _producer is not None:
        await _producer.stop()
        _producer = None
        logger.info("Kafka producer stopped")