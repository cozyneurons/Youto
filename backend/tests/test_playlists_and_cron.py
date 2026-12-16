"""Tests for health, playlist extraction, cron recovery, and background summary task."""

import pytest

from app.config import settings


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
    monkeypatch.setattr("app.tasks.retry_extractions.transcript_health", lambda: {})
    monkeypatch.setattr("app.tasks.cleanup_imports.cleanup_stuck_imports", lambda: 1)
    monkeypatch.setattr("app.tasks.cleanup_guests.cleanup_expired_guests", lambda: 3)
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
    assert r2.json()["queued"] == 2
    assert r2.json()["removed_imports"] == 1
    assert r2.json()["removed_guests"] == 3


# ── Stuck playlist imports (COR-3) ───────────────────────────────────────────


def _course_at(db, user, status, age):
    from datetime import datetime, timezone

    from app.models.course import Course

    created = datetime.now(timezone.utc).replace(tzinfo=None) - age
    course = Course(title=status, created_by=user.id, import_status=status, created_at=created)
    db.add(course)
    db.commit()
    return course.id


def test_cleanup_deletes_only_old_processing_imports(db_session, test_user, monkeypatch):
    from datetime import timedelta

    from app.models.course import Course
    from app.models.notification import Notification
    from app.tasks.cleanup_imports import cleanup_stuck_imports
    from tests.conftest import TestingSessionLocal

    monkeypatch.setattr("app.services.database.SessionLocal", TestingSessionLocal)
    stuck = _course_at(db_session, test_user, "processing", timedelta(minutes=31))
    fresh = _course_at(db_session, test_user, "processing", timedelta(minutes=5))
    ready = _course_at(db_session, test_user, "ready", timedelta(hours=2))
    db_session.add(Notification(user_id=test_user.id, course_id=stuck, message="m", type="t"))
    db_session.commit()

    assert cleanup_stuck_imports() == 1

    db_session.expire_all()
    assert {c.id for c in db_session.query(Course)} == {fresh, ready}
    assert db_session.query(Notification).count() == 0


def test_cleanup_keeps_import_that_finishes_meanwhile(db_session, test_user, monkeypatch):
    from datetime import timedelta

    from app.models.course import Course
    from app.tasks import cleanup_imports
    from tests.conftest import TestingSessionLocal

    monkeypatch.setattr("app.services.database.SessionLocal", TestingSessionLocal)
    course_id = _course_at(db_session, test_user, "processing", timedelta(hours=1))
    real_delete = cleanup_imports._delete_if_still_processing

    def finish_then_delete(db, ids):
        other = TestingSessionLocal()
        other.get(Course, course_id).import_status = "ready"
        other.commit()
        other.close()
        return real_delete(db, ids)

    monkeypatch.setattr(cleanup_imports, "_delete_if_still_processing", finish_then_delete)
    assert cleanup_imports.cleanup_stuck_imports() == 0
    db_session.expire_all()
    assert db_session.get(Course, course_id) is not None


def test_retry_cron_removes_stuck_imports(client, db_session, test_user, monkeypatch):
    from datetime import timedelta

    from tests.conftest import TestingSessionLocal

    monkeypatch.setattr(settings, "CRON_SECRET", CRON_SECRET)
    monkeypatch.setattr("app.services.database.SessionLocal", TestingSessionLocal)
    monkeypatch.setattr("app.tasks.retry_extractions.retry_incomplete_extractions", lambda bg: 0)
    _course_at(db_session, test_user, "processing", timedelta(hours=3))

    resp = client.post("/api/cron/retry-extractions", headers={"X-Cron-Secret": CRON_SECRET})
    assert resp.status_code == 200
    assert resp.json()["removed_imports"] == 1
    from app.models.course import Course

    db_session.expire_all()
    assert db_session.query(Course).count() == 0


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
        lambda url, max_videos=None: {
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
    def boom(url, max_videos=None):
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
