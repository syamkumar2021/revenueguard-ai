"""Unit tests for cache and retry helpers."""

import pytest

from app.core.cache import cache_clear, cache_get, cache_set
from app.core.retry import retry_async


def test_cache_set_and_get():
    cache_clear()
    cache_set("k", {"n": 1}, ttl_seconds=30)
    assert cache_get("k") == {"n": 1}


def test_cache_miss():
    cache_clear()
    assert cache_get("missing") is None


@pytest.mark.asyncio
async def test_retry_succeeds_on_second_try():
    calls = {"n": 0}

    async def flaky():
        calls["n"] += 1
        if calls["n"] == 1:
            raise RuntimeError("once")
        return "ok"

    result = await retry_async(flaky, retries=2, delay_seconds=0.01, label="unit")
    assert result == "ok"
    assert calls["n"] == 2


@pytest.mark.asyncio
async def test_retry_gives_up():
    async def always_fail():
        raise RuntimeError("nope")

    with pytest.raises(RuntimeError):
        await retry_async(always_fail, retries=1, delay_seconds=0.01, label="unit")