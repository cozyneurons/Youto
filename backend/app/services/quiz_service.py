"""AI multiple-choice quizzes for a single lesson, generated from its transcript.

Gemini writes 10 questions once per lesson; the quiz is stored on the lesson so
every later visit (by the owner or anyone the course is shared with) is free.
Only a "new quiz" request calls Gemini again.
"""

import json
from datetime import datetime, timezone
from typing import Optional

from fastapi import HTTPException
from pydantic import BaseModel, ValidationError, field_validator
from sqlalchemy.orm import Session

from app.models.lesson import Lesson
from app.models.user import User
from app.services import guest_service, llm_service, transcript_service
from app.services.youtube_service import TranscriptUnavailable
from app.utils.logger import logger

QUESTION_COUNT = 10
OPTION_COUNT = 4
# Keeps the prompt well inside the free tier's tokens-per-minute budget.
MAX_TRANSCRIPT_CHARS = 60_000
# A malformed answer is retried once, so a quiz costs at most this many calls.
MAX_ATTEMPTS = 2

NO_TRANSCRIPT_DETAIL = "This video has no captions, so a quiz can't be made from it."
TRANSCRIPT_QUOTA_DETAIL = (
    "The free transcript quota is used up for now. Please try again later "
    "(it resets each month, and hourly for bursts)."
)
TRANSCRIPT_FAILED_DETAIL = "Couldn't get this video's transcript right now. Please try again."
BUSY_DETAIL = "The AI quiz service is busy right now. Please try again in a minute."
FAILED_DETAIL = "Couldn't generate a quiz right now. Please try again."

QUIZ_PROMPT = (
    "You are an expert teacher writing a multiple-choice quiz about a YouTube lesson.\n"
    f"Write exactly {QUESTION_COUNT} questions that test understanding of the key ideas in "
    "the transcript below, not trivia about the speaker or the video itself.\n"
    "Rules:\n"
    f"- Each question has exactly {OPTION_COUNT} answer options, and exactly one is correct.\n"
    "- Wrong options must be plausible. Do not use 'All of the above' or 'None of the above'.\n"
    "- Vary which position holds the correct answer.\n"
    "- answer_index is the 0-based index of the correct option.\n"
    "- explanation is one short sentence saying why the correct answer is right.\n"
    "- Write everything (questions, options, explanations) in English, even when the "
    "transcript is in another language: translate the ideas, don't copy non-English text.\n"
    "Return only JSON in this shape:\n"
    '{{"questions": [{{"question": "...", "options": ["...", "...", "...", "..."], '
    '"answer_index": 0, "explanation": "..."}}]}}\n\n'
    "Lesson title: {title}\n\nTranscript:\n{transcript}"
)

# Gemini's structured output: the model must answer with JSON of this shape.
_RESPONSE_SCHEMA = {
    "type": "OBJECT",
    "properties": {
        "questions": {
            "type": "ARRAY",
            "items": {
                "type": "OBJECT",
                "properties": {
                    "question": {"type": "STRING"},
                    "options": {"type": "ARRAY", "items": {"type": "STRING"}},
                    "answer_index": {"type": "INTEGER"},
                    "explanation": {"type": "STRING"},
                },
                "required": ["question", "options", "answer_index", "explanation"],
            },
        }
    },
    "required": ["questions"],
}
_GENERATION_CONFIG = {
    "response_mime_type": "application/json",
    "response_schema": _RESPONSE_SCHEMA,
    "temperature": 0.4,
}


