"""COR-2: no pooled DB connection is held (in a transaction) during slow external calls.

Each stub of a slow call (captions, yt-dlp, Groq, Gemini, Reddit/YouTube search) asserts
that the session the code under test uses is not inside a transaction at that moment.
"""

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.models.course import Course
from app.models.lesson import Lesson
from app.services.auth_service import create_access_token
from app.services.database import get_db
from app.services.youtube_service import Transcript, TranscriptSegment, TranscriptUnavailable
from tests.conftest import TestingSessionLocal


def _transcript(text):
    return Transcript([TranscriptSegment(0, 1000, text)], "en", True, "yt-dlp")


@pytest.fixture()
def sessions():
    return []


@pytest.fixture()
def recording_client(sessions, test_user):
    """Real auth (get_current_user queries via get_db) and a recorded request session."""

    def override_get_db():
        db = TestingSessionLocal()
        sessions.append(db)
        try:
            yield db
        finally:
            db.close()

    previous = dict(app.dependency_overrides)
    app.dependency_overrides[get_db] = override_get_db
    token = create_access_token({"sub": str(test_user.id)})
    try:
        with TestClient(app) as c:
            c.headers["Authorization"] = f"Bearer {token}"
            yield c
    finally:
        app.dependency_overrides = previous


@pytest.fixture()
def recording_session_factory(sessions, monkeypatch):
    """Point background tasks at the test DB and record the sessions they open."""

    def factory():
        db = TestingSessionLocal()
        sessions.append(db)
        return db

    monkeypatch.setattr("app.services.database.SessionLocal", factory)
    return factory


def _assert_released(sessions):
    assert sessions, "no session was recorded"
    assert not sessions[-1].in_transaction(), "DB transaction held during a slow call"


def _lesson(db, user, **kwargs):
    course = Course(title="C", created_by=user.id)
    db.add(course)
    db.commit()
    fields = {"title": "Lesson title", "order_index": 0, "duration": 100, **kwargs}
    lesson = Lesson(course_id=course.id, **fields)
    db.add(lesson)
    db.commit()
    return lesson.id


def test_generate_summary_releases_connection(
    recording_client, sessions, db_session, test_user, monkeypatch
):
    lesson_id = _lesson(
        db_session, test_user, video_url="https://www.youtube.com/watch?v=abc123def45"
    )

    def captions(video_id):
        _assert_released(sessions)
        return "a fetched transcript that is comfortably longer than fifty characters"

    def summarize(**kwargs):
        _assert_released(sessions)
        return "the summary"

    monkeypatch.setattr("app.services.youtube_service.get_captions", captions)
    monkeypatch.setattr("app.services.llm_service.generate_summary", summarize)

    resp = recording_client.post(f"/api/lessons/{lesson_id}/generate-summary")
    assert resp.status_code == 200
    assert resp.json() == {"summary": "the summary"}

    db_session.expire_all()
    row = db_session.get(Lesson, lesson_id)
    assert row.summary == "the summary"
    assert row.transcript.startswith("a fetched transcript")


def test_generate_summary_keeps_fetched_transcript_when_llm_fails(
    recording_client, sessions, db_session, test_user, monkeypatch
):
    lesson_id = _lesson(
        db_session, test_user, video_url="https://www.youtube.com/watch?v=abc123def45"
    )
    monkeypatch.setattr(
        "app.services.youtube_service.get_captions",
        lambda vid: "a fetched transcript that is comfortably longer than fifty characters",
    )
    monkeypatch.setattr("app.services.llm_service.generate_summary", lambda **kw: "")

    resp = recording_client.post(f"/api/lessons/{lesson_id}/generate-summary")
    assert resp.status_code == 503

    db_session.expire_all()
    row = db_session.get(Lesson, lesson_id)
    assert row.summary is None
    assert row.transcript.startswith("a fetched transcript")


def test_recommendations_release_connection(recording_client, sessions, monkeypatch):
    monkeypatch.setattr("app.routes.recommendations.get_cached_curriculum", lambda key: None)
    monkeypatch.setattr("app.routes.recommendations.cache_curriculum", lambda *a, **k: None)

    def recommend(topic, level):
        _assert_released(sessions)
        return {"playlist": topic}

    monkeypatch.setattr("app.routes.recommendations.get_recommendation", recommend)
    resp = recording_client.get("/api/recommendations/?topic=python")
    assert resp.status_code == 200


def test_import_task_releases_connection(
    recording_session_factory, sessions, db_session, test_user, monkeypatch
):
    from app.tasks.import_playlist import import_playlist_task

    course = Course(title="Importing", created_by=test_user.id, import_status="processing")
    db_session.add(course)
    db_session.commit()

    def playlist(url, max_videos=None):
        _assert_released(sessions)
        return {
            "title": "P",
            "description": "",
            "videos": [
                {
                    "video_id": "abc123def45",
                    "title": "V",
                    "order_index": 0,
                    "duration": 10,
                    "video_url": "https://www.youtube.com/watch?v=abc123def45",
                }
            ],
        }

    def phases(title, titles):
        _assert_released(sessions)
        return []

    monkeypatch.setattr("app.services.youtube_service.extract_playlist_info", playlist)
    monkeypatch.setattr("app.services.llm_service.generate_course_phases", phases)
    monkeypatch.setattr("app.services.redis_service.cache_curriculum", lambda *a, **k: None)
    monkeypatch.setattr("app.tasks.extract_video.extract_video_task", lambda vid, lid: None)

    import_playlist_task(course.id, "https://www.youtube.com/playlist?list=PLx", "key")

    db_session.expire_all()
    assert db_session.get(Course, course.id).import_status == "ready"


