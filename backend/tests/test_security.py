"""Unit tests for security functions (hashing & JWT)."""
from datetime import timedelta
import pytest
from app.core.exceptions import AuthenticationException
from app.core.security import (
    create_access_token,
    decode_access_token,
    hash_password,
    verify_password,
)


def test_password_hashing():
    raw_password = "SecurePassword123!"
    hashed = hash_password(raw_password)
    
    assert hashed != raw_password
    assert verify_password(raw_password, hashed) is True
    assert verify_password("WrongPassword123!", hashed) is False


def test_jwt_token_lifecycle():
    user_payload = {"sub": "67c8f0010000000000000001", "role": "developer"}
    token = create_access_token(user_payload, expires_delta=timedelta(minutes=15))
    
    assert isinstance(token, str)
    assert len(token) > 20
    
    decoded = decode_access_token(token)
    assert decoded["sub"] == "67c8f0010000000000000001"
    assert decoded["role"] == "developer"
    assert "exp" in decoded


def test_jwt_token_expired():
    user_payload = {"sub": "67c8f0010000000000000001"}
    # Token that expired 5 minutes ago
    expired_token = create_access_token(user_payload, expires_delta=timedelta(minutes=-5))
    
    with pytest.raises(AuthenticationException) as exc_info:
        decode_access_token(expired_token)
    assert "expired" in str(exc_info.value.detail).lower()
