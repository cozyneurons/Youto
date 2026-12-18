from pydantic import BaseModel, ConfigDict, Field
from datetime import datetime


# progress.time_spent is a 32-bit INTEGER column; larger values would be a DB error (500).
INT32_MAX = 2**31 - 1


class ProgressResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    lesson_id: int
    completed: bool = False
    completion_date: datetime | None = None
    time_spent: int = 0
    watched_percentage: float = 0.0
    notes: str | None = None


class ProgressUpdate(BaseModel):
    watched_percentage: float | None = Field(default=None, ge=0, le=100)
    time_spent: int | None = Field(default=None, ge=0, le=INT32_MAX)


class WatchTimeUpdate(BaseModel):
    lesson_id: int
    time_spent: int = Field(ge=0, le=INT32_MAX)
    watched_percentage: float = Field(ge=0, le=100)


class CourseProgressResponse(BaseModel):
    completed: int
    total: int
    percentage: float
    # The caller's completed lessons in this course, ascending. Added for the lesson
    # checkmarks; older clients ignore it.
    completed_lesson_ids: list[int] = []
