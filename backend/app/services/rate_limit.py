"""Fixed-window rate limiting on the shared Redis client.

Each (bucket, identity) pair gets a counter keyed by the current window, so the
key name rolls over by itself and ``EXPIRE`` only needs to outlive the window.
If Redis is unavailable the limiter fails open (and logs), so an outage of the
cache never locks users out of the app.
"""

import time
from dataclasses import dataclass
from typing import Optional

from fastapi import HTTPException

from app.services import redis_service
from app.utils.logger import logger


@dataclass(frozen=True)
class Limit:
    bucket: str
    max_hits: int
    window_seconds: int


# Login is keyed by email: behind the Nginx/Docker proxy the client IP is not
# reliable, and per-account limits are what stop password guessing.
LOGIN = Limit("login", max_hits=10, window_seconds=15 * 60)
SIGNUP = Limit("signup", max_hits=5, window_seconds=60 * 60)
# Both send email to an address the caller names, so they are limited per email.
RESEND_VERIFICATION = Limit("resend-verification", max_hits=3, window_seconds=60 * 60)
FORGOT_PASSWORD = Limit("forgot-password", max_hits=3, window_seconds=60 * 60)
GENERATE_SUMMARY = Limit("generate-summary", max_hits=20, window_seconds=60 * 60)
GENERATE_QUIZ = Limit("generate-quiz", max_hits=10, window_seconds=60 * 60)
ASK_TUTOR = Limit("ask-tutor", max_hits=30, window_seconds=60 * 60)
RECOMMENDATIONS = Limit("recommendations", max_hits=10, window_seconds=60 * 60)
PLAYLIST_EXTRACT = Limit("playlist-extract", max_hits=10, window_seconds=60 * 60)


def _incr_window(key: str, window_seconds: int) -> Optional[int]:
    """Increment ``key`` and return the new count, or None if Redis is unavailable."""
    client = redis_service.get_client()
    if client is None:
        return None
    try:
        pipe = client.pipeline()
        pipe.incr(key)
        pipe.expire(key, window_seconds + 5)
        count, _ = pipe.execute()
        return int(count)
    except Exception as exc:
        logger.warning("Rate limiter Redis error (failing open): %s", exc)
        return None


def enforce(limit: Limit, identity: str) -> None:
    """Count one hit for ``identity`` and raise 429 once the window's quota is used."""
    now = int(time.time())
    window_start = now - (now % limit.window_seconds)
    key = f"ratelimit:{limit.bucket}:{identity}:{window_start}"

    count = _incr_window(key, limit.window_seconds)
    if count is None or count <= limit.max_hits:
        return

    retry_after = max(1, window_start + limit.window_seconds - now)
    raise HTTPException(
        status_code=429,
        detail="Too many requests. Please try again later.",
        headers={"Retry-After": str(retry_after)},
    )
