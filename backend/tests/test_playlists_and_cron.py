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


def test_cron_endpoints_reject_invalid_token(client):
    r1 = client.post("/api/cron/check-overdue?token=wrong-token")
    r2 = client.post("/api/cron/retry-extractions?token=wrong-token")
    assert r1.status_code == 403
    assert r2.status_code == 403


def test_cron_endpoints_accept_valid_token(client, monkeypatch):
    monkeypatch.setattr("app.tasks.check_overdue.check_overdue_courses_task", lambda: None)
    monkeypatch.setattr("app.tasks.retry_extractions.retry_incomplete_extractions", lambda bg: 2)

    r1 = client.post(f"/api/cron/check-overdue?token={settings.SECRET_KEY}")
    r2 = client.post(f"/api/cron/retry-extractions?token={settings.SECRET_KEY}")
    assert r1.status_code == 200
    assert r2.status_code == 200
    assert "2" in r2.json()["message"]


def test_extract_playlist_success(auth_client, monkeypatch):
    monkeypatch.setattr("app.routes.playlists.get_cached_curriculum", lambda key: None)
    monkeypatch.setattr("app.routes.playlists.cache_curriculum", lambda key, val: None)
    monkeypatch.setattr(
        "app.routes.playlists.extract_playlist_info",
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
    monkeypatch.setattr("app.tasks.extract_video.extract_video_task", lambda vid, lid: None)

    resp = auth_client.post(
        "/api/playlists/extract",
        json={"youtube_url": "https://www.youtube.com/playlist?list=PLtest123"},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["title"] == "Demo Playlist"
    assert len(data["lessons"]) == 2
    assert data["lessons"][0]["phase"] == "Module 1: Basics"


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
