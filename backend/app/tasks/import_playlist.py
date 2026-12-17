def import_playlist_task(
    course_id: int,
    url: str,
    cache_key: str,
    max_videos: int | None = None,
    guest_user_id: int | None = None,
) -> None:
    """Background task: import a playlist into a pending course, then fetch transcripts.

    On failure the placeholder course is deleted, so it doesn't linger on the
    dashboard; the polling client sees 404 and shows a generic error. The real
    error is only logged. ``max_videos`` caps the playlist (guest imports), and a
    guest's import quota (``guest_user_id``) is refunded when the import fails.
    """
    from app.models.course import Course
    from app.services.database import SessionLocal
    from app.services.guest_service import refund_guest_quota
    from app.services.playlist_import_service import import_playlist_into_course
    from app.services.redis_service import cache_curriculum
    from app.tasks.extract_video import extract_videos_paced
    from app.utils.logger import logger

    db = SessionLocal()
    try:
        course = db.query(Course).filter(Course.id == course_id).first()
        if not course:
            return
        # End the read transaction: yt-dlp and Groq below can take minutes, and the
        # pooled connection must not sit idle in a transaction meanwhile (COR-2).
        db.commit()
        try:
            videos = import_playlist_into_course(db, course, url, max_videos=max_videos)
        except Exception:
            logger.exception("Playlist import failed for course %s", course_id)
            db.rollback()
            course = db.query(Course).filter(Course.id == course_id).first()
            if course:
                db.delete(course)
                db.commit()
            if guest_user_id is not None:
                refund_guest_quota(db, guest_user_id, "import")
            return
    finally:
        db.close()

    cache_curriculum(cache_key, {"course_id": course_id})
    # One video at a time, paced, stopping early if YouTube keeps blocking.
    extract_videos_paced(videos)
