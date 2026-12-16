def extract_video_task(video_id: str, lesson_id: int):
    """
    Background task: fetch the timestamped transcript and full metadata (like the
    description) for a video and update the Lesson record.

    Status afterwards: ``completed`` (transcript saved), ``no_transcript`` (the video
    has no captions or is unavailable; not retried), or ``pending_retry`` / ``failed``
    after 3 attempts (YouTube blocked the request or something broke). The
    retry-extractions cron re-queues ``pending_retry``. ``extraction_error`` starts
    with the reason, e.g. ``blocked: ...``.
    """
    from app.services.database import SessionLocal
    from app.services.transcript_service import save_transcript
    from app.services.youtube_service import (
        TranscriptUnavailable,
        extract_video_metadata,
        get_transcript,
    )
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

        transcript = None
        failure = None
        try:
            transcript = get_transcript(video_id)
        except TranscriptUnavailable as exc:
            failure = exc
        transcript_text = transcript.text if transcript else None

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
        if transcript:
            save_transcript(db, lesson, transcript)
        # Re-checked on the fresh row so a description written meanwhile is kept.
        if description and not lesson.description:
            lesson.description = description

        if failure is None:
            lesson.extraction_status = "completed"
            lesson.extraction_error = None
        elif failure.permanent:
            lesson.extraction_status = "no_transcript"
            lesson.extraction_error = f"{failure.reason}: {failure}"
        else:
            lesson.extraction_error = f"{failure.reason}: {failure}"
            lesson.extraction_status = (
                "failed" if (lesson.extraction_attempts or 0) >= 3 else "pending_retry"
            )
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
