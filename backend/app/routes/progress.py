from datetime import datetime, timezone
from functools import partial

from anyio import from_thread
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.middleware.auth_middleware import get_current_user
from app.models.lesson import Lesson
from app.models.progress import Progress
from app.models.user import User
from app.models.user_stats import UserStats
from app.schemas.progress import CourseProgressResponse, WatchTimeUpdate
from app.models.course_share import CourseShare
from app.services.course_access import get_accessible_course, get_accessible_lesson
from app.services.database import get_db

router = APIRouter()


@router.get("/user/{user_id}/course/{course_id}", response_model=CourseProgressResponse)
def get_course_progress(
    user_id: int,
    course_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Return completion stats for the current user on a course.

    ``user_id`` is kept in the path for client compatibility but must be the
    caller's own id; other users' progress is exposed only via ``/courses/{id}/friends``.
    """
    if user_id != current_user.id:
        raise HTTPException(status_code=404, detail="Course not found")
    get_accessible_course(db, course_id, current_user)
    lesson_ids = [row.id for row in db.query(Lesson.id).filter(Lesson.course_id == course_id).all()]
    total = len(lesson_ids)
    completed_lesson_ids: list[int] = []
    if lesson_ids:
        completed_lesson_ids = sorted(
            row.lesson_id
            for row in db.query(Progress.lesson_id).filter(
                Progress.user_id == current_user.id,
                Progress.lesson_id.in_(lesson_ids),
                Progress.completed == True,  # noqa: E712
            )
        )
    completed = len(completed_lesson_ids)
    percentage = round(completed / total * 100, 1) if total > 0 else 0.0
    return CourseProgressResponse(
        completed=completed,
        total=total,
        percentage=percentage,
        completed_lesson_ids=completed_lesson_ids,
    )


from app.routes.ws import manager


@router.post("/lesson/{lesson_id}/complete")
def mark_complete(
    lesson_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Mark a lesson as completed for the current user.

    A sync route (FastAPI runs it in a worker thread) so the DB calls never block
    the event loop; the WebSocket broadcast is handed back to the loop via anyio.
    """
    lesson = get_accessible_lesson(db, lesson_id, current_user)

    prog = (
        db.query(Progress)
        .filter(Progress.user_id == current_user.id, Progress.lesson_id == lesson_id)
        .first()
    )
    if not prog:
        prog = Progress(user_id=current_user.id, lesson_id=lesson_id)
        db.add(prog)

    prog.completed = True
    prog.completion_date = datetime.now(timezone.utc)
    db.commit()

    # Only the user, the course owner and friends sharing the course hear about it.
    allowed_recipients = {current_user.id}
    shares = (
        db.query(CourseShare)
        .filter(
            CourseShare.course_id == lesson.course_id,
            CourseShare.friend_id.isnot(None),
            or_(
                CourseShare.owner_id == current_user.id,
                CourseShare.friend_id == current_user.id,
            ),
        )
        .all()
    )
    for s in shares:
        allowed_recipients.add(s.friend_id if s.owner_id == current_user.id else s.owner_id)

    from_thread.run(
        partial(
            manager.broadcast_course_update,
            course_id=lesson.course_id,
            message={
                "type": "PROGRESS_UPDATE",
                "user_id": current_user.id,
                "lesson_id": lesson_id,
                "completed": True,
            },
            allowed_recipients=allowed_recipients,
        )
    )

    return {"completed": True}


@router.post("/watch-time")
def update_watch_time(
    payload: WatchTimeUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Update watch-time / percentage for a lesson."""
    get_accessible_lesson(db, payload.lesson_id, current_user)
    prog = (
        db.query(Progress)
        .filter(Progress.user_id == current_user.id, Progress.lesson_id == payload.lesson_id)
        .first()
    )
    if not prog:
        prog = Progress(user_id=current_user.id, lesson_id=payload.lesson_id)
        db.add(prog)

    prog.time_spent = payload.time_spent
    prog.watched_percentage = payload.watched_percentage
    db.commit()
    return {"updated": True}


@router.get("/user/stats")
def get_user_stats(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    stats = db.query(UserStats).filter(UserStats.user_id == current_user.id).first()
    if not stats:
        return {"total_courses_completed": 0, "achievements": []}
    return {
        "total_courses_completed": stats.total_courses_completed,
        "achievements": stats.achievements or [],
    }
