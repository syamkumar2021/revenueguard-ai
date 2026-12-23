"""Extra auth tests to cover /token and /me."""


def test_swagger_token_login(client):
    response = client.post(
        "/api/auth/token",
        data={"username": "manager@revenueguard.ai", "password": "manager123"},
    )
    assert response.status_code == 200
    assert response.json()["token_type"] == "bearer"


def test_login_unknown_user(client):
    response = client.post(
        "/api/auth/login",
        json={"email": "nobody@revenueguard.ai", "password": "x"},
    )
    assert response.status_code == 401


def test_me_requires_auth(client):
    response = client.get("/api/auth/me")
    assert response.status_code == 401


def test_me_with_token(client, manager_token):
    response = client.get(
        "/api/auth/me",
        headers={"Authorization": f"Bearer {manager_token}"},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["email"] == "manager@revenueguard.ai"