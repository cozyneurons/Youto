"""Tests for health, playlist extraction, cron recovery, and background summary task."""

import pytest

from app.config import settings
from app.models.course import Course
from app.models.lesson import Lesson
from app.tasks import generate_summaries


def test_health_endpoint(client):
    resp = client.get("/api/health")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok"}


CRON_PATHS = ["/api/cron/check-overdue", "/api/cron/retry-extractions"]
CRON_SECRET = "test-cron-secret-0123456789abcdef"


@pytest.fixture()
def cron_secret(monkeypatch):
    monkeypatch.setattr(settings, "CRON_SECRET", CRON_SECRET)
    monkeypatch.setattr("app.tasks.check_overdue.check_overdue_courses_task", lambda: None)
    monkeypatch.setattr("app.tasks.retry_extractions.retry_incomplete_extractions", lambda bg: 2)
    return CRON_SECRET


def test_cron_endpoints_reject_wrong_or_missing_secret(client, cron_secret):
    for path in CRON_PATHS:
        assert client.post(path).status_code == 403
        assert client.post(path, headers={"X-Cron-Secret": "wrong"}).status_code == 403


def test_cron_endpoints_reject_jwt_signing_key(client, cron_secret):
    """The JWT signing key must no longer work as a cron credential, in any position."""
    for path in CRON_PATHS:
        assert client.post(f"{path}?token={settings.SECRET_KEY}").status_code == 403
        headers = {"X-Cron-Secret": settings.SECRET_KEY}
        assert client.post(path, headers=headers).status_code == 403


def test_cron_endpoints_disabled_without_secret(client, monkeypatch):
    monkeypatch.setattr(settings, "CRON_SECRET", "")
    for path in CRON_PATHS:
        assert client.post(path, headers={"X-Cron-Secret": ""}).status_code == 503


def test_cron_endpoints_accept_valid_secret(client, cron_secret):
    headers = {"X-Cron-Secret": cron_secret}
    r1 = client.post("/api/cron/check-overdue", headers=headers)
    r2 = client.post("/api/cron/retry-extractions", headers=headers)
    assert r1.status_code == 200
    assert r2.status_code == 200
    assert "2" in r2.json()["message"]


@pytest.fixture()
def import_env(monkeypatch):
    """Point the background import at the test DB and stub Redis/transcripts."""
    from tests.conftest import TestingSessionLocal

    monkeypatch.setattr("app.services.database.SessionLocal", TestingSessionLocal)
    monkeypatch.setattr("app.routes.playlists.get_cached_curriculum", lambda key: None)
    monkeypatch.setattr("app.services.redis_service.cache_curriculum", lambda key, val: None)
    monkeypatch.setattr("app.tasks.extract_video.extract_video_task", lambda vid, lid: None)


def test_extract_playlist_success(auth_client, import_env, monkeypatch):
    monkeypatch.setattr(
        "app.services.youtube_service.extract_playlist_info",
        lambda url: {
            "title": "Demo Playlist",
            "description": "Learn FastAPI",
            "thumbnail": "https://img.youtube.com/vi/abc123def45/hqdefault.jpg",
            "videos": [
                {
                    "video_id": "abc123def45",
                    "title": "Intro to FastAPI",
                    "description": "Getting started",
                    "order_index": 0,
                    "duration": 180,
                    "video_url": "https://www.youtube.com/watch?v=abc123def45",
                    "thumbnail_url": "https://img.youtube.com/vi/abc123def45/hqdefault.jpg",
                },
                {
                    "video_id": "xyz987uvw12",
                    "title": "SQLAlchemy Models",
                    "description": "Database layer",
                    "order_index": 1,
                    "duration": 240,
                    "video_url": "https://www.youtube.com/watch?v=xyz987uvw12",
                    "thumbnail_url": "https://img.youtube.com/vi/xyz987uvw12/hqdefault.jpg",
                },
            ],
        },
    )
    monkeypatch.setattr(
        "app.services.llm_service.generate_course_phases",
        lambda title, titles: [
            {"video_index": 0, "phase_name": "Module 1: Basics"},
            {"video_index": 1, "phase_name": "Module 1: Basics"},
        ],
    )

    resp = auth_client.post(
        "/api/playlists/extract",
        json={"youtube_url": "https://www.youtube.com/playlist?list=PLtest123"},
    )
    # Returns immediately with a pending course; the import runs as a background task.
    assert resp.status_code == 202
    pending = resp.json()
    assert pending["import_status"] == "processing"
    assert pending["lessons"] == []

    # TestClient runs background tasks before returning, so the course is now ready.
    data = auth_client.get(f"/api/courses/{pending['id']}").json()
    assert data["import_status"] == "ready"
    assert data["title"] == "Demo Playlist"
    assert len(data["lessons"]) == 2
    assert data["lessons"][0]["phase"] == "Module 1: Basics"


def test_extract_playlist_failure_removes_course_without_leaking(
    auth_client, import_env, monkeypatch
):
    def boom(url):
        raise RuntimeError("yt-dlp exploded at /internal/path/secret")

    monkeypatch.setattr("app.services.youtube_service.extract_playlist_info", boom)

    resp = auth_client.post(
        "/api/playlists/extract",
        json={"youtube_url": "https://www.youtube.com/playlist?list=PLbroken"},
    )
    assert resp.status_code == 202
    assert "secret" not in resp.text

    # The placeholder course is removed; a polling client sees 404 and reports failure.
    assert auth_client.get(f"/api/courses/{resp.json()['id']}").status_code == 404
    assert auth_client.get("/api/courses/").json() == []


def test_generate_summary_task_raises_on_empty(db_session, test_user, monkeypatch):
    from tests.conftest import TestingSessionLocal

    course = Course(title="Task Course", created_by=test_user.id)
    db_session.add(course)
    db_session.commit()
    db_session.refresh(course)

    lesson = Lesson(
        course_id=course.id,
        title="Valid Lesson Title",
        order_index=0,
        transcript=None,
        description="Detailed lesson overview covering API routes and Pydantic schemas.",
    )
    db_session.add(lesson)
    db_session.commit()
    db_session.refresh(lesson)

    monkeypatch.setattr("app.services.database.SessionLocal", TestingSessionLocal)
    monkeypatch.setattr("app.services.llm_service.generate_summary", lambda *args, **kwargs: "")

    with pytest.raises(ValueError, match="returned empty"):
        generate_summaries.generate_summary_task(lesson.id)

    db_session.refresh(lesson)
    assert lesson.summary is None
