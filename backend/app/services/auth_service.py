import uuid
from datetime import datetime, timedelta, timezone
from typing import Optional

import bcrypt
import jwt
from jwt import PyJWTError as JWTError

from app.config import settings

# ── Password helpers ─────────────────────────────────────────────────────────


def hash_password(password: str) -> str:
    """Hash a password with bcrypt, capping at bcrypt's 72-byte input limit."""
    pw_bytes = password.encode("utf-8")[:72]
    return bcrypt.hashpw(pw_bytes, bcrypt.gensalt()).decode("utf-8")


def verify_password(plain: str, hashed: str) -> bool:
    """Verify a plaintext password against a stored bcrypt hash."""
    if not plain or not hashed:
        return False
    try:
        return bcrypt.checkpw(plain.encode("utf-8")[:72], hashed.encode("utf-8"))
    except (ValueError, TypeError):
        return False


# Hash of a random secret, checked when there is no usable stored hash, so a login for an
# unknown email costs the same bcrypt work as one for a real account (no user enumeration).
_DUMMY_HASH = hash_password(uuid.uuid4().hex)


def verify_login_password(plain: str, hashed: str | None) -> bool:
    """Verify a login password, always running exactly one bcrypt check.

    Use this on login paths where ``hashed`` may be missing (unknown user) or unusable.
    """
    candidate = (plain or "").encode("utf-8")[:72]
    if hashed:
        try:
            return bool(plain) and bcrypt.checkpw(candidate, hashed.encode("utf-8"))
        except (ValueError, TypeError):
            pass  # malformed stored hash: fall through to the dummy check
    bcrypt.checkpw(candidate, _DUMMY_HASH.encode("utf-8"))
    return False


# ── Token helpers ────────────────────────────────────────────────────────────


def create_access_token(data: dict) -> str:
    payload = data.copy()
    expire = datetime.now(timezone.utc) + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    payload.update({"exp": expire, "type": "access"})
    return jwt.encode(payload, settings.SECRET_KEY, algorithm=settings.ALGORITHM)


def create_refresh_token(data: dict) -> str:
    payload = data.copy()
    expire = datetime.now(timezone.utc) + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)
    payload.update({"exp": expire, "type": "refresh", "jti": str(uuid.uuid4())})
    return jwt.encode(payload, settings.SECRET_KEY, algorithm=settings.ALGORITHM)


def create_ws_ticket(user_id: int) -> str:
    """Short-lived ticket that authenticates one WebSocket connection."""
    expire = datetime.now(timezone.utc) + timedelta(seconds=30)
    payload = {"sub": str(user_id), "type": "ws_ticket", "exp": expire}
    return jwt.encode(payload, settings.SECRET_KEY, algorithm=settings.ALGORITHM)


def verify_token(token: str) -> Optional[dict]:
    try:
        return jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
    except JWTError:
        return None
