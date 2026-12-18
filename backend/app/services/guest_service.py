"""Guest demo accounts: creation under a daily cap, per-feature quotas, and cleanup.

A guest gets every feature, but the expensive ones (playlist import, AI summary,
course recommendation, AI quiz) only once each, and a few AI tutor questions. Guests and all their data are deleted
``GUEST_TTL_HOURS`` after creation by the retry-extractions cron.
"""

import uuid
from datetime import datetime, timedelta, timezone

from fastapi import HTTPException
from sqlalchemy import or_, update
from sqlalchemy.orm import Session

from app.config import settings
from app.models.course import Course
from app.models.course_share import CourseShare
from app.models.lesson import Lesson
from app.models.notification import Notification
from app.models.progress import Progress
from app.models.tutor_message import TutorMessage
from app.models.user import User
from app.models.user_stats import UserStats
from app.services import redis_service
from app.services.account_service import create_user_with_stats, random_password_hash
from app.utils.logger import logger

GUEST_EMAIL_DOMAIN = "guest.youto.invalid"
GUEST_NAME = "Guest"
# Uses of each metered feature a guest gets, unless _QUOTA_LIMITS says otherwise.
GUEST_QUOTA_LIMIT = 1
# One tutor answer is too little to try a chat, so guests get a few.
GUEST_TUTOR_QUESTIONS = 3

_QUOTA_COLUMNS = {
    "import": User.guest_imports_used,
    "summary": User.guest_summaries_used,
    "recommendation": User.guest_recommendations_used,
    "quiz": User.guest_quizzes_used,
    "tutor": User.guest_questions_used,
}
_QUOTA_LIMITS = {"tutor": GUEST_TUTOR_QUESTIONS}
_FEATURE_NAMES = {
    "import": "playlist import",
    "summary": "AI summary",
    "recommendation": "course recommendation",
    "quiz": "AI quiz",
    "tutor": "AI tutor questions",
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
    limit = _QUOTA_LIMITS.get(feature, GUEST_QUOTA_LIMIT)
    result = db.execute(
        update(User)
        .where(User.id == user.id, column < limit)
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


def delete_expired_guests(db: Session, older_than_hours: int | None = None) -> int:
    """Delete guests created more than ``older_than_hours`` ago with all their data.

    Rows are deleted children-first so it works with enforced foreign keys. Rows of
    regular users are only touched where they point at a guest's course (their
    progress, notifications, tutor chats and share on it): such a user loses that
    shared course.
    Returns the number of guests deleted.
    """
    hours = settings.GUEST_TTL_HOURS if older_than_hours is None else older_than_hours
    # created_at is a naive UTC timestamp (server-side now() in a UTC session).
    cutoff = datetime.now(timezone.utc).replace(tzinfo=None) - timedelta(hours=hours)
    guest_ids = [
        user_id
        for (user_id,) in db.query(User.id).filter(
            User.is_guest.is_(True), User.created_at < cutoff
        )
    ]
    if not guest_ids:
        db.rollback()
        return 0

    course_ids = [
        course_id for (course_id,) in db.query(Course.id).filter(Course.created_by.in_(guest_ids))
    ]
    lesson_ids = (
        [lesson_id for (lesson_id,) in db.query(Lesson.id).filter(Lesson.course_id.in_(course_ids))]
        if course_ids
        else []
    )

    def delete(model, *conditions) -> None:
        db.query(model).filter(or_(*conditions)).delete(synchronize_session=False)

    notification_filters = [Notification.user_id.in_(guest_ids)]
    share_filters = [CourseShare.owner_id.in_(guest_ids), CourseShare.friend_id.in_(guest_ids)]
    progress_filters = [Progress.user_id.in_(guest_ids)]
    tutor_filters = [TutorMessage.user_id.in_(guest_ids)]
    if course_ids:
        notification_filters.append(Notification.course_id.in_(course_ids))
        share_filters.append(CourseShare.course_id.in_(course_ids))
    if lesson_ids:
        progress_filters.append(Progress.lesson_id.in_(lesson_ids))
        tutor_filters.append(TutorMessage.lesson_id.in_(lesson_ids))

    delete(Notification, *notification_filters)
    delete(CourseShare, *share_filters)
    delete(Progress, *progress_filters)
    delete(TutorMessage, *tutor_filters)
    if course_ids:
        delete(Lesson, Lesson.course_id.in_(course_ids))
        delete(Course, Course.id.in_(course_ids))
    delete(UserStats, UserStats.user_id.in_(guest_ids))
    removed = (
        db.query(User)
        .filter(User.id.in_(guest_ids), User.is_guest.is_(True))
        .delete(synchronize_session=False)
    )
    db.commit()
    logger.info("Deleted %d expired guest accounts", removed)
    return removed
