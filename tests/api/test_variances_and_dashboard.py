"""API tests for variances and dashboard."""


def test_list_variances(client, manager_token):
    response = client.get(
        "/api/variances",
        headers={"Authorization": f"Bearer {manager_token}"},
    )
    assert response.status_code == 200
    body = response.json()
    assert "items" in body


def test_dashboard_summary(client, manager_token):
    response = client.get(
        "/api/dashboard/summary",
        headers={"Authorization": f"Bearer {manager_token}"},
    )
    assert response.status_code == 200
    body = response.json()
    assert "revenue_at_risk" in body
    assert "customer_count" in body


def test_variance_not_found(client, manager_token):
    response = client.get(
        "/api/variances/999999",
        headers={"Authorization": f"Bearer {manager_token}"},
    )
    assert response.status_code == 404