"""Signup input bounds, signup rate limit and constant-work login (SEC-4, SEC-8)."""

from collections import Counter

import bcrypt
import pytest

from app.models.user import User
from app.services import auth_service, rate_limit


@pytest.fixture()
def checkpw_calls(monkeypatch):
    calls = []
    real = bcrypt.checkpw

    def spy(password, hashed):
        calls.append(hashed)
        return real(password, hashed)

    monkeypatch.setattr(auth_service.bcrypt, "checkpw", spy)
    return calls


def test_signup_rejects_short_password(client):
    resp = client.post("/api/auth/signup", json={"email": "a@example.com", "password": "short"})
    assert resp.status_code == 422


def test_signup_rejects_overlong_password(client):
    resp = client.post("/api/auth/signup", json={"email": "a@example.com", "password": "x" * 129})
    assert resp.status_code == 422


def test_signup_rejects_overlong_name(client):
    resp = client.post(
        "/api/auth/signup",
        json={"email": "a@example.com", "password": "password123", "name": "n" * 101},
    )
    assert resp.status_code == 422


def test_login_still_accepts_existing_short_password(client, db_session):
    db_session.add(
        User(
            email="old@example.com",
            password_hash=auth_service.hash_password("abc"),
            email_verified=True,
        )
    )
    db_session.commit()
    resp = client.post("/api/auth/login", json={"email": "old@example.com", "password": "abc"})
    assert resp.status_code == 200


def test_profile_rejects_overlong_name(auth_client):
    assert auth_client.put("/api/users/profile", json={"name": "n" * 101}).status_code == 422


def test_login_unknown_email_runs_bcrypt_once(client, checkpw_calls):
    resp = client.post("/api/auth/login", json={"email": "nobody@example.com", "password": "pw"})
    assert resp.status_code == 401
    assert len(checkpw_calls) == 1


def test_login_wrong_password_runs_bcrypt_once(client, db_session, checkpw_calls):
    db_session.add(
        User(email="real@example.com", password_hash=auth_service.hash_password("correct-horse"))
    )
    db_session.commit()
    resp = client.post("/api/auth/login", json={"email": "real@example.com", "password": "nope"})
    assert resp.status_code == 401
    assert len(checkpw_calls) == 1


def test_login_with_malformed_stored_hash_runs_bcrypt(client, test_user, checkpw_calls):
    # test_user has a non-bcrypt placeholder hash.
    resp = client.post("/api/auth/login", json={"email": test_user.email, "password": "anything"})
    assert resp.status_code == 401
    assert checkpw_calls  # the dummy check still ran


def test_login_empty_password_runs_bcrypt(client, checkpw_calls):
    resp = client.post("/api/auth/login", json={"email": "nobody@example.com", "password": ""})
    assert resp.status_code == 401
    assert len(checkpw_calls) == 1


def test_signup_is_limited_per_email(client, monkeypatch, outbox):
    hits: Counter = Counter()

    def fake_incr(key, window_seconds):
        hits[key] += 1
        return hits[key]

    monkeypatch.setattr(rate_limit, "_incr_window", fake_incr)
    monkeypatch.setattr(rate_limit, "SIGNUP", rate_limit.Limit("signup", 2, 3600))

    body = {"email": "Spam@Example.com", "password": "password123"}
    assert client.post("/api/auth/signup", json=body).status_code == 202
    assert client.post("/api/auth/signup", json=body).status_code == 202  # same answer again
    resp = client.post("/api/auth/signup", json={**body, "email": "spam@example.com"})
    assert resp.status_code == 429
    other = {"email": "other@example.com", "password": "password123"}
    assert client.post("/api/auth/signup", json=other).status_code == 202
