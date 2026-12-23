"""API tests for public health endpoints."""


def test_root(client):
    response = client.get("/")
    assert response.status_code == 200
    assert "RevenueGuard" in response.json()["message"]


def test_health(client):
    response = client.get("/health")
    assert response.status_code == 200
    body = response.json()
    assert body.get("status") in {"ok", "degraded"}
    assert "service" in body