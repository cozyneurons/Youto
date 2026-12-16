from __future__ import annotations
from pydantic import BaseModel, ConfigDict, Field, field_validator
from datetime import datetime, date
from typing import List


TITLE_MAX = 200
# YouTube allows 5 000-character descriptions; imported ones must still round-trip.
DESCRIPTION_MAX = 10_000
URL_MAX = 2048


class CourseCreate(BaseModel):
    title: str = Field(min_length=1, max_length=TITLE_MAX)
    description: str | None = Field(None, max_length=DESCRIPTION_MAX)
    youtube_url: str = Field(max_length=URL_MAX)
    thumbnail_url: str | None = Field(None, max_length=URL_MAX)
    total_duration: int | None = None
    deadline: date | None = None


class CourseUpdate(BaseModel):
    title: str | None = Field(None, min_length=1, max_length=TITLE_MAX)
    description: str | None = Field(None, max_length=DESCRIPTION_MAX)
    youtube_url: str | None = Field(None, max_length=URL_MAX)
    thumbnail_url: str | None = Field(None, max_length=URL_MAX)
    total_duration: int | None = None
    deadline: date | None = None

    @field_validator("title", mode="before")
    @classmethod
    def _title_not_null(cls, value):
        # Omitting title is fine; an explicit null would hit the NOT NULL column (500).
        if value is None:
            raise ValueError("title cannot be null")
        return value


class CourseResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    description: str | None = None
    youtube_url: str | None = None
    thumbnail_url: str | None = None
    total_duration: int | None = None
    deadline: date | None = None
    created_by: int | None = None
    created_at: datetime | None = None
    import_status: str = "ready"


class CourseDetailResponse(CourseResponse):
    lessons: List[LessonResponse] = []


# Avoid circular import — resolve after LessonResponse is defined
from app.schemas.lesson import LessonResponse  # noqa: E402

CourseDetailResponse.model_rebuild()
