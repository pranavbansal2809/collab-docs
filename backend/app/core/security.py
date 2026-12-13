from datetime import datetime, timedelta, timezone
import uuid

import jwt
from pwdlib import PasswordHash

from app.core.config import get_settings

password_hasher = PasswordHash.recommended()


class InvalidTokenError(Exception):
    """Raised when a JWT is malformed, expired, or fails signature verification."""


def hash_password(plain_password: str) -> str:
    """Hash a plaintext password using Argon2id."""
    return password_hasher.hash(plain_password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a plaintext password against a stored Argon2id hash."""
    return password_hasher.verify(plain_password, hashed_password)


def create_access_token(subject: uuid.UUID) -> tuple[str, int]:
    """Create a signed HS256 JWT access token and return (token, expires_in_seconds)."""
    settings = get_settings()
    now = datetime.now(timezone.utc)
    expires_delta = timedelta(minutes=settings.jwt_access_token_expire_minutes)
    expire_at = now + expires_delta

    payload = {
        "sub": str(subject),
        "iat": int(now.timestamp()),
        "exp": int(expire_at.timestamp()),
    }
    token = jwt.encode(
        payload,
        settings.jwt_secret_key,
        algorithm=settings.jwt_algorithm,
    )
    return token, int(expires_delta.total_seconds())


def decode_access_token(token: str) -> uuid.UUID:
    """Decode and validate a JWT access token, returning the user UUID."""
    settings = get_settings()
    try:
        payload = jwt.decode(
            token,
            settings.jwt_secret_key,
            algorithms=[settings.jwt_algorithm],
        )
        raw_subject = payload.get("sub")
        if not raw_subject:
            raise InvalidTokenError("Token missing subject claim.")
        return uuid.UUID(str(raw_subject))
    except (jwt.PyJWTError, ValueError) as exc:
        raise InvalidTokenError("Invalid or expired access token.") from exc