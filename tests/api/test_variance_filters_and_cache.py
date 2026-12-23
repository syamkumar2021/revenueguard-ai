"""New API tests: query filters, cache hit, existing case."""


def test_list_variances_with_filters(client, manager_token):
    response = client.get(
        "/api/variances",
        params={"status": "detected", "severity": "critical"},
        headers={"Authorization": f"Bearer {manager_token}"},
    )
    assert response.status_code == 200
    assert "items" in response.json()


def test_list_variances_cache_hit(client, manager_token):
    headers = {"Authorization": f"Bearer {manager_token}"}
    first = client.get("/api/variances", headers=headers)
    second = client.get("/api/variances", headers=headers)
    assert first.status_code == 200
    assert second.status_code == 200
    assert first.json() == second.json()


def test_dashboard_cache_hit(client, manager_token):
    headers = {"Authorization": f"Bearer {manager_token}"}
    first = client.get("/api/dashboard/summary", headers=headers)
    second = client.get("/api/dashboard/summary", headers=headers)
    assert first.status_code == 200
    assert second.status_code == 200
    assert first.json() == second.json()


def test_get_variance_id_one(client, manager_token):
    response = client.get(
        "/api/variances/1",
        headers={"Authorization": f"Bearer {manager_token}"},
    )
    assert response.status_code in {200, 404}