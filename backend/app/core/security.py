"""Security utilities: password hashing (bcrypt), JWT token management, and secret encryption."""
import base64
import hashlib
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, Optional
import bcrypt
import jwt
from cryptography.fernet import Fernet, InvalidToken
from app.config import settings
from app.core.exceptions import AuthenticationException


def hash_password(password: str) -> str:
    """Hash a plaintext password with bcrypt salt."""
    salt = bcrypt.gensalt(rounds=12)
    hashed = bcrypt.hashpw(password.encode("utf-8"), salt)
    return hashed.decode("utf-8")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a plaintext password against a bcrypt hash."""
    try:
        return bcrypt.checkpw(
            plain_password.encode("utf-8"),
            hashed_password.encode("utf-8")
        )
    except Exception:
        return False


def create_access_token(
    data: Dict[str, Any],
    expires_delta: Optional[timedelta] = None
) -> str:
    """Create a signed JWT access token."""
    to_encode = data.copy()
    now = datetime.now(timezone.utc)
    if expires_delta:
        expire = now + expires_delta
    else:
        expire = now + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    
    to_encode.update({
        "exp": expire,
        "iat": now,
        "nbf": now
    })
    encoded_jwt = jwt.encode(
        to_encode,
        settings.JWT_SECRET_KEY,
        algorithm=settings.JWT_ALGORITHM
    )
    return encoded_jwt


def decode_access_token(token: str) -> Dict[str, Any]:
    """Decode and validate a JWT access token."""
    try:
        payload = jwt.decode(
            token,
            settings.JWT_SECRET_KEY,
            algorithms=[settings.JWT_ALGORITHM]
        )
        return payload
    except jwt.ExpiredSignatureError:
        raise AuthenticationException("Your session has expired. Please sign in again to continue.")
    except jwt.InvalidTokenError:
        raise AuthenticationException("Your authentication token is invalid. Please sign in again.")


def _get_fernet() -> Fernet:
    """Derive a valid 32-byte URL-safe Fernet key from configuration."""
    raw_secret = (settings.GITHUB_TOKEN_ENCRYPTION_KEY or settings.JWT_SECRET_KEY).encode("utf-8")
    digest = hashlib.sha256(raw_secret).digest()
    return Fernet(base64.urlsafe_b64encode(digest))


def encrypt_secret(plaintext: str) -> str:
    """Encrypt a sensitive token (e.g. GitHub OAuth access token) for database persistence."""
    if not plaintext:
        return ""
    return _get_fernet().encrypt(plaintext.encode("utf-8")).decode("utf-8")


def decrypt_secret(ciphertext: str) -> str:
    """Decrypt a stored encrypted token."""
    if not ciphertext:
        return ""
    try:
        return _get_fernet().decrypt(ciphertext.encode("utf-8")).decode("utf-8")
    except InvalidToken:
        raise AuthenticationException("Your stored GitHub credentials could not be verified. Please reconnect your GitHub account.")


def create_oauth_state_token(user_id: str) -> str:
    """Create a short-lived signed state JWT to prevent CSRF during GitHub OAuth."""
    return create_access_token(
        {"sub": user_id, "purpose": "github_oauth_state"},
        expires_delta=timedelta(minutes=15),
    )


def verify_oauth_state_token(state: str, expected_user_id: str) -> None:
    """Verify the signed OAuth state token matches the authenticated user."""
    payload = decode_access_token(state)
    if payload.get("purpose") != "github_oauth_state" or payload.get("sub") != expected_user_id:
        raise AuthenticationException("The GitHub authorization state could not be verified. Please restart the connection flow.")