def test_import_task_handles_course_deleted_during_fetch(
    recording_session_factory, sessions, db_session, test_user, monkeypatch
):
    from app.tasks.import_playlist import import_playlist_task

    course = Course(title="Importing", created_by=test_user.id, import_status="processing")
    db_session.add(course)
    db_session.commit()
    course_id = course.id

    def playlist(url, max_videos=None):
        other = TestingSessionLocal()
        other.query(Course).filter(Course.id == course_id).delete()
        other.commit()
        other.close()
        return {"title": "P", "videos": [{"video_id": "v", "title": "V", "order_index": 0}]}

    monkeypatch.setattr("app.services.youtube_service.extract_playlist_info", playlist)
    monkeypatch.setattr("app.services.llm_service.generate_course_phases", lambda t, ts: [])
    called = []
    monkeypatch.setattr("app.services.redis_service.cache_curriculum", lambda *a: called.append(a))

    import_playlist_task(course_id, "https://www.youtube.com/playlist?list=PLx", "key")
    assert called == []
    assert db_session.query(Lesson).count() == 0


def test_extract_task_releases_connection(
    recording_session_factory, sessions, db_session, test_user, monkeypatch
):
    from app.tasks.extract_video import extract_video_task

    lesson_id = _lesson(db_session, test_user, description="")

    def transcript(video_id):
        _assert_released(sessions)
        return _transcript("fresh transcript")

    def metadata(url):
        _assert_released(sessions)
        return {}

    def summarize(transcript, *a, **k):
        _assert_released(sessions)
        return "ai description"

    monkeypatch.setattr("app.services.youtube_service.get_transcript", transcript)
    monkeypatch.setattr("app.services.youtube_service.extract_video_metadata", metadata)
    monkeypatch.setattr("app.services.llm_service.generate_summary", summarize)

    extract_video_task("abc123def45", lesson_id)

    db_session.expire_all()
    row = db_session.get(Lesson, lesson_id)
    assert row.extraction_status == "completed"
    assert row.transcript == "fresh transcript"
    assert row.description == "**AI Generated Description:**\n\nai description"


def test_extract_task_keeps_description_written_meanwhile(
    recording_session_factory, sessions, db_session, test_user, monkeypatch
):
    from app.tasks.extract_video import extract_video_task

    lesson_id = _lesson(db_session, test_user, description="")

    def metadata(url):
        other = TestingSessionLocal()
        other.get(Lesson, lesson_id).description = "written by someone else"
        other.commit()
        other.close()
        return {"description": "from yt-dlp"}

    def no_captions(video_id):
        raise TranscriptUnavailable("no_captions", "The video has no captions")

    monkeypatch.setattr("app.services.youtube_service.get_transcript", no_captions)
    monkeypatch.setattr("app.services.youtube_service.extract_video_metadata", metadata)

    extract_video_task("abc123def45", lesson_id)

    db_session.expire_all()
    row = db_session.get(Lesson, lesson_id)
    assert row.description == "written by someone else"
    assert row.extraction_status == "no_transcript"


def test_extract_task_marks_retry_on_failure(
    recording_session_factory, sessions, db_session, test_user, monkeypatch
):
    from app.tasks.extract_video import extract_video_task

    lesson_id = _lesson(db_session, test_user, description="has one")

    def boom(video_id):
        raise RuntimeError("captions down")

    monkeypatch.setattr("app.services.youtube_service.get_transcript", boom)
    extract_video_task("abc123def45", lesson_id)

    db_session.expire_all()
    row = db_session.get(Lesson, lesson_id)
    assert row.extraction_status == "pending_retry"
    assert row.extraction_attempts == 1


def _make_guest(db_session, user):
    user.is_guest = True
    db_session.commit()


def test_guest_summary_releases_connection_after_spending_quota(
    recording_client, sessions, db_session, test_user, monkeypatch
):
    _make_guest(db_session, test_user)
    lesson_id = _lesson(
        db_session, test_user, video_url="https://www.youtube.com/watch?v=abc123def45"
    )

    def captions(video_id):
        _assert_released(sessions)
        return "a fetched transcript that is comfortably longer than fifty characters"

    def summarize(**kwargs):
        _assert_released(sessions)
        return "the summary"

    monkeypatch.setattr("app.services.youtube_service.get_captions", captions)
    monkeypatch.setattr("app.services.llm_service.generate_summary", summarize)

    assert recording_client.post(f"/api/lessons/{lesson_id}/generate-summary").status_code == 200
    db_session.expire_all()
    assert test_user.guest_summaries_used == 1


def test_guest_recommendations_release_connection_after_spending_quota(
    recording_client, sessions, db_session, test_user, monkeypatch
):
    _make_guest(db_session, test_user)
    monkeypatch.setattr("app.routes.recommendations.get_cached_curriculum", lambda key: None)
    monkeypatch.setattr("app.routes.recommendations.cache_curriculum", lambda *a, **k: None)

    def recommend(topic, level):
        _assert_released(sessions)
        return {"playlist": topic}

    monkeypatch.setattr("app.routes.recommendations.get_recommendation", recommend)
    assert recording_client.get("/api/recommendations/?topic=python").status_code == 200
    db_session.expire_all()
    assert test_user.guest_recommendations_used == 1
