from fastapi import BackgroundTasks
from app.services import database
from app.models.lesson import Lesson
from app.services.youtube_service import extract_video_id_from_url
from app.tasks.extract_video import extract_videos_paced
from app.utils.logger import logger


def retry_incomplete_extractions(background_tasks: BackgroundTasks):
    """Find and re-queue any lessons that failed to extract or got stuck processing."""
    db = database.SessionLocal()
    try:
        # Find lessons that are pending_retry, or stuck in processing/pending
        # (Assuming if they are stuck in processing for a while, we should just retry them.
        from datetime import datetime, timedelta, timezone
        from sqlalchemy import or_, and_

        one_hour_ago = datetime.now(timezone.utc) - timedelta(hours=1)

        # Find lessons that are pending, pending_retry, or stuck in processing for > 1 hour
        lessons_to_retry = (
            db.query(Lesson)
            .filter(
                or_(
                    Lesson.extraction_status == "pending",
                    Lesson.extraction_status == "pending_retry",
                    and_(
                        Lesson.extraction_status == "processing",
                        Lesson.processing_started_at < one_hour_ago,
                    ),
                ),
                Lesson.extraction_attempts < 3,
            )
            .all()
        )

        videos = []
        for lesson in lessons_to_retry:
            if lesson.video_url:
                video_id = extract_video_id_from_url(lesson.video_url)
                if video_id:
                    videos.append((video_id, lesson.id))

        # One paced background run (not one task per lesson), so a retry wave doesn't
        # burst YouTube and stops early when the cookies are dead.
        if videos:
            background_tasks.add_task(extract_videos_paced, videos)
        logger.info(f"Queued {len(videos)} lessons for retry extraction.")
        return len(videos)
    finally:
        db.close()


# Alert when at least this many lessons were blocked in the last day and blocked
# outnumbers completed, i.e. YouTube is refusing nearly everything.
BLOCKED_ALERT_MIN = 3


def transcript_health() -> dict:
    """Count transcript attempts of the last 24 hours that were blocked or completed.

    ``cookies_need_replacing`` is true when YouTube blocked most of them, which in
    production means the cookies file has expired. The scheduled job fails on it,
    so GitHub emails the owner.
    """
    from datetime import datetime, timedelta, timezone

    since = datetime.now(timezone.utc) - timedelta(hours=24)
    db = database.SessionLocal()
    try:
        recent = db.query(Lesson).filter(Lesson.processing_started_at >= since)
        blocked = recent.filter(Lesson.extraction_error.like("blocked:%")).count()
        completed = recent.filter(Lesson.extraction_status == "completed").count()
    finally:
        db.close()
    return {
        "blocked_24h": blocked,
        "completed_24h": completed,
        "cookies_need_replacing": blocked >= BLOCKED_ALERT_MIN and blocked > completed,
    }
