from app.services.llm_service import MIN_DESCRIPTION_LEN, MIN_TITLE_LEN, MIN_TRANSCRIPT_LEN


def generate_summary_task(lesson_id: int) -> None:
    """
    Background task: generate a Gemini summary for a lesson's transcript,
    description, or title and store it back on the Lesson row.
    """
    from app.models.lesson import Lesson
    from app.services.database import SessionLocal
    from app.services.llm_service import generate_summary
    from app.utils.logger import logger

    db = SessionLocal()
    try:
        lesson = db.query(Lesson).filter(Lesson.id == lesson_id).first()
        # Content must meet generate_summary's shared minimum thresholds
        has_content = (
            lesson
            and not lesson.summary
            and (
                (lesson.transcript and len(lesson.transcript.strip()) >= MIN_TRANSCRIPT_LEN)
                or (lesson.description and len(lesson.description.strip()) >= MIN_DESCRIPTION_LEN)
                or (lesson.title and len(lesson.title.strip()) >= MIN_TITLE_LEN)
            )
        )
        if has_content:
            result = generate_summary(
                lesson.transcript,
                title=lesson.title,
                description=lesson.description,
            )
            if not result:
                raise ValueError(f"generate_summary returned empty for lesson {lesson_id}")
            lesson.summary = result
            db.commit()
    except Exception as exc:
        db.rollback()
        logger.error("Failed to generate summary for lesson %s: %s", lesson_id, exc)
        raise
    finally:
        db.close()
