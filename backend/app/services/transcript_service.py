"""Store fetched transcripts on lessons."""

from __future__ import annotations

from sqlalchemy.orm import Session

from app.models.lesson import Lesson
from app.models.transcript_segment import TranscriptSegment
from app.services.youtube_service import Transcript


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
