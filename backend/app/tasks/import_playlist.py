def import_playlist_task(course_id: int, url: str, cache_key: str) -> None:
    """Background task: import a playlist into a pending course, then fetch transcripts.

    On failure the placeholder course is deleted, so it doesn't linger on the
    dashboard; the polling client sees 404 and shows a generic error. The real
    error is only logged.
    """
    from app.models.course import Course
    from app.services.database import SessionLocal
    from app.services.playlist_import_service import import_playlist_into_course
    from app.services.redis_service import cache_curriculum
    from app.tasks.extract_video import extract_video_task
    from app.utils.logger import logger

    db = SessionLocal()
    try:
        course = db.query(Course).filter(Course.id == course_id).first()
        if not course:
            return
        try:
            videos = import_playlist_into_course(db, course, url)
        except Exception:
            logger.exception("Playlist import failed for course %s", course_id)
            db.rollback()
            course = db.query(Course).filter(Course.id == course_id).first()
            if course:
                db.delete(course)
                db.commit()
            return
    finally:
        db.close()

    cache_curriculum(cache_key, {"course_id": course_id})
    for video_id, lesson_id in videos:
        extract_video_task(video_id, lesson_id)
