"""Course and lesson authorization helpers.

A user may read a course (and its lessons) when they created it or joined it
through a share link. Anything else is reported as 404 so that course and
lesson ids can't be probed for existence.
"""

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.models.course import Course
from app.models.course_share import CourseShare
from app.models.lesson import Lesson
from app.models.user import User


def user_can_access_course(db: Session, course: Course, user: User) -> bool:
    """Return True when ``user`` owns ``course`` or has joined it via a share link."""
    if course.created_by == user.id:
        return True
    joined = (
        db.query(CourseShare.id)
        .filter(CourseShare.course_id == course.id, CourseShare.friend_id == user.id)
        .first()
    )
    return joined is not None


def get_accessible_course(db: Session, course_id: int, user: User) -> Course:
    """Load a course the user may read, or raise 404."""
    course = db.query(Course).filter(Course.id == course_id).first()
    if not course or not user_can_access_course(db, course, user):
        raise HTTPException(status_code=404, detail="Course not found")
    return course


def get_accessible_lesson(db: Session, lesson_id: int, user: User) -> Lesson:
    """Load a lesson whose course the user may read, or raise 404."""
    lesson = db.query(Lesson).filter(Lesson.id == lesson_id).first()
    if not lesson or not lesson.course or not user_can_access_course(db, lesson.course, user):
        raise HTTPException(status_code=404, detail="Lesson not found")
    return lesson
