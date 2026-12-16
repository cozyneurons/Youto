"""Guest demo accounts: creation under a daily cap, per-feature quotas, and cleanup.

A guest gets every feature, but the expensive ones (playlist import, AI summary,
course recommendation) only once each. Guests and all their data are deleted
``GUEST_TTL_HOURS`` after creation by the retry-extractions cron.
"""

import uuid
from datetime import datetime, timezone

from fastapi import HTTPException
from sqlalchemy import update
from sqlalchemy.orm import Session

from app.config import settings
from app.models.user import User
from app.services import redis_service
from app.services.account_service import create_user_with_stats, random_password_hash
from app.utils.logger import logger

GUEST_EMAIL_DOMAIN = "guest.youto.invalid"
GUEST_NAME = "Guest"
# Uses of each metered feature a guest gets.
GUEST_QUOTA_LIMIT = 1

_QUOTA_COLUMNS = {
    "import": User.guest_imports_used,
    "summary": User.guest_summaries_used,
    "recommendation": User.guest_recommendations_used,
}
_FEATURE_NAMES = {
    "import": "playlist import",
    "summary": "AI summary",
    "recommendation": "course recommendation",
}

GUEST_CAP_DETAIL = {
    "code": "guest_cap",
    "message": "The demo is busy today. Please sign up instead — it's free.",
}
GUEST_UNAVAILABLE_DETAIL = {
    "code": "guest_unavailable",
    "message": "The demo is unavailable right now. Please sign up instead — it's free.",
}
# Kept past the end of the UTC day it counts, so clock skew can't reset it early.
_DAILY_COUNTER_TTL_SECONDS = 2 * 24 * 60 * 60


def _reserve_daily_slot() -> None:
    """Count one guest against today's global cap; 429 when full, 503 without Redis."""
    day = datetime.now(timezone.utc).strftime("%Y%m%d")
    try:
        count = redis_service.incr_with_ttl(f"guests:created:{day}", _DAILY_COUNTER_TTL_SECONDS)
    except redis_service.RedisUnavailableError:
        # Without a counter there is no cap on LLM spend: fail closed.
        raise HTTPException(status_code=503, detail=GUEST_UNAVAILABLE_DETAIL)
    if count > settings.GUEST_DAILY_CAP:
        raise HTTPException(status_code=429, detail=GUEST_CAP_DETAIL)


def create_guest(db: Session) -> User:
    """Create a fresh guest account (no usable password, unroutable email)."""
    _reserve_daily_slot()
    user = User(
        email=f"guest-{uuid.uuid4().hex}@{GUEST_EMAIL_DOMAIN}",
        name=GUEST_NAME,
        password_hash=random_password_hash(),
        email_verified=False,
        is_guest=True,
    )
    return create_user_with_stats(db, user)


def _limit_detail(feature: str) -> dict:
    return {
        "code": "guest_limit",
        "feature": feature,
        "message": (
            f"You've used your free demo {_FEATURE_NAMES[feature]}. "
            "Sign up for full access — it's free."
        ),
    }


def consume_guest_quota(db: Session, user: User, feature: str) -> None:
    """Use one of a guest's ``feature`` quota, or raise 403 guest_limit. No-op for others.

    The conditional UPDATE is atomic, so concurrent requests can't both pass. It is
    committed at once so no transaction stays open across the slow call that follows.
    """
    column = _QUOTA_COLUMNS[feature]
    if not user.is_guest:
        return
    result = db.execute(
        update(User)
        .where(User.id == user.id, column < GUEST_QUOTA_LIMIT)
        .values({column: column + 1})
        .execution_options(synchronize_session=False)
    )
    db.commit()
    if result.rowcount == 0:
        raise HTTPException(status_code=403, detail=_limit_detail(feature))


def refund_guest_quota(db: Session, user_id: int, feature: str) -> None:
    """Give back one use of ``feature`` after the work failed (never below 0)."""
    column = _QUOTA_COLUMNS[feature]
    try:
        db.execute(
            update(User)
            .where(User.id == user_id, User.is_guest.is_(True), column > 0)
            .values({column: column - 1})
            .execution_options(synchronize_session=False)
        )
        db.commit()
    except Exception:
        db.rollback()
        logger.exception("Could not refund guest %s quota for user %s", feature, user_id)
