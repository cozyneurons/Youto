"""
Recommendation API routes.
GET /api/recommendations?topic=X&level=Y
Results are cached in Redis by topic+level to avoid redundant API calls.
"""

from __future__ import annotations

import hashlib

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.middleware.auth_middleware import get_current_user
from app.models.user import User
from app.schemas.recommendation import RecommendationLevel
from app.services import guest_service, rate_limit
from app.services.database import get_db
from app.services.recommendation_service import get_recommendation
from app.services.redis_service import cache_curriculum, get_cached_curriculum
from app.utils.logger import logger

router = APIRouter()

CACHE_TTL_RECOMMENDATIONS = 60 * 60 * 6  # 6 hours


@router.get("/")
def recommend(
    topic: str = Query(
        ..., min_length=1, max_length=100, description="Learning topic, e.g. 'Python'"
    ),
    level: RecommendationLevel = Query(
        RecommendationLevel.BEGINNER,
        description="Skill level: Beginner | Intermediate | Advanced (case-insensitive)",
    ),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Return an AI-powered playlist recommendation based on Reddit sentiment + YouTube metadata.
    Responses are cached in Redis for 6 hours per topic+level combination.
    """
    level = level.value
    # Strip line breaks so a crafted topic can't forge log lines (CodeQL log injection).
    topic = topic.replace("\r", " ").replace("\n", " ").strip()
    if not topic:
        raise HTTPException(status_code=422, detail="Topic must not be empty.")
    cache_key = f"recs:{hashlib.md5(f'{topic.lower()}:{level.lower()}'.encode()).hexdigest()}"

    # Check cache first
    cached = get_cached_curriculum(cache_key)
    if cached:
        logger.info("Serving recommendation from cache for topic='%s'", topic)
        return {**cached, "_cached": True}

    # Only cache misses reach the LLM, so only they count against the quota.
    rate_limit.enforce(rate_limit.RECOMMENDATIONS, str(current_user.id))
    user_id, is_guest = current_user.id, current_user.is_guest
    # Commits, so a guest's quota is spent before the slow calls below.
    guest_service.consume_guest_quota(db, current_user, "recommendation")

    # get_current_user's query left a transaction open on this shared session; end it
    # so the pooled connection isn't held during Reddit/YouTube/Gemini calls (COR-2).
    db.rollback()

    # Generate fresh recommendation
    try:
        result = get_recommendation(topic, level)
    except Exception:
        if is_guest:
            guest_service.refund_guest_quota(db, user_id, "recommendation")
        raise

    if "error" in result:
        if is_guest:
            guest_service.refund_guest_quota(db, user_id, "recommendation")
        # Never cache errors, and never send upstream error text to the client.
        if result.get("code") == "not_configured":
            raise HTTPException(status_code=424, detail="Recommendations are not configured.")
        raise HTTPException(
            status_code=503, detail="Recommendation service is temporarily unavailable."
        )

    # Cache the result
    cache_curriculum(cache_key, result, ttl=CACHE_TTL_RECOMMENDATIONS)

    return {**result, "_cached": False}
