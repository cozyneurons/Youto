"""Rate limits on expensive or brute-forceable endpoints."""

from collections import Counter

import pytest

from app.models.course import Course
from app.models.lesson import Lesson
from app.services import rate_limit


@pytest.fixture()
def counter(monkeypatch):
    """In-memory replacement for the Redis INCR window."""
    hits: Counter = Counter()

    def fake_incr(key, window_seconds):
        hits[key] += 1
        return hits[key]

    monkeypatch.setattr(rate_limit, "_incr_window", fake_incr)
    return hits


@pytest.fixture()
def tight_limits(monkeypatch):
    for name in ("LOGIN", "GENERATE_SUMMARY", "RECOMMENDATIONS", "PLAYLIST_EXTRACT"):
        current = getattr(rate_limit, name)
        monkeypatch.setattr(
            rate_limit, name, rate_limit.Limit(current.bucket, 2, current.window_seconds)
        )


def test_enforce_allows_up_to_limit_then_429(counter):
    limit = rate_limit.Limit("t", max_hits=2, window_seconds=60)
    rate_limit.enforce(limit, "u1")
    rate_limit.enforce(limit, "u1")
    with pytest.raises(Exception) as exc:
        rate_limit.enforce(limit, "u1")
    assert exc.value.status_code == 429
    assert 1 <= int(exc.value.headers["Retry-After"]) <= 60
    # Other identities have their own budget.
    rate_limit.enforce(limit, "u2")


def test_enforce_fails_open_without_redis(monkeypatch):
    monkeypatch.setattr(rate_limit, "_incr_window", lambda key, window: None)
    limit = rate_limit.Limit("t", max_hits=1, window_seconds=60)
    for _ in range(5):
        rate_limit.enforce(limit, "u1")


def test_login_is_limited_per_email(client, counter, tight_limits):
    body = {"email": "Someone@Example.com", "password": "wrong"}
    assert client.post("/api/auth/login", json=body).status_code == 401
    lower = {**body, "email": "someone@example.com"}
    assert client.post("/api/auth/login", json=lower).status_code == 401
    resp = client.post("/api/auth/login", json=body)
    assert resp.status_code == 429
    assert "Retry-After" in resp.headers
    other = {"email": "other@example.com", "password": "wrong"}
    assert client.post("/api/auth/login", json=other).status_code == 401


def test_generate_summary_is_limited_per_user(
    auth_client, db_session, test_user, counter, tight_limits, monkeypatch
):
    calls = []
    monkeypatch.setattr(
        "app.services.llm_service.generate_summary",
        lambda *a, **k: calls.append(1) or "summary",
    )
    course = Course(title="Mine", created_by=test_user.id)
    db_session.add(course)
    db_session.commit()
    lesson = Lesson(
        course_id=course.id,
        title="Lesson",
        order_index=0,
        transcript="A transcript long enough to summarize. " * 10,
        duration=60,
    )
    db_session.add(lesson)
    db_session.commit()

    path = f"/api/lessons/{lesson.id}/generate-summary"
    assert auth_client.post(path).status_code == 200
    assert auth_client.post(path).status_code == 200
    assert auth_client.post(path).status_code == 429
    assert len(calls) == 2, "the LLM must not be called once the limit is hit"


def test_recommendations_cache_hits_are_not_limited(
    auth_client, counter, tight_limits, monkeypatch
):
    monkeypatch.setattr(
        "app.routes.recommendations.get_cached_curriculum", lambda key: {"playlist": "x"}
    )
    for _ in range(5):
        assert auth_client.get("/api/recommendations/?topic=python").status_code == 200
    assert sum(counter.values()) == 0


def test_recommendations_misses_are_limited(auth_client, counter, tight_limits, monkeypatch):
    calls = []
    monkeypatch.setattr("app.routes.recommendations.get_cached_curriculum", lambda key: None)
    monkeypatch.setattr("app.routes.recommendations.cache_curriculum", lambda *a, **k: None)
    monkeypatch.setattr(
        "app.routes.recommendations.get_recommendation",
        lambda topic, level: calls.append(1) or {"playlist": topic},
    )
    for _ in range(2):
        assert auth_client.get("/api/recommendations/?topic=python").status_code == 200
    assert auth_client.get("/api/recommendations/?topic=rust").status_code == 429
    assert len(calls) == 2


class _FakePipeline:
    def __init__(self, store):
        self.store, self.ops = store, []

    def incr(self, key):
        self.ops.append(("incr", key))

    def expire(self, key, ttl):
        self.ops.append(("expire", key, ttl))

    def execute(self):
        results = []
        for op in self.ops:
            if op[0] == "incr":
                self.store[op[1]] = self.store.get(op[1], 0) + 1
                results.append(self.store[op[1]])
            else:
                results.append(True)
        return results


class _FakeRedis:
    def __init__(self):
        self.store = {}

    def pipeline(self):
        return _FakePipeline(self.store)


@pytest.mark.real_rate_limit
def test_incr_window_uses_redis_pipeline(monkeypatch):
    fake = _FakeRedis()
    monkeypatch.setattr("app.services.redis_service.get_client", lambda: fake)
    assert rate_limit._incr_window("k", 60) == 1
    assert rate_limit._incr_window("k", 60) == 2


@pytest.mark.real_rate_limit
def test_incr_window_fails_open_on_redis_error(monkeypatch):
    class Broken:
        def pipeline(self):
            raise ConnectionError("down")

    monkeypatch.setattr("app.services.redis_service.get_client", lambda: Broken())
    assert rate_limit._incr_window("k", 60) is None
