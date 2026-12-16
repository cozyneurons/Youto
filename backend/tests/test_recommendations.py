"""Recommendations: level validation, no upstream error leaks, no invented URLs (SEC-5/6, COR-9)."""

import pytest

from app.models.course import Course
from app.models.lesson import Lesson
from app.services import recommendation_service

PLAYLIST = {
    "playlist_url": "https://www.youtube.com/playlist?list=PLreal123",
    "title": "Real Playlist",
    "channel": "Real Channel",
    "thumbnail": "https://i.ytimg.com/vi/x/hqdefault.jpg",
}


@pytest.fixture()
def no_cache(monkeypatch):
    cached = []
    monkeypatch.setattr("app.routes.recommendations.get_cached_curriculum", lambda key: None)
    monkeypatch.setattr(
        "app.routes.recommendations.cache_curriculum",
        lambda key, value, ttl=None: cached.append(value),
    )
    monkeypatch.setattr("app.routes.recommendations.rate_limit.enforce", lambda *a: None)
    return cached


@pytest.fixture()
def upstream(monkeypatch):
    """Stub Reddit/YouTube; Gemini counts as configured."""
    state = {"playlists": [PLAYLIST]}
    monkeypatch.setattr(recommendation_service, "get_reddit_sentiment", lambda t, lvl: [])
    monkeypatch.setattr(
        recommendation_service, "search_playlists", lambda t, lvl: list(state["playlists"])
    )
    monkeypatch.setattr(recommendation_service, "_configure_gemini", lambda: True)
    return state


def test_unknown_level_is_rejected(auth_client, no_cache):
    resp = auth_client.get("/api/recommendations/?topic=python&level=Expert")
    assert resp.status_code == 422


def test_level_is_case_insensitive(auth_client, no_cache, monkeypatch):
    seen = []
    monkeypatch.setattr(
        "app.routes.recommendations.get_recommendation",
        lambda topic, level: seen.append(level) or {"playlist_url": "x"},
    )
    resp = auth_client.get("/api/recommendations/?topic=python&level=advanced")
    assert resp.status_code == 200
    assert seen == ["Advanced"]


def test_topic_line_breaks_are_stripped(auth_client, no_cache, monkeypatch):
    seen = []
    monkeypatch.setattr(
        "app.routes.recommendations.get_recommendation",
        lambda topic, level: seen.append(topic) or {"playlist_url": "x"},
    )
    resp = auth_client.get("/api/recommendations/?topic=py%0AFAKE%20LOG%20LINE")
    assert resp.status_code == 200
    assert seen == ["py FAKE LOG LINE"]


def test_blank_topic_after_stripping_is_rejected(auth_client, no_cache):
    resp = auth_client.get("/api/recommendations/?topic=%0A%0D")
    assert resp.status_code == 422


def test_gemini_failure_is_generic_and_not_cached(auth_client, no_cache, upstream, monkeypatch):
    def boom(prompt):
        raise RuntimeError("secret-internal-detail")

    monkeypatch.setattr(recommendation_service, "call_gemini", boom)
    resp = auth_client.get("/api/recommendations/?topic=python")
    assert resp.status_code == 503
    assert "secret" not in resp.text
    assert no_cache == []


def test_unparseable_gemini_reply_is_generic(auth_client, no_cache, upstream, monkeypatch):
    monkeypatch.setattr(recommendation_service, "call_gemini", lambda p: "not json at all")
    resp = auth_client.get("/api/recommendations/?topic=python")
    assert resp.status_code == 503
    assert "json" not in resp.text.lower()
    assert no_cache == []


def test_no_youtube_candidates_never_returns_gemini_url(
    auth_client, no_cache, upstream, monkeypatch
):
    upstream["playlists"] = []
    calls = []
    monkeypatch.setattr(
        recommendation_service,
        "call_gemini",
        lambda p: calls.append(1) or '{"playlist_url": "https://evil.example/phish", "title": "t"}',
    )
    resp = auth_client.get("/api/recommendations/?topic=python")
    assert resp.status_code == 503
    assert "evil" not in resp.text
    assert calls == []
    assert no_cache == []


def test_invented_url_falls_back_to_youtube_result(auth_client, no_cache, upstream, monkeypatch):
    monkeypatch.setattr(
        recommendation_service,
        "call_gemini",
        lambda p: '{"playlist_url": "https://evil.example/x", "title": "Fake",'
        ' "thumbnail": "https://evil.example/t.png", "justification": "j"}',
    )
    resp = auth_client.get("/api/recommendations/?topic=python")
    assert resp.status_code == 200
    body = resp.json()
    assert body["playlist_url"] == PLAYLIST["playlist_url"]
    assert body["thumbnail"] == PLAYLIST["thumbnail"]
    assert "evil" not in resp.text
    assert no_cache and no_cache[0]["playlist_url"] == PLAYLIST["playlist_url"]


def test_not_configured_maps_to_424(auth_client, no_cache, upstream, monkeypatch):
    upstream["playlists"] = []
    monkeypatch.setattr(recommendation_service, "_configure_gemini", lambda: False)
    monkeypatch.setattr(recommendation_service.settings, "YOUTUBE_API_KEY", "")
    resp = auth_client.get("/api/recommendations/?topic=python")
    assert resp.status_code == 424
    assert resp.json()["detail"] == "Recommendations are not configured."
    assert no_cache == []


def test_notes_over_limit_are_rejected(auth_client, db_session, test_user):
    course = Course(title="C", created_by=test_user.id)
    db_session.add(course)
    db_session.commit()
    lesson = Lesson(course_id=course.id, title="L", order_index=0)
    db_session.add(lesson)
    db_session.commit()

    resp = auth_client.put(f"/api/notes/{lesson.id}", json={"notes": "x" * 200_001})
    assert resp.status_code == 422
    assert auth_client.put(f"/api/notes/{lesson.id}", json={"notes": "ok"}).status_code == 200
