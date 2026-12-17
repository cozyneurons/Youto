def extract_video_task(video_id: str, lesson_id: int):
    """
    Background task: fill in a lesson's description from the video's metadata.

    Transcripts are not fetched here: they come from transcript APIs with a small free
    quota, so they are fetched on demand when a feature needs one
    (``transcript_service.ensure_transcript``).

    Status afterwards: ``completed``, or ``pending_retry`` / ``failed`` after 3 attempts
    when something broke. The retry-extractions cron re-queues ``pending_retry``.
    """
    from datetime import datetime, timezone

    from app.models.lesson import Lesson
    from app.services.database import SessionLocal
    from app.services.youtube_service import extract_video_metadata
    from app.utils.logger import logger

    db = SessionLocal()
    lesson = None
    try:
        lesson = db.query(Lesson).filter(Lesson.id == lesson_id).first()
        if not lesson:
            return

        lesson.extraction_status = "processing"
        lesson.extraction_attempts = (lesson.extraction_attempts or 0) + 1
        lesson.processing_started_at = datetime.now(timezone.utc)
        # Snapshot before the commit: touching the lesson afterwards would start a new
        # transaction and hold a pooled connection through yt-dlp (COR-2).
        needs_description = not lesson.description
        db.commit()

        description = None
        if needs_description:
            try:
                metadata = extract_video_metadata(f"https://www.youtube.com/watch?v={video_id}")
                description = (metadata or {}).get("description") or None
            except Exception as meta_exc:
                logger.warning(f"Failed to fetch metadata for {video_id}: {meta_exc}")

        lesson = db.get(Lesson, lesson_id)
        if lesson is None:
            return
        # Re-checked on the fresh row so a description written meanwhile is kept.
        if description and not lesson.description:
            lesson.description = description
        # Don't overwrite a transcript verdict recorded meanwhile.
        if lesson.extraction_status == "processing":
            lesson.extraction_status = "completed"
            lesson.extraction_error = None
        db.commit()
    except Exception as exc:
        logger.error(f"Failed to extract video {video_id}: {exc}")
        db.rollback()
        lesson = db.get(Lesson, lesson_id) if lesson is not None else None
        if lesson:
            lesson.extraction_error = str(exc)[:300]
            if (lesson.extraction_attempts or 0) >= 3:
                lesson.extraction_status = "failed"
            else:
                lesson.extraction_status = "pending_retry"
            db.commit()
    finally:
        db.close()


def extract_videos_paced(videos, delay_seconds: float | None = None, sleep=None) -> int:
    """Run ``extract_video_task`` for each ``(video_id, lesson_id)``, one at a time.

    Waits ``delay_seconds`` (default ``VIDEO_METADATA_DELAY_SECONDS``) between videos so
    YouTube sees a trickle rather than a burst from the server. Returns the count run.
    """
    import time

    from app.config import settings

    delay = settings.VIDEO_METADATA_DELAY_SECONDS if delay_seconds is None else delay_seconds
    sleep = sleep or time.sleep
    count = 0
    for n, (video_id, lesson_id) in enumerate(videos):
        if n and delay > 0:
            sleep(delay)
        extract_video_task(video_id, lesson_id)
        count += 1
    return count
