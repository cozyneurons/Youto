"""Store transcripts on lessons, and fetch one on demand when a feature needs it."""

from __future__ import annotations

from sqlalchemy.orm import Session

from app.models.lesson import Lesson
from app.models.transcript_segment import TranscriptSegment
from app.services import youtube_service
from app.services.youtube_service import Transcript, TranscriptUnavailable

# extraction_error prefixes written when a transcript API (not YouTube directly, which
# blocks servers) said the video has no captions: such a verdict is final.
_API_VERDICT_MARKERS = ("SerpApi:", "Supadata:")


def save_transcript(db: Session, lesson: Lesson, transcript: Transcript) -> None:
    """Replace ``lesson``'s transcript text and timestamped segments. The caller commits."""
    db.query(TranscriptSegment).filter(TranscriptSegment.lesson_id == lesson.id).delete(
        synchronize_session=False
    )
    db.add_all(
        TranscriptSegment(
            lesson_id=lesson.id,
            position=position,
            start_ms=segment.start_ms,
            duration_ms=segment.duration_ms,
            text=segment.text,
        )
        for position, segment in enumerate(transcript.segments)
    )
    lesson.transcript = transcript.text
    lesson.transcript_language = transcript.language
    lesson.transcript_is_generated = transcript.is_generated


def has_usable_text(transcript: str | None) -> bool:
    """Long enough to summarise or quiz on (shared threshold with llm_service)."""
    from app.services.llm_service import MIN_TRANSCRIPT_LEN

    return bool(transcript and len(transcript.strip()) >= MIN_TRANSCRIPT_LEN)


def known_to_have_no_transcript(lesson: Lesson) -> bool:
    """True when a transcript API already said this video has no captions (don't ask again)."""
    if lesson.transcript or lesson.extraction_status != "no_transcript":
        return False
    error = lesson.extraction_error or ""
    return any(marker in error for marker in _API_VERDICT_MARKERS)


def transcript_obtainable(lesson: Lesson) -> bool:
    """Whether the lesson has a transcript or one may still be fetched."""
    from app.services import transcript_providers

    if lesson.transcript:
        return True
    return bool(
        lesson.video_url
        and transcript_providers.configured_providers()
        and not known_to_have_no_transcript(lesson)
    )


def ensure_transcript(db: Session, lesson_id: int) -> str:
    """Return the lesson's transcript text, fetching and saving it first if it's missing.

    The fetch spends transcript-API quota, so it runs only here, when a feature needs
    the text. The request's pooled connection is released during the slow call (COR-2).
    Raises ``TranscriptUnavailable``; a final "no captions" is recorded on the lesson so
    it isn't asked for again.
    """
    lesson = db.get(Lesson, lesson_id)
    if lesson is None:
        raise TranscriptUnavailable("video_unavailable", "Lesson not found")
    if lesson.transcript:
        return lesson.transcript
    if known_to_have_no_transcript(lesson):
        raise TranscriptUnavailable("no_captions", lesson.extraction_error or "No captions")
    video_id = youtube_service.extract_video_id_from_url(lesson.video_url)
    if not video_id:
        raise TranscriptUnavailable("video_unavailable", "The lesson has no YouTube video")
    db.rollback()

    try:
        transcript = youtube_service.get_transcript(video_id)
    except TranscriptUnavailable as exc:
        if exc.permanent:
            row = db.get(Lesson, lesson_id)
            if row is not None and not row.transcript:
                row.extraction_status = "no_transcript"
                row.extraction_error = f"{exc.reason}: {exc}"
                db.commit()
        raise

    row = db.get(Lesson, lesson_id)
    if row is None:
        raise TranscriptUnavailable("video_unavailable", "Lesson not found")
    save_transcript(db, row, transcript)
    row.extraction_status = "completed"
    row.extraction_error = None
    db.commit()
    return transcript.text
