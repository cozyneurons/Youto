from datetime import datetime, timedelta, timezone

from app.models.course import Course
from app.models.notification import Notification
from app.utils.logger import logger

# Real imports finish in minutes; the client stops polling after 10.
STUCK_IMPORT_AGE = timedelta(minutes=30)


def cleanup_stuck_imports(older_than: timedelta = STUCK_IMPORT_AGE) -> int:
    """Delete placeholder courses whose background import died (restart, deploy, OOM).

    BackgroundTasks die with the process, so a course can stay ``processing`` forever.
    Such placeholders never have lessons: lessons are committed in the same
    transaction that flips the status to ``ready``. The status is re-checked in the
    DELETE so an import that finishes in between survives. Returns how many were deleted.
    """
    from app.services import database

    db = database.SessionLocal()
    try:
        # created_at is a naive UTC timestamp (server-side now() in a UTC session).
        cutoff = datetime.now(timezone.utc).replace(tzinfo=None) - older_than
        ids = [
            course_id
            for (course_id,) in db.query(Course.id).filter(
                Course.import_status == "processing", Course.created_at < cutoff
            )
        ]
        if not ids:
            return 0
        deleted = _delete_if_still_processing(db, ids)
        db.commit()
        logger.info("Deleted %d stuck playlist imports", deleted)
        return deleted
    finally:
        db.close()


def _delete_if_still_processing(db, ids: list[int]) -> int:
    still_processing = db.query(Course.id).filter(
        Course.id.in_(ids), Course.import_status == "processing"
    )
    db.query(Notification).filter(Notification.course_id.in_(still_processing)).delete(
        synchronize_session=False
    )
    return (
        db.query(Course)
        .filter(Course.id.in_(ids), Course.import_status == "processing")
        .delete(synchronize_session=False)
    )
