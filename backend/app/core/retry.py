import asyncio
import logging
from collections.abc import Awaitable, Callable
from typing import TypeVar

logger = logging.getLogger(__name__)
T = TypeVar("T")


async def retry_async(
    func: Callable[[], Awaitable[T]],
    retries: int = 2,
    delay_seconds: float = 0.5,
    label: str = "operation",
) -> T:
    last_error: Exception | None = None
    for attempt in range(retries + 1):
        try:
            return await func()
        except Exception as e:
            last_error = e
            if attempt >= retries:
                break
            logger.warning("%s failed (attempt %s): %s", label, attempt + 1, e)
            await asyncio.sleep(delay_seconds)
    assert last_error is not None
    raise last_error