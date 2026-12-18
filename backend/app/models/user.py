from sqlalchemy import Boolean, Column, DateTime, Index, Integer, String, false, func
from sqlalchemy.orm import relationship
from app.models.base import Base


class User(Base):
    __tablename__ = "users"
    # Guest cleanup scans guests by age.
    __table_args__ = (Index("ix_users_is_guest_created_at", "is_guest", "created_at"),)

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String, unique=True, nullable=False, index=True)
    password_hash = Column(String, nullable=False)
    name = Column(String)
    avatar_url = Column(String)
    # Password logins need a verified email; Google sign-in verifies it.
    email_verified = Column(Boolean, nullable=False, default=False, server_default=false())
    # Demo accounts: rate-limited per feature and deleted after GUEST_TTL_HOURS.
    is_guest = Column(Boolean, nullable=False, default=False, server_default=false())
    guest_imports_used = Column(Integer, nullable=False, default=0, server_default="0")
    guest_summaries_used = Column(Integer, nullable=False, default=0, server_default="0")
    guest_recommendations_used = Column(Integer, nullable=False, default=0, server_default="0")
    guest_quizzes_used = Column(Integer, nullable=False, default=0, server_default="0")
    guest_questions_used = Column(Integer, nullable=False, default=0, server_default="0")
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())

    courses = relationship("Course", back_populates="creator")
    progress = relationship("Progress", back_populates="user")
    stats = relationship("UserStats", back_populates="user", uselist=False)
