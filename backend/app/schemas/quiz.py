from pydantic import BaseModel


class QuizQuestionResponse(BaseModel):
    question: str
    options: list[str]
    answer_index: int
    explanation: str


class QuizResponse(BaseModel):
    questions: list[QuizQuestionResponse]


class LessonQuizResponse(BaseModel):
    # None until a quiz has been generated for this lesson.
    quiz: QuizResponse | None = None
    # Whether a quiz can be generated (it needs the lesson's transcript).
    has_transcript: bool


class GenerateQuizRequest(BaseModel):
    # Replace the saved quiz with a new one (counts against the rate limit).
    regenerate: bool = False
