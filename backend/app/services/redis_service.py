"""
Redis caching service.
Gracefully degrades (no-op) when Redis is unavailable.
"""

from __future__ import annotations

import json
import time
from typing import Any, Optional

from app.config import settings
from app.utils.logger import logger

CACHE_TTL_DEFAULT = 86400  # 24 hours

# Bound every Redis round trip: a hung Redis must not hang request threads.
SOCKET_TIMEOUT_SECONDS = 2
# How often to retry connecting after Redis was unreachable (e.g. down at startup).
RECONNECT_INTERVAL_SECONDS = 30

_redis = None
_last_connect_attempt: float | None = None


def _connect() -> None:
    """Try to (re)create the shared client; leave ``_redis`` as None on failure."""
    global _redis, _last_connect_attempt
    _last_connect_attempt = time.monotonic()
    try:
        import redis as redis_lib

        client = redis_lib.from_url(
            settings.REDIS_URL,
            decode_responses=True,
            socket_connect_timeout=SOCKET_TIMEOUT_SECONDS,
            socket_timeout=SOCKET_TIMEOUT_SECONDS,
        )
        client.ping()
        _redis = client
        logger.info("Redis connected")
    except Exception as exc:
        _redis = None
        logger.warning("Redis unavailable (%s) — caching disabled", exc)


_connect()


def get_client():
    """Return the shared Redis client, or None when Redis is unavailable.

    If Redis was unreachable, a new connection is attempted at most once every
    ``RECONNECT_INTERVAL_SECONDS``, so the app recovers without a restart.
    """
    if _redis is None and (
        _last_connect_attempt is None
        or time.monotonic() - _last_connect_attempt >= RECONNECT_INTERVAL_SECONDS
    ):
        _connect()
    return _redis


def _get(key: str) -> Optional[str]:
    client = get_client()
    if not client:
        return None
    try:
        return client.get(key)
    except Exception as exc:
        logger.debug("Redis GET error: %s", exc)
        return None


def _set(key: str, value: str, ttl: int) -> None:
    client = get_client()
    if not client:
        return
    try:
        client.setex(key, ttl, value)
    except Exception as exc:
        logger.debug("Redis SET error: %s", exc)


def cache_curriculum(key: str, data: Any, ttl: int = CACHE_TTL_DEFAULT) -> None:
    _set(key, json.dumps(data), ttl)


def get_cached_curriculum(key: str) -> Optional[Any]:
    raw = _get(key)
    if raw is None:
        return None
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        return None


class RedisUnavailableError(Exception):
    pass


def revoke_refresh_token(jti: str, ttl_days: int = 30) -> None:
    """Mark a refresh token's ``jti`` as revoked.

    Unlike cache writes this must not fail silently: a caller that believes a token
    was revoked when it wasn't (e.g. logout) would leave it usable.
    """
    # TTL should ideally match the remaining life of the token, but a fixed upper bound is safe.
    ttl_seconds = ttl_days * 24 * 60 * 60
    client = get_client()
    if not client:
        raise RedisUnavailableError("Redis is not configured or unavailable")
    try:
        client.setex(f"revoked_token:{jti}", ttl_seconds, "1")
    except Exception as exc:
        logger.error("Redis error revoking refresh token: %s", exc)
        raise RedisUnavailableError("Redis encountered an error") from exc


def consume_refresh_token(jti: str, ttl_days: int = 30) -> bool:
    """Atomically mark a refresh token as used.

    Returns True for the first caller and False if the ``jti`` was already consumed
    or revoked, so two concurrent refreshes with one token can't both succeed.
    """
    client = get_client()
    if not client:
        raise RedisUnavailableError("Redis is not configured or unavailable")
    try:
        created = client.set(f"revoked_token:{jti}", "1", nx=True, ex=ttl_days * 24 * 60 * 60)
    except Exception as exc:
        logger.error("Redis error consuming refresh token: %s", exc)
        raise RedisUnavailableError("Redis encountered an error") from exc
    return bool(created)


def _password_reset_key(user_id: int) -> str:
    return f"pw_reset:{user_id}"


def mark_password_reset(user_id: int, ttl_days: int = 30) -> None:
    """Record that ``user_id`` reset their password, for refresh tokens without ``pwh``.

    Raises instead of failing silently: a reset that believes old sessions ended when
    they didn't would leave a stolen refresh token usable.
    """
    client = get_client()
    if not client:
        raise RedisUnavailableError("Redis is not configured or unavailable")
    try:
        client.setex(_password_reset_key(user_id), ttl_days * 24 * 60 * 60, "1")
    except Exception as exc:
        logger.error("Redis error marking password reset: %s", exc)
        raise RedisUnavailableError("Redis encountered an error") from exc


def password_reset_marked(user_id: int) -> bool:
    """True if ``user_id`` reset their password within the refresh-token lifetime."""
    client = get_client()
    if not client:
        raise RedisUnavailableError("Redis is not configured or unavailable")
    try:
        return bool(client.exists(_password_reset_key(user_id)))
    except Exception as exc:
        logger.error("Redis error reading password reset marker: %s", exc)
        raise RedisUnavailableError("Redis encountered an error") from exc


def incr_with_ttl(key: str, ttl_seconds: int) -> int:
    """Increment a counter and (re)set its TTL; returns the new value.

    Raises ``RedisUnavailableError`` instead of degrading, for callers that must
    fail closed when they can't count (e.g. the guest account daily cap).
    """
    client = get_client()
    if not client:
        raise RedisUnavailableError("Redis is not configured or unavailable")
    try:
        pipe = client.pipeline()
        pipe.incr(key)
        pipe.expire(key, ttl_seconds)
        count, _ = pipe.execute()
        return int(count)
    except Exception as exc:
        logger.error("Redis error incrementing %s: %s", key, exc)
        raise RedisUnavailableError("Redis encountered an error") from exc
