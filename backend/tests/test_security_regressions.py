"""Regression tests for security fixes (session revocation, one-time links, input bounds)."""

import pytest

from app.models.course import Course
from app.models.lesson import Lesson
from app.models.user import User
from app.services import auth_service
from tests.conftest import token_from_link

EMAIL = "victim@example.com"


@pytest.fixture(autouse=True)
def _isolated_rate_limits(memory_rate_limit):
    return memory_rate_limit


@pytest.fixture()
def revocation_store(monkeypatch):
    """In-memory stand-in for the Redis refresh-token revocation list."""
    used: set[str] = set()

    def consume(jti, ttl_days=30):
        if jti in used:
            return False
        used.add(jti)
        return True

    monkeypatch.setattr("app.routes.auth.consume_refresh_token", consume)
    return used


def _verified_user(db_session, password="old-password") -> User:
    user = User(
        email=EMAIL,
        password_hash=auth_service.hash_password(password),
        name="Victim",
        email_verified=True,
    )
    db_session.add(user)
    db_session.commit()
    return user


def _login(client, password):
    return client.post("/api/auth/login", json={"email": EMAIL, "password": password})


def _refresh(client, token):
    return client.post("/api/auth/refresh", json={"refresh_token": token})


# ── Password reset ends existing sessions ────────────────────────────────────


def test_password_reset_revokes_refresh_tokens_issued_before(
    client, db_session, outbox, revocation_store
):
    """A stolen refresh token must stop working once the owner resets the password."""
    _verified_user(db_session)
    stolen = _login(client, "old-password").json()["refresh_token"]

    client.post("/api/auth/forgot-password", json={"email": EMAIL})
    link = [link for kind, to, link in outbox if kind == "reset" and to == EMAIL][-1]
    reset = client.post(
        "/api/auth/reset-password",
        json={"token": token_from_link(link), "password": "brand-new-password"},
    )
    assert reset.status_code == 200

    assert _refresh(client, stolen).status_code == 401
    # The session the reset itself issued keeps working, and so does its rotation.
    fresh = _refresh(client, reset.json()["refresh_token"])
    assert fresh.status_code == 200
    assert _refresh(client, fresh.json()["refresh_token"]).status_code == 200


def test_refresh_token_without_password_binding_still_refreshes(
    client, test_user, revocation_store
):
    """Tokens minted before the binding existed keep working until they rotate."""
    legacy = auth_service.create_refresh_token({"sub": str(test_user.id)})
    resp = _refresh(client, legacy)
    assert resp.status_code == 200
    rotated = auth_service.verify_token(resp.json()["refresh_token"])
    assert rotated["pwh"] == auth_service.password_fingerprint(test_user.password_hash)


def test_password_reset_revokes_refresh_tokens_without_password_binding(
    client, db_session, outbox, revocation_store
):
    """A pre-binding token stolen before a reset must not refresh (and re-bind) after it."""
    user = _verified_user(db_session)
    stolen = auth_service.create_refresh_token({"sub": str(user.id)})

    client.post("/api/auth/forgot-password", json={"email": EMAIL})
    link = [link for kind, to, link in outbox if kind == "reset" and to == EMAIL][-1]
    reset = client.post(
        "/api/auth/reset-password",
        json={"token": token_from_link(link), "password": "brand-new-password"},
    )
    assert reset.status_code == 200

    assert _refresh(client, stolen).status_code == 401


def test_password_reset_fails_closed_without_redis(client, db_session, outbox, monkeypatch):
    """If the reset can't be recorded, the password isn't changed."""
    from app.services import redis_service

    def unavailable(user_id, ttl_days=30):
        raise redis_service.RedisUnavailableError("down")

    monkeypatch.setattr(redis_service, "mark_password_reset", unavailable)
    user = _verified_user(db_session)
    old_hash = user.password_hash

    client.post("/api/auth/forgot-password", json={"email": EMAIL})
    link = [link for kind, to, link in outbox if kind == "reset" and to == EMAIL][-1]
    reset = client.post(
        "/api/auth/reset-password",
        json={"token": token_from_link(link), "password": "brand-new-password"},
    )
    assert reset.status_code == 503
    db_session.refresh(user)
    assert user.password_hash == old_hash


# ── Email verification links are single use ──────────────────────────────────


def test_verify_email_link_cannot_be_replayed_to_log_in(client, outbox):
    client.post("/api/auth/signup", json={"email": EMAIL, "password": "password123"})
    link = [link for kind, to, link in outbox if kind == "verify" and to == EMAIL][-1]
    token = token_from_link(link)

    first = client.post("/api/auth/verify-email", json={"token": token})
    assert first.status_code == 200

    replay = client.post("/api/auth/verify-email", json={"token": token})
    assert replay.status_code == 400
    assert "access_token" not in replay.json()
    assert replay.json()["detail"]["code"] == "already_verified"


# ── Input bounds ─────────────────────────────────────────────────────────────


@pytest.mark.parametrize(
    "avatar_url",
    ["javascript:alert(1)", "data:image/svg+xml,<svg onload=alert(1)>", "//evil.example/x.png"],
)
def test_profile_avatar_url_must_be_http(auth_client, avatar_url):
    resp = auth_client.put("/api/users/profile", json={"avatar_url": avatar_url})
    assert resp.status_code == 422


def test_profile_avatar_url_length_is_bounded(auth_client):
    resp = auth_client.put(
        "/api/users/profile", json={"avatar_url": "https://example.com/" + "a" * 3000}
    )
    assert resp.status_code == 422


def test_profile_accepts_https_avatar_url(client, test_user):
    url = "https://lh3.googleusercontent.com/a/photo.png"
    token = auth_service.create_access_token({"sub": str(test_user.id)})
    resp = client.put(
        "/api/users/profile",
        json={"avatar_url": url},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 200
    assert resp.json()["avatar_url"] == url


def test_watch_time_rejects_values_beyond_integer_column(auth_client, db_session, test_user):
    """time_spent is a 32-bit INTEGER in Postgres; larger values must be a 422, not a 500."""
    course = Course(title="C", created_by=test_user.id)
    db_session.add(course)
    db_session.commit()
    lesson = Lesson(course_id=course.id, title="L", order_index=0)
    db_session.add(lesson)
    db_session.commit()

    resp = auth_client.post(
        "/api/progress/watch-time",
        json={"lesson_id": lesson.id, "time_spent": 2**31, "watched_percentage": 10},
    )
    assert resp.status_code == 422
