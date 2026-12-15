def extract_video_task(video_id: str, lesson_id: int):
    """
    Async task: fetch captions and full metadata (like description) for a video
    and update the Lesson record.
    Retries up to 3 times on failure with exponential back-off.
    """
    from app.services.database import SessionLocal
    from app.services.youtube_service import get_captions, extract_video_metadata
    from app.models.lesson import Lesson
    from app.utils.logger import logger

    db = SessionLocal()
    lesson = None
    try:
        lesson = db.query(Lesson).filter(Lesson.id == lesson_id).first()
        if not lesson:
            return

        # Mark as processing
        from datetime import datetime, timezone

        lesson.extraction_status = "processing"
        lesson.extraction_attempts = (lesson.extraction_attempts or 0) + 1
        lesson.processing_started_at = datetime.now(timezone.utc)
        # Snapshot what the slow calls below need: after the commit, touching the lesson
        # would start a new transaction and hold a pooled connection through yt-dlp and
        # Gemini (COR-2). Network work uses locals; the row is reloaded to write.
        needs_description = not lesson.description
        existing_transcript = lesson.transcript
        db.commit()

        # Fetch transcript
        transcript_text = get_captions(video_id)

        # Fetch individual video metadata for description if it's empty
        description = None
        if needs_description:
            try:
                metadata = extract_video_metadata(f"https://www.youtube.com/watch?v={video_id}")
                if metadata and metadata.get("description"):
                    description = metadata["description"]
            except Exception as meta_exc:
                logger.warning(f"Failed to fetch metadata for {video_id}: {meta_exc}")

        # Fallback: if we STILL have no description, but we have a transcript, generate one using Gemini
        transcript_for_ai = transcript_text or existing_transcript
        if needs_description and not description and transcript_for_ai:
            try:
                from app.services.llm_service import generate_summary

                ai_desc = generate_summary(transcript_for_ai)
                if ai_desc:
                    description = f"**AI Generated Description:**\n\n{ai_desc}"
            except Exception as ai_exc:
                logger.warning(
                    f"Failed to generate AI fallback description for {video_id}: {ai_exc}"
                )

        lesson = db.get(Lesson, lesson_id)
        if lesson is None:
            return
        if transcript_text:
            lesson.transcript = transcript_text
        # Re-checked on the fresh row so a description written meanwhile is kept.
        if description and not lesson.description:
            lesson.description = description

        # Mark as completed
        lesson.extraction_status = "completed"
        lesson.extraction_error = None
        db.commit()
    except Exception as exc:
        logger.error(f"Failed to extract video {video_id}: {exc}")
        db.rollback()
        lesson = db.get(Lesson, lesson_id) if lesson is not None else None
        if lesson:
            lesson.extraction_error = str(exc)
            if (lesson.extraction_attempts or 0) >= 3:
                lesson.extraction_status = "failed"
            else:
                lesson.extraction_status = "pending_retry"
            db.commit()
    finally:
        db.close()
