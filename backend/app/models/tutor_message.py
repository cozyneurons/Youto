from sqlalchemy import Boolean, Column, DateTime, ForeignKey, Index, Integer, String, Text, func

from app.models.base import Base


class TutorMessage(Base):
    """One turn of a learner's chat with the AI tutor about a lesson's video.

    A chat belongs to one user and one lesson and is private to that user, also on a
    shared course. The database deletes messages with their user or lesson
    (ON DELETE CASCADE).
    """

    __tablename__ = "tutor_messages"

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    lesson_id = Column(Integer, ForeignKey("lessons.id", ondelete="CASCADE"), nullable=False)
    role = Column(String(16), nullable=False)  # "user" (the learner) or "assistant"
    content = Column(Text, nullable=False)
    # The moment of the video (seconds from the start) a question is about, if any.
    at_seconds = Column(Integer, nullable=True)
    # On answers: whether the transcript was available to base the answer on.
    grounded = Column(Boolean, nullable=True)
    created_at = Column(DateTime, server_default=func.now(), nullable=False)

    __table_args__ = (
        # A chat is read in order for one user and lesson.
        Index("ix_tutor_messages_user_lesson_id", "user_id", "lesson_id", "id"),
        # Keeps the ON DELETE CASCADE from lessons fast.
        Index("ix_tutor_messages_lesson_id", "lesson_id"),
    )
