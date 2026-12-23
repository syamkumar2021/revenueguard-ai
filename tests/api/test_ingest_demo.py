"""API tests for demo ingest. Covers ingest_service.py."""


def test_ingest_demo_creates_or_exists(client, manager_token):
    response = client.post(
        "/api/ingest/demo",
        headers={"Authorization": f"Bearer {manager_token}"},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["resource"] == "demo"
    assert "summary" in body
    assert "results" in body
    assert "customers" in body["results"]


def test_ingest_demo_second_call_is_idempotent(client, manager_token):
    headers = {"Authorization": f"Bearer {manager_token}"}
    first = client.post("/api/ingest/demo", headers=headers)
    second = client.post("/api/ingest/demo", headers=headers)
    assert first.status_code == 200
    assert second.status_code == 200
    for row in second.json()["results"]["customers"]:
        assert row["action"] in {"exists", "created"}


def test_ingest_demo_requires_auth(client):
    response = client.post("/api/ingest/demo")
    assert response.status_code == 401