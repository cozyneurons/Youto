from sqlalchemy import Column, ForeignKey, Index, Integer, Text
from sqlalchemy.orm import relationship

from app.models.base import Base


class TranscriptSegment(Base):
    """One timestamped caption line of a lesson's video, in playback order.

    ``lessons.transcript`` keeps the joined text for summaries; these rows keep the
    timing, so features can point at the moment in the video something is said.
    """

    __tablename__ = "transcript_segments"

    id = Column(Integer, primary_key=True)
    lesson_id = Column(Integer, ForeignKey("lessons.id", ondelete="CASCADE"), nullable=False)
    position = Column(Integer, nullable=False)  # 0-based order within the lesson
    start_ms = Column(Integer, nullable=False)
    duration_ms = Column(Integer, nullable=False)
    text = Column(Text, nullable=False)

    lesson = relationship("Lesson", back_populates="transcript_segments")

    # Also serves lookups by lesson_id (leading column).
    __table_args__ = (
        Index("uq_transcript_segments_lesson_position", "lesson_id", "position", unique=True),
    )
