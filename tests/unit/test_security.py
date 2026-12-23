"""Unit tests for password hash and JWT."""

from app.core.security import create_access_token, decode_access_token, hash_password, verify_password


def test_password_hash_and_verify():
    hashed = hash_password("manager123")
    assert hashed != "manager123"
    assert verify_password("manager123", hashed) is True
    assert verify_password("wrong", hashed) is False


def test_jwt_roundtrip():
    token = create_access_token("manager@revenueguard.ai", "finance_manager")
    payload = decode_access_token(token)
    assert payload is not None
    assert payload["sub"] == "manager@revenueguard.ai"
    assert payload["role"] == "finance_manager"


def test_invalid_token():
    assert decode_access_token("not-a-token") is None