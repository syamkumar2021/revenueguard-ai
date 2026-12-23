"""
Simple async Kafka consumer.
"""

import json
import logging
from collections.abc import Awaitable, Callable
from typing import Any

from aiokafka import AIOKafkaConsumer

from app.kafka.topics import RECONCILE_TOPICS
from config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()

EventHandler = Callable[[str, dict[str, Any]], Awaitable[None]]


def _decode_value(value: bytes | None) -> dict[str, Any]:
    if not value:
        return {}
    return json.loads(value.decode("utf-8"))


async def consume_events(handler: EventHandler) -> None:
    consumer = AIOKafkaConsumer(
        *RECONCILE_TOPICS,
        bootstrap_servers=settings.KAFKA_BOOTSTRAP_SERVERS,
        group_id=settings.KAFKA_CONSUMER_GROUP,
        client_id=f"{settings.KAFKA_CLIENT_ID}-consumer",
        enable_auto_commit=True,
        auto_offset_reset="earliest",
    )
    await consumer.start()
    logger.info("Kafka consumer started. Topics: %s", ", ".join(RECONCILE_TOPICS))

    try:
        async for message in consumer:
            try:
                event = _decode_value(message.value)
                logger.info(
                    "Received event from %s: %s",
                    message.topic,
                    event.get("event_type", "unknown"),
                )
                await handler(message.topic, event)
            except Exception:
                logger.exception("Failed to process Kafka message from %s", message.topic)
    finally:
        await consumer.stop()
        logger.info("Kafka consumer stopped")