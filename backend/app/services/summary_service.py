"""On-demand AI summaries for a single lesson."""

from typing import Optional

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.models.lesson import Lesson
from app.models.user import User
from app.services import guest_service, llm_service, transcript_service, youtube_service
from app.services.youtube_service import TranscriptUnavailable
from app.utils.logger import logger

# Minimum content thresholds, shared with generate_summary() in llm_service.py
_MIN_TRANSCRIPT_LEN = llm_service.MIN_TRANSCRIPT_LEN
_MIN_DESCRIPTION_LEN = llm_service.MIN_DESCRIPTION_LEN
_MIN_TITLE_LEN = llm_service.MIN_TITLE_LEN

# Longer videos are refused to keep LLM token use bounded.
MAX_SUMMARY_DURATION_SECONDS = 2 * 60 * 60


def _content_error(
    transcript: Optional[str],
    description: Optional[str],
    title: Optional[str],
    duration: Optional[int],
) -> Optional[str]:
    has_content = bool(
        (transcript and len(transcript.strip()) >= _MIN_TRANSCRIPT_LEN)
        or (description and len(description.strip()) >= _MIN_DESCRIPTION_LEN)
        or (title and len(title.strip()) >= _MIN_TITLE_LEN)
    )
    if not has_content:
        return "No transcript or video information available to summarize."
    if duration and duration > MAX_SUMMARY_DURATION_SECONDS:
        return "Video is too long to generate a summary safely (limit is 2 hours)."
    return None


def generate_lesson_summary(db: Session, lesson: Lesson) -> str:
    """Summarize ``lesson`` with the LLM, fetching its transcript/description if missing.

    Captions, yt-dlp and Gemini can take a minute, so the request's pooled DB
    connection is released before them and the results are written in one short
    transaction afterwards. Raises HTTPException 400 (no usable content or too long)
    or 503 (the LLM produced nothing).
    """
    lesson_id = lesson.id
    title, duration, video_url = lesson.title, lesson.duration, lesson.video_url
    transcript, description = lesson.transcript, lesson.description

    too_long = bool(duration and duration > MAX_SUMMARY_DURATION_SECONDS)
    if not transcript and video_url and not too_long:
        # Fetched on demand from the transcript APIs and saved with its timestamps; on
        # any failure (no captions, quota used up) the summary uses the description.
        try:
            transcript = transcript_service.ensure_transcript(db, lesson_id)
        except TranscriptUnavailable as exc:
            logger.info("No transcript for lesson %s (%s); summarising metadata", lesson_id, exc)
            transcript = None
    # End the read transaction (opened by auth and the access check on this shared
    # session) so the connection goes back to the pool during the slow calls (COR-2).
    db.rollback()

    fetched_description: Optional[str] = None
    if not transcript and not description and video_url:
        try:
            metadata = youtube_service.extract_video_metadata(video_url)
            fetched_description = (metadata or {}).get("description") or None
            description = fetched_description or description
        except Exception as meta_exc:
            logger.warning("Could not fetch video metadata for lesson %s: %s", lesson_id, meta_exc)

    error = _content_error(transcript, description, title, duration)
    summary: Optional[str] = None
    if error is None:
        summary = llm_service.generate_summary(
            transcript=transcript, title=title, description=description
        )

    # Keep fetched data even when summarising fails, as before.
    if fetched_description or summary:
        try:
            row = db.get(Lesson, lesson_id)
            if row is not None:
                if fetched_description and not row.description:
                    row.description = fetched_description
                if summary:
                    row.summary = summary
                db.commit()
        except Exception:
            db.rollback()
            if summary:
                raise
            logger.warning("Failed to persist fetched content for lesson %s", lesson_id)

    if error:
        raise HTTPException(status_code=400, detail=error)
    if not summary:
        raise HTTPException(
            status_code=503, detail="AI generation failed or is currently unavailable."
        )
    return summary


def generate_summary_for_user(db: Session, lesson: Lesson, user: User) -> str:
    """``generate_lesson_summary`` metered by the guest quota (refunded if it fails)."""
    user_id, is_guest = user.id, user.is_guest
    guest_service.consume_guest_quota(db, user, "summary")
    try:
        return generate_lesson_summary(db, lesson)
    except Exception:
        if is_guest:
            guest_service.refund_guest_quota(db, user_id, "summary")
        raise
