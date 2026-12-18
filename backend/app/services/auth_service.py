import hashlib
import hmac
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


# ── One-time account links (verify email, reset password) ────────────────────

EMAIL_VERIFY_TOKEN_TYPE = "email_verify"
PASSWORD_RESET_TOKEN_TYPE = "password_reset"
EMAIL_VERIFY_TOKEN_LIFETIME = timedelta(hours=24)
PASSWORD_RESET_TOKEN_LIFETIME = timedelta(minutes=30)


def password_fingerprint(password_hash: str) -> str:
    """Short fingerprint of a password hash, embedded in account-link tokens as ``pwh``.

    A link stops working once the password hash changes, which makes reset links
    single-use and kills links issued before a password change.
    """
    return hashlib.sha256((password_hash or "").encode("utf-8")).hexdigest()[:16]


def _create_account_link_token(
    user_id: int, password_hash: str, token_type: str, lifetime: timedelta
) -> str:
    payload = {
        "sub": str(user_id),
        "type": token_type,
        "pwh": password_fingerprint(password_hash),
        "exp": datetime.now(timezone.utc) + lifetime,
    }
    return jwt.encode(payload, settings.SECRET_KEY, algorithm=settings.ALGORITHM)


def create_email_verify_token(user_id: int, password_hash: str) -> str:
    return _create_account_link_token(
        user_id, password_hash, EMAIL_VERIFY_TOKEN_TYPE, EMAIL_VERIFY_TOKEN_LIFETIME
    )


def create_password_reset_token(user_id: int, password_hash: str) -> str:
    return _create_account_link_token(
        user_id, password_hash, PASSWORD_RESET_TOKEN_TYPE, PASSWORD_RESET_TOKEN_LIFETIME
    )


def verify_account_link_token(token: str, expected_type: str) -> Optional[tuple[int, str]]:
    """Return ``(user_id, pwh)`` for a valid, unexpired token of ``expected_type``, else None."""
    payload = verify_token(token)
    if not payload or payload.get("type") != expected_type:
        return None
    user_id, pwh = payload.get("sub"), payload.get("pwh")
    if not isinstance(user_id, str) or not user_id.isdigit() or not isinstance(pwh, str):
        return None
    return int(user_id), pwh


def password_fingerprint_matches(password_hash: str, pwh: str) -> bool:
    return hmac.compare_digest(password_fingerprint(password_hash), pwh)


def create_session_refresh_token(user_id: int, password_hash: str) -> str:
    """Refresh token bound to the user's current password (``pwh``).

    A password reset changes the hash, so every refresh token issued before it stops
    working: a stolen session can't outlive the owner resetting the password.
    """
    return create_refresh_token({"sub": str(user_id), "pwh": password_fingerprint(password_hash)})


def refresh_token_matches_password(payload: dict, password_hash: str) -> bool:
    """False when a refresh token was issued for an earlier password of the user.

    Tokens minted before the binding existed carry no ``pwh``; they pass here, and
    ``account_service.refresh_token_allowed`` rejects them after a password reset.
    """
    pwh = payload.get("pwh")
    if pwh is None:
        return True
    return isinstance(pwh, str) and password_fingerprint_matches(password_hash, pwh)
