from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field, field_validator

from app.schemas.base import BaseResponse

# Long enough for a pasted code snippet or a detailed doubt, short enough for the prompt.
MAX_QUESTION_CHARS = 1000
# Ten hours: longer than any lesson, so a bad value can't reach the prompt.
MAX_AT_SECONDS = 10 * 60 * 60


class TutorMessageResponse(BaseResponse):
    id: int
    # "user" is the learner's question, "assistant" the tutor's answer.
    role: Literal["user", "assistant"]
    content: str
    # The moment of the video (seconds) a question is about, if any.
    at_seconds: int | None = None
    # On answers: False when the video had no transcript to base the answer on.
    grounded: bool | None = None
    created_at: datetime | None = None


class TutorThreadResponse(BaseModel):
    # Oldest first.
    messages: list[TutorMessageResponse]
    # Whether answers can use the video's transcript (it exists or can still be fetched).
    has_transcript: bool


class AskTutorRequest(BaseModel):
    question: str = Field(max_length=MAX_QUESTION_CHARS)
    # The moment of the video the question is about, e.g. where the player is paused.
    at_seconds: int | None = Field(default=None, ge=0, le=MAX_AT_SECONDS)

    @field_validator("question")
    @classmethod
    def _question_not_blank(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Ask a question first.")
        return value


class AskTutorResponse(BaseModel):
    question: TutorMessageResponse
    answer: TutorMessageResponse