class QuizQuestion(BaseModel):
    question: str
    options: list[str]
    answer_index: int
    explanation: str = ""

    @field_validator("question")
    @classmethod
    def _question_not_blank(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("blank question")
        return value

    @field_validator("options")
    @classmethod
    def _four_distinct_options(cls, value: list[str]) -> list[str]:
        value = [option.strip() for option in value]
        if len(value) != OPTION_COUNT or not all(value):
            raise ValueError(f"need {OPTION_COUNT} non-blank options")
        if len({option.lower() for option in value}) != OPTION_COUNT:
            raise ValueError("options must be distinct")
        return value

    @field_validator("answer_index")
    @classmethod
    def _answer_in_range(cls, value: int) -> int:
        if not 0 <= value < OPTION_COUNT:
            raise ValueError("answer_index out of range")
        return value


class Quiz(BaseModel):
    questions: list[QuizQuestion]

    @field_validator("questions")
    @classmethod
    def _exact_count(cls, value: list[QuizQuestion]) -> list[QuizQuestion]:
        if len(value) != QUESTION_COUNT:
            raise ValueError(f"need exactly {QUESTION_COUNT} questions")
        return value


def parse_quiz(raw: str) -> Quiz:
    """Parse and validate Gemini's answer. Raises ValueError when it isn't a valid quiz."""
    text = raw.strip()
    # Tolerate a Markdown code fence, in case a model ignores the JSON mime type.
    if text.startswith("```"):
        text = text.strip("`").removeprefix("json").strip()
    try:
        return Quiz.model_validate(json.loads(text))
    except (json.JSONDecodeError, ValidationError) as exc:
        raise ValueError(f"invalid quiz: {exc}") from exc


def stored_quiz(lesson: Lesson) -> Optional[dict]:
    """The lesson's saved quiz as a dict, or None (also for a corrupt stored value)."""
    if not lesson.quiz:
        return None
    try:
        return Quiz.model_validate_json(lesson.quiz).model_dump()
    except ValidationError:
        logger.warning("Stored quiz for lesson %s is invalid; ignoring it", lesson.id)
        return None


def _generate(title: str, transcript: str) -> Quiz:
    prompt = QUIZ_PROMPT.format(
        title=(title or "Lesson").strip()[:200],
        transcript=transcript[:MAX_TRANSCRIPT_CHARS],
    )
    for attempt in range(1, MAX_ATTEMPTS + 1):
        try:
            raw = llm_service.call_llm("quiz", prompt, generation_config=_GENERATION_CONFIG)
        except llm_service.GeminiQuotaError:
            logger.warning("Gemini quota exhausted while generating a quiz")
            raise HTTPException(status_code=503, detail=BUSY_DETAIL, headers={"Retry-After": "60"})
        except Exception as exc:
            logger.error("Gemini quiz generation failed: %s", exc)
            raise HTTPException(status_code=503, detail=FAILED_DETAIL)
        try:
            return parse_quiz(raw)
        except ValueError as exc:
            logger.warning("Gemini returned an unusable quiz (attempt %d): %s", attempt, exc)
    raise HTTPException(status_code=503, detail=FAILED_DETAIL)


def quiz_possible(lesson: Lesson) -> bool:
    """Whether a quiz can be generated: the lesson has a transcript or one may be fetched."""
    return transcript_service.transcript_obtainable(lesson)


def _transcript_error(exc: TranscriptUnavailable) -> HTTPException:
    if exc.permanent:
        return HTTPException(status_code=400, detail=NO_TRANSCRIPT_DETAIL)
    if exc.reason == "quota":
        return HTTPException(
            status_code=503, detail=TRANSCRIPT_QUOTA_DETAIL, headers={"Retry-After": "3600"}
        )
    return HTTPException(status_code=503, detail=TRANSCRIPT_FAILED_DETAIL)


def get_or_generate_quiz(db: Session, lesson: Lesson, user: User, regenerate: bool) -> dict:
    """Return the lesson's quiz, generating (and saving) it when missing or asked to.

    A saved quiz is returned without touching Gemini or the guest quota. Otherwise the
    transcript is fetched first if the lesson has none (spending transcript-API quota),
    and one guest quiz is consumed (refunded if anything fails). Raises 400 when the
    video has no captions and 503 when a transcript API or Gemini is unavailable or out
    of quota.
    """
    if not regenerate:
        existing = stored_quiz(lesson)
        if existing is not None:
            return existing
    if not llm_service.is_ready("quiz"):
        raise HTTPException(status_code=503, detail="AI quizzes are not configured.")
    if not quiz_possible(lesson):
        raise HTTPException(status_code=400, detail=NO_TRANSCRIPT_DETAIL)

    lesson_id, title = lesson.id, lesson.title
    user_id, is_guest = user.id, user.is_guest
    # Commits, which also ends the read transaction.
    guest_service.consume_guest_quota(db, user, "quiz")
    try:
        try:
            transcript = transcript_service.ensure_transcript(db, lesson_id)
        except TranscriptUnavailable as exc:
            raise _transcript_error(exc) from exc
        if not transcript_service.has_usable_text(transcript):
            raise HTTPException(status_code=400, detail=NO_TRANSCRIPT_DETAIL)
        # Don't hold the pooled connection open during the slow Gemini call (COR-2).
        db.rollback()
        quiz = _generate(title, transcript)
        row = db.get(Lesson, lesson_id)
        if row is None:
            raise HTTPException(status_code=404, detail="Lesson not found")
        row.quiz = quiz.model_dump_json()
        row.quiz_generated_at = datetime.now(timezone.utc).replace(tzinfo=None)
        db.commit()
    except Exception:
        db.rollback()
        if is_guest:
            guest_service.refund_guest_quota(db, user_id, "quiz")
        raise
    return quiz.model_dump()
