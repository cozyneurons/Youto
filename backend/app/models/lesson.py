from sqlalchemy import Boolean, Column, Integer, String, Text, DateTime, ForeignKey, func
from sqlalchemy.orm import relationship
from app.models.base import Base


class Lesson(Base):
    __tablename__ = "lessons"

    id = Column(Integer, primary_key=True, index=True)
    course_id = Column(Integer, ForeignKey("courses.id"), nullable=False, index=True)
    title = Column(String, nullable=False)
    description = Column(Text)
    order_index = Column(Integer, nullable=False)  # immutable — from playlist position
    video_url = Column(String)
    duration = Column(Integer)  # seconds
    transcript = Column(Text)
    transcript_language = Column(String(16), nullable=True)  # e.g. "en"
    transcript_is_generated = Column(Boolean, nullable=True)  # YouTube's automatic captions
    summary = Column(Text)  # Gemini-generated summary
    quiz = Column(Text, nullable=True)  # Gemini-generated quiz, JSON (see quiz_service)
    quiz_generated_at = Column(DateTime, nullable=True)
    phase = Column(String)  # Groq-generated course phase name
    extraction_status = Column(
        String, default="pending"
    )  # pending, processing, completed, no_transcript, failed, pending_retry
    extraction_attempts = Column(Integer, default=0)
    extraction_error = Column(Text, nullable=True)
    processing_started_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, server_default=func.now())

    course = relationship("Course", back_populates="lessons")
    progress = relationship("Progress", back_populates="lesson", cascade="all, delete-orphan")
    # The database deletes segments with their lesson (ON DELETE CASCADE).
    transcript_segments = relationship(
        "TranscriptSegment",
        back_populates="lesson",
        order_by="TranscriptSegment.position",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )
