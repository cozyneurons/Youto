"""AI quizzes: generation from the transcript, caching, validation, limits and access."""

import json

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.models.course import Course
from app.models.lesson import Lesson
from app.models.user import User
from app.services import llm_service, quiz_service, rate_limit
from app.services.auth_service import create_access_token
from app.services.database import get_db
from tests.conftest import TestingSessionLocal

TRANSCRIPT = "In this lesson we explain how photosynthesis turns light into sugar. " * 20


def _quiz_json(count=10, answer_index=1):
    return json.dumps(
        {
            "questions": [
                {
                    "question": f"Question {i}?",
                    "options": [f"A{i}", f"B{i}", f"C{i}", f"D{i}"],
                    "answer_index": answer_index,
                    "explanation": "Because.",
                }
                for i in range(count)
            ]
        }
    )


@pytest.fixture()
def gemini(monkeypatch):
    """Fake Gemini: answers come from ``state['answers']`` in order; calls are recorded."""
    state = {"answers": [_quiz_json()], "calls": []}

    def fake_call(task, prompt, generation_config=None):
        assert task == "quiz"
        state["calls"].append({"prompt": prompt, "config": generation_config})
        answer = state["answers"][min(len(state["calls"]) - 1, len(state["answers"]) - 1)]
        if isinstance(answer, Exception):
            raise answer
        return answer

    monkeypatch.setattr(llm_service, "call_llm", fake_call)
    monkeypatch.setattr(llm_service, "is_ready", lambda task: True)
    return state


def _lesson(db_session, user_id, transcript=TRANSCRIPT) -> int:
    course = Course(title="Course", created_by=user_id)
    db_session.add(course)
    db_session.commit()
    lesson = Lesson(
        course_id=course.id, title="Photosynthesis", order_index=0, transcript=transcript
    )
    db_session.add(lesson)
    db_session.commit()
    return lesson.id


def test_get_quiz_before_generation(auth_client, db_session, test_user):
    lesson_id = _lesson(db_session, test_user.id)
    resp = auth_client.get(f"/api/lessons/{lesson_id}/quiz")
    assert resp.status_code == 200
    assert resp.json() == {"quiz": None, "has_transcript": True}


def test_generate_quiz_sends_transcript_with_json_schema(
    auth_client, db_session, test_user, gemini
):
    lesson_id = _lesson(db_session, test_user.id)
    resp = auth_client.post(f"/api/lessons/{lesson_id}/quiz")
    assert resp.status_code == 200
    questions = resp.json()["quiz"]["questions"]
    assert len(questions) == 10
    assert questions[0]["options"] == ["A0", "B0", "C0", "D0"]
    assert questions[0]["answer_index"] == 1

    (call,) = gemini["calls"]
    assert "photosynthesis turns light into sugar" in call["prompt"]
    assert "Photosynthesis" in call["prompt"]
    assert call["config"]["response_mime_type"] == "application/json"
    assert "in English, even when the transcript is in another language" in call["prompt"]
    assert "questions" in call["config"]["response_schema"]["properties"]


def test_saved_quiz_is_reused_without_calling_gemini(auth_client, db_session, test_user, gemini):
    lesson_id = _lesson(db_session, test_user.id)
    first = auth_client.post(f"/api/lessons/{lesson_id}/quiz").json()
    again = auth_client.post(f"/api/lessons/{lesson_id}/quiz").json()
    fetched = auth_client.get(f"/api/lessons/{lesson_id}/quiz").json()
    assert first == again
    assert fetched["quiz"] == first["quiz"]
    assert len(gemini["calls"]) == 1


def test_regenerate_replaces_saved_quiz(auth_client, db_session, test_user, gemini):
    lesson_id = _lesson(db_session, test_user.id)
    gemini["answers"] = [_quiz_json(answer_index=1), _quiz_json(answer_index=3)]
    auth_client.post(f"/api/lessons/{lesson_id}/quiz")
    resp = auth_client.post(f"/api/lessons/{lesson_id}/quiz", json={"regenerate": True})
    assert resp.status_code == 200
    assert resp.json()["quiz"]["questions"][0]["answer_index"] == 3
    stored = auth_client.get(f"/api/lessons/{lesson_id}/quiz").json()["quiz"]
    assert stored["questions"][0]["answer_index"] == 3
    assert len(gemini["calls"]) == 2


def test_malformed_answer_is_retried_once(auth_client, db_session, test_user, gemini):
    lesson_id = _lesson(db_session, test_user.id)
    gemini["answers"] = ["not json", _quiz_json()]
    resp = auth_client.post(f"/api/lessons/{lesson_id}/quiz")
    assert resp.status_code == 200
    assert len(gemini["calls"]) == 2


def test_persistently_invalid_quiz_is_503_and_not_saved(auth_client, db_session, test_user, gemini):
    lesson_id = _lesson(db_session, test_user.id)
    gemini["answers"] = [_quiz_json(count=7)]
    resp = auth_client.post(f"/api/lessons/{lesson_id}/quiz")
    assert resp.status_code == 503
    assert len(gemini["calls"]) == quiz_service.MAX_ATTEMPTS
    assert auth_client.get(f"/api/lessons/{lesson_id}/quiz").json()["quiz"] is None


def test_gemini_quota_exhausted_is_friendly_503(auth_client, db_session, test_user, gemini):
    lesson_id = _lesson(db_session, test_user.id)
    gemini["answers"] = [llm_service.GeminiQuotaError("429")]
    resp = auth_client.post(f"/api/lessons/{lesson_id}/quiz")
    assert resp.status_code == 503
    assert resp.json()["detail"] == quiz_service.BUSY_DETAIL
    assert resp.headers["Retry-After"] == "60"
    assert len(gemini["calls"]) == 1, "a quota error must not be retried"


def test_no_transcript_is_400_without_calling_gemini(auth_client, db_session, test_user, gemini):
    lesson_id = _lesson(db_session, test_user.id, transcript=None)
    assert auth_client.get(f"/api/lessons/{lesson_id}/quiz").json() == {
        "quiz": None,
        "has_transcript": False,
    }
    resp = auth_client.post(f"/api/lessons/{lesson_id}/quiz")
    assert resp.status_code == 400
    assert resp.json()["detail"] == quiz_service.NO_TRANSCRIPT_DETAIL
    assert gemini["calls"] == []


def test_quiz_needs_course_access(auth_client, db_session, gemini):
    other = User(email="other@example.com", password_hash="x", name="Other")
    db_session.add(other)
    db_session.commit()
    lesson_id = _lesson(db_session, other.id)
    assert auth_client.get(f"/api/lessons/{lesson_id}/quiz").status_code == 404
    assert auth_client.post(f"/api/lessons/{lesson_id}/quiz").status_code == 404
    assert gemini["calls"] == []


def test_generation_is_rate_limited_but_saved_quizzes_are_not(
    auth_client, db_session, test_user, gemini, monkeypatch
):
    monkeypatch.setattr(rate_limit, "GENERATE_QUIZ", rate_limit.Limit("generate-quiz", 2, 3600))
    lesson_id = _lesson(db_session, test_user.id)
    path = f"/api/lessons/{lesson_id}/quiz"
    assert auth_client.post(path).status_code == 200
    assert auth_client.post(path, json={"regenerate": True}).status_code == 200
    resp = auth_client.post(path, json={"regenerate": True})
    assert resp.status_code == 429
    assert "Retry-After" in resp.headers
    # The saved quiz still opens once the limit is hit.
    assert auth_client.post(path).status_code == 200
    assert len(gemini["calls"]) == 2


def test_guest_gets_one_quiz_and_failures_are_refunded(db_session, gemini):
    guest = User(email="g@guest.youto.invalid", password_hash="x", name="Guest", is_guest=True)
    db_session.add(guest)
    db_session.commit()
    first_lesson = _lesson(db_session, guest.id)
    second_lesson = _lesson(db_session, guest.id)

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    previous = dict(app.dependency_overrides)
    app.dependency_overrides[get_db] = override_get_db
    try:
        with TestClient(app) as client:
            token = create_access_token({"sub": str(guest.id)})
            client.headers["Authorization"] = f"Bearer {token}"

            gemini["answers"] = [llm_service.GeminiQuotaError("429")]
            assert client.post(f"/api/lessons/{first_lesson}/quiz").status_code == 503
            db_session.refresh(guest)
            assert guest.guest_quizzes_used == 0

            gemini["answers"] = [_quiz_json()]
            gemini["calls"].clear()
            assert client.post(f"/api/lessons/{first_lesson}/quiz").status_code == 200
            # Opening the saved quiz again is free.
            assert client.post(f"/api/lessons/{first_lesson}/quiz").status_code == 200

            resp = client.post(f"/api/lessons/{second_lesson}/quiz")
            assert resp.status_code == 403
            assert resp.json()["detail"]["code"] == "guest_limit"
            assert resp.json()["detail"]["feature"] == "quiz"
            db_session.refresh(guest)
            assert guest.guest_quizzes_used == 1
    finally:
        app.dependency_overrides = previous


@pytest.mark.parametrize(
    "raw",
    [
        "```json\n" + _quiz_json() + "\n```",
        _quiz_json(),
    ],
)
def test_parse_quiz_accepts_json_and_fenced_json(raw):
    assert len(quiz_service.parse_quiz(raw).questions) == 10


@pytest.mark.parametrize(
    "mutate",
    [
        lambda q: q["questions"][0].update(answer_index=4),
        lambda q: q["questions"][0].update(options=["a", "b", "c"]),
        lambda q: q["questions"][0].update(options=["a", "a", "b", "c"]),
        lambda q: q["questions"][0].update(question="  "),
        lambda q: q["questions"].pop(),
    ],
)
def test_parse_quiz_rejects_invalid_quizzes(mutate):
    quiz = json.loads(_quiz_json())
    mutate(quiz)
    with pytest.raises(ValueError):
        quiz_service.parse_quiz(json.dumps(quiz))


def test_call_gemini_raises_quota_error_when_every_model_is_rate_limited(monkeypatch):
    from google.api_core.exceptions import ResourceExhausted

    tried = []

    class FakeModel:
        def __init__(self, name):
            tried.append(name)

        def generate_content(self, prompt, generation_config=None):
            raise ResourceExhausted("quota")

    monkeypatch.setattr(llm_service.settings, "GEMINI_MODELS", ["first", "second"])
    monkeypatch.setattr("google.generativeai.GenerativeModel", FakeModel)
    with pytest.raises(llm_service.GeminiQuotaError):
        llm_service.call_gemini("hi", generation_config={"response_mime_type": "application/json"})
    assert tried == ["first", "second"]


@pytest.fixture()
def transcript_api(monkeypatch):
    """A configured transcript API whose answer comes from ``state['result']``."""
    from app.services import transcript_providers, youtube_service
    from app.services.youtube_service import Transcript, TranscriptSegment

    monkeypatch.setattr(transcript_providers.settings, "SERPAPI_API_KEY", "k")
    state = {
        "result": Transcript([TranscriptSegment(0, 1000, TRANSCRIPT)], "en", False, "serpapi"),
        "calls": 0,
    }

    def fake(video_id):
        state["calls"] += 1
        if isinstance(state["result"], Exception):
            raise state["result"]
        return state["result"]

    monkeypatch.setattr(youtube_service, "get_transcript", fake)
    return state


def _video_lesson(db_session, user_id) -> int:
    course = Course(title="Course", created_by=user_id)
    db_session.add(course)
    db_session.commit()
    lesson = Lesson(
        course_id=course.id,
        title="Photosynthesis",
        order_index=0,
        video_url="https://www.youtube.com/watch?v=abc123def45",
    )
    db_session.add(lesson)
    db_session.commit()
    return lesson.id


def test_quiz_fetches_a_missing_transcript_on_demand(
    auth_client, db_session, test_user, gemini, transcript_api
):
    lesson_id = _video_lesson(db_session, test_user.id)
    assert auth_client.get(f"/api/lessons/{lesson_id}/quiz").json()["has_transcript"] is True
    resp = auth_client.post(f"/api/lessons/{lesson_id}/quiz")
    assert resp.status_code == 200
    assert "photosynthesis turns light into sugar" in gemini["calls"][0]["prompt"]
    db_session.expire_all()
    assert db_session.get(Lesson, lesson_id).transcript.startswith("In this lesson")
    # Regenerating reuses the saved transcript.
    auth_client.post(f"/api/lessons/{lesson_id}/quiz", json={"regenerate": True})
    assert transcript_api["calls"] == 1


def test_transcript_quota_is_a_friendly_503_and_refunds_guests(db_session, gemini, transcript_api):
    from app.services.youtube_service import TranscriptUnavailable

    guest = User(email="q@guest.youto.invalid", password_hash="x", name="Guest", is_guest=True)
    db_session.add(guest)
    db_session.commit()
    lesson_id = _video_lesson(db_session, guest.id)
    transcript_api["result"] = TranscriptUnavailable("quota", "Every transcript API is out")

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    previous = dict(app.dependency_overrides)
    app.dependency_overrides[get_db] = override_get_db
    try:
        with TestClient(app) as client:
            client.headers["Authorization"] = (
                f"Bearer {create_access_token({'sub': str(guest.id)})}"
            )
            resp = client.post(f"/api/lessons/{lesson_id}/quiz")
    finally:
        app.dependency_overrides = previous
    assert resp.status_code == 503
    assert resp.json()["detail"] == quiz_service.TRANSCRIPT_QUOTA_DETAIL
    assert gemini["calls"] == []
    db_session.refresh(guest)
    assert guest.guest_quizzes_used == 0


def test_video_without_captions_is_400(auth_client, db_session, test_user, gemini, transcript_api):
    from app.services.youtube_service import TranscriptUnavailable

    lesson_id = _video_lesson(db_session, test_user.id)
    transcript_api["result"] = TranscriptUnavailable("no_captions", "SerpApi: No transcript")
    resp = auth_client.post(f"/api/lessons/{lesson_id}/quiz")
    assert resp.status_code == 400
    assert resp.json()["detail"] == quiz_service.NO_TRANSCRIPT_DETAIL
    # Remembered: the card stops offering the button and the API isn't asked again.
    assert auth_client.get(f"/api/lessons/{lesson_id}/quiz").json()["has_transcript"] is False
    assert auth_client.post(f"/api/lessons/{lesson_id}/quiz").status_code == 400
    assert transcript_api["calls"] == 1
