from typing import List, Optional

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.middleware.auth_middleware import get_current_user
from app.models.lesson import Lesson
from app.models.user import User
from app.schemas.lesson import LessonResponse
from app.schemas.quiz import GenerateQuizRequest, LessonQuizResponse
from app.services import quiz_service, rate_limit, summary_service
from app.services.course_access import get_accessible_course, get_accessible_lesson
from app.services.database import get_db

router = APIRouter()


@router.get("/course/{course_id}", response_model=List[LessonResponse])
def get_course_lessons(
    course_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Return all lessons for a course sorted by order_index."""
    get_accessible_course(db, course_id, current_user)
    return db.query(Lesson).filter(Lesson.course_id == course_id).order_by(Lesson.order_index).all()


@router.get("/{lesson_id}", response_model=LessonResponse)
def get_lesson(
    lesson_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    lesson = get_accessible_lesson(db, lesson_id, current_user)
    return lesson


@router.get("/{lesson_id}/summary")
def get_lesson_summary(
    lesson_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    lesson = get_accessible_lesson(db, lesson_id, current_user)
    return {"summary": lesson.summary or ""}


@router.post("/{lesson_id}/generate-summary")
def generate_lesson_summary(
    lesson_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    On-demand AI summarization of a lesson's transcript.
    Enforces a safe max duration to prevent huge TPM hits on the LLM API.
    """
    lesson = get_accessible_lesson(db, lesson_id, current_user)
    rate_limit.enforce(rate_limit.GENERATE_SUMMARY, str(current_user.id))
    return {"summary": summary_service.generate_summary_for_user(db, lesson, current_user)}


@router.get("/{lesson_id}/quiz", response_model=LessonQuizResponse)
def get_lesson_quiz(
    lesson_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """The lesson's saved quiz (or null) and whether one can be generated."""
    lesson = get_accessible_lesson(db, lesson_id, current_user)
    return {
        "quiz": quiz_service.stored_quiz(lesson),
        "has_transcript": quiz_service.has_usable_transcript(lesson.transcript),
    }


@router.post("/{lesson_id}/quiz", response_model=LessonQuizResponse)
def generate_lesson_quiz(
    lesson_id: int,
    body: Optional[GenerateQuizRequest] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Return the saved quiz, or generate one with Gemini (also when ``regenerate``)."""
    lesson = get_accessible_lesson(db, lesson_id, current_user)
    regenerate = bool(body and body.regenerate)
    if regenerate or quiz_service.stored_quiz(lesson) is None:
        rate_limit.enforce(rate_limit.GENERATE_QUIZ, str(current_user.id))
    quiz = quiz_service.get_or_generate_quiz(db, lesson, current_user, regenerate)
    return {"quiz": quiz, "has_transcript": True}
