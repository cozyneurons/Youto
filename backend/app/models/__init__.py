# Register all models so SQLAlchemy discovers them for create_all / Alembic
from app.models.user import User
from app.models.course import Course
from app.models.lesson import Lesson
from app.models.progress import Progress
from app.models.user_stats import UserStats
from app.models.notification import Notification
from app.models.course_share import CourseShare
from app.models.transcript_segment import TranscriptSegment
from app.models.tutor_message import TutorMessage

__all__ = [
    "User",
    "Course",
    "Lesson",
    "Progress",
    "UserStats",
    "Notification",
    "CourseShare",
    "TranscriptSegment",
    "TutorMessage",
]
