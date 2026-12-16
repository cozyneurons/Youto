from datetime import datetime, time, timezone

from sqlalchemy import func
from sqlalchemy.orm import Session, joinedload

from app.models.course import Course
from app.models.lesson import Lesson
from app.models.notification import Notification
from app.models.progress import Progress
from app.services.database import SessionLocal
from app.services.email_service import send_overdue_email


def _is_completed_by_creator(db: Session, course: Course) -> bool:
    """True when the course has lessons and its creator has completed all of them."""
    total = db.query(func.count(Lesson.id)).filter(Lesson.course_id == course.id).scalar() or 0
    if total == 0:
        return False
    done = (
        db.query(func.count(Progress.id))
        .join(Lesson, Lesson.id == Progress.lesson_id)
        .filter(
            Lesson.course_id == course.id,
            Progress.user_id == course.created_by,
            Progress.completed.is_(True),
        )
        .scalar()
        or 0
    )
    return done >= total


def _already_notified(db: Session, course: Course) -> bool:
    """True if an overdue notification (read or not) exists since the current deadline.

    Moving the deadline later re-arms the reminder, because older notifications then
    predate the new deadline.
    """
    since = datetime.combine(course.deadline, time.min)
    return (
        db.query(Notification.id)
        .filter(
            Notification.user_id == course.created_by,
            Notification.course_id == course.id,
            Notification.type == "overdue",
            Notification.created_at >= since,
        )
        .first()
        is not None
    )


def check_overdue_courses_task() -> int:
    """Daily scheduled task: notify each course creator once per missed deadline.

    Returns the number of notifications created.
    """
    db: Session = SessionLocal()
    created = 0
    try:
        today = datetime.now(timezone.utc).date()
        overdue_courses = (
            db.query(Course)
            .options(joinedload(Course.creator))
            .filter(Course.deadline.isnot(None), Course.deadline < today)
            .all()
        )

        for course in overdue_courses:
            if _already_notified(db, course) or _is_completed_by_creator(db, course):
                continue

            # Read what the email needs before commit: afterwards these attributes are
            # expired and reloading them would hold a transaction open during the SMTP send.
            email = course.creator.email if course.creator else None
            title = course.title
            db.add(
                Notification(
                    user_id=course.created_by,
                    course_id=course.id,
                    type="overdue",
                    message=f"Your course '{course.title}' is overdue!",
                )
            )
            db.commit()
            created += 1

            if email:
                send_overdue_email(email, title)
        return created
    finally:
        db.close()
