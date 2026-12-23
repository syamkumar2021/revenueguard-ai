"""New tests: cache expiry + global error handlers."""

from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient

from app.core.cache import cache_get, cache_set
from app.core.errors import register_error_handlers


def test_expired_cache_is_dropped():
    cache_set("expired-key", {"n": 9}, ttl_seconds=-1)
    assert cache_get("expired-key") is None


def test_http_exception_handler_shape():
    mini = FastAPI()
    register_error_handlers(mini)

    @mini.get("/missing")
    def missing():
        raise HTTPException(status_code=404, detail="not found")

    client = TestClient(mini)
    response = client.get("/missing")
    assert response.status_code == 404
    body = response.json()
    assert body["ok"] is False
    assert body["error"] == "not found"


def test_unhandled_exception_handler_shape():
    mini = FastAPI()
    register_error_handlers(mini)

    @mini.get("/crash")
    def crash():
        raise RuntimeError("boom")

    client = TestClient(mini, raise_server_exceptions=False)
    response = client.get("/crash")
    assert response.status_code == 500
    assert response.json()["ok"] is False