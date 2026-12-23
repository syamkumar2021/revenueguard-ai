def test_login_success(client):
    response = client.post(
        "/api/auth/login",
        json={"email": "manager@revenueguard.ai", "password": "manager123"},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["token_type"] == "bearer"
    assert "access_token" in body
    assert body["role"] == "finance_manager"


def test_login_wrong_password(client):
    response = client.post(
        "/api/auth/login",
        json={"email": "manager@revenueguard.ai", "password": "wrong"},
    )
    assert response.status_code == 401


def test_variances_requires_auth(client):
    response = client.get("/api/variances")
    assert response.status_code == 401