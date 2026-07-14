"""Unit tests for security utilities."""

from core.security import create_access_token, decode_token, get_password_hash, verify_password


def test_password_hashing():
    password = "securepassword123"
    hashed = get_password_hash(password)
    assert hashed != password
    assert verify_password(password, hashed)
    assert not verify_password("wrongpassword", hashed)


def test_jwt_tokens():
    token = create_access_token("user-123", extra_claims={"role": "admin"})
    payload = decode_token(token)
    assert payload["sub"] == "user-123"
    assert payload["type"] == "access"
    assert payload["role"] == "admin"
