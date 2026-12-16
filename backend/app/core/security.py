"""Password hashing and JWT helpers. Never log passwords, hashes or tokens."""
from datetime import datetime, timedelta, timezone

import bcrypt
import jwt

from app.core.config import settings

BCRYPT_ROUNDS = 12


class TokenError(Exception):
    """Token is invalid, tampered with or expired."""


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt(BCRYPT_ROUNDS)).decode("ascii")


# Used to spend comparable time when the email is unknown (limits user enumeration by timing).
_DUMMY_HASH = hash_password("spenit-dummy-password-1")


def verify_password(password: str, hashed: str | None) -> bool:
    """Constant-time verification (bcrypt). Returns False for any malformed input."""
    try:
        return bcrypt.checkpw(password.encode("utf-8"), (hashed or _DUMMY_HASH).encode("ascii")) and hashed is not None
    except (ValueError, TypeError):
        return False


def create_access_token(user_id: int) -> tuple[str, int]:
    """Return (token, expires_in_seconds)."""
    now = datetime.now(timezone.utc)
    expires_delta = timedelta(minutes=settings.access_token_expire_minutes)
    payload = {
        "sub": str(user_id),
        "iat": now,
        "exp": now + expires_delta,
        "type": "access",
    }
    token = jwt.encode(payload, settings.secret_key, algorithm=settings.jwt_algorithm)
    return token, int(expires_delta.total_seconds())


def decode_access_token(token: str) -> int:
    """Validate signature, expiry and claims; return the user id."""
    try:
        payload = jwt.decode(
            token,
            settings.secret_key,
            algorithms=[settings.jwt_algorithm],
            options={"require": ["exp", "iat", "sub"]},
        )
        if payload.get("type") != "access":
            raise TokenError("wrong token type")
        return int(payload["sub"])
    except (jwt.PyJWTError, ValueError, TypeError) as exc:
        raise TokenError("invalid token") from exc
