import time
from typing import Any

_STORE: dict[str, tuple[float, Any]] = {}


def cache_get(key: str) -> Any | None:
    item = _STORE.get(key)
    if item is None:
        return None
    expires_at, value = item
    if expires_at < time.time():
        _STORE.pop(key, None)
        return None
    return value


def cache_set(key: str, value: Any, ttl_seconds: int = 30) -> None:
    _STORE[key] = (time.time() + ttl_seconds, value)


def cache_clear() -> None:
    _STORE.clear()