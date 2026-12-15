"""Auth endpoint tests using shared test fixtures."""


def test_signup_success(client):
    resp = client.post(
        "/api/auth/signup",
        json={
            "email": "newuser@example.com",
            "password": "password123",
            "name": "Test User",
        },
    )
    assert resp.status_code == 200
    data = resp.json()
    assert "access_token" in data
    assert data["user"]["email"] == "newuser@example.com"


def test_signup_duplicate_email(client):
    payload = {"email": "dup@example.com", "password": "password123"}
    first = client.post("/api/auth/signup", json=payload)
    assert first.status_code == 200
    resp = client.post("/api/auth/signup", json=payload)
    assert resp.status_code == 400


def test_login_success(client):
    signup_resp = client.post(
        "/api/auth/signup", json={"email": "login@example.com", "password": "pass1234"}
    )
    assert signup_resp.status_code == 200
    resp = client.post(
        "/api/auth/login", json={"email": "login@example.com", "password": "pass1234"}
    )
    assert resp.status_code == 200
    assert "access_token" in resp.json()


def test_login_wrong_password(client):
    signup_resp = client.post(
        "/api/auth/signup", json={"email": "wp@example.com", "password": "correct123"}
    )
    assert signup_resp.status_code == 200
    resp = client.post("/api/auth/login", json={"email": "wp@example.com", "password": "wrong999"})
    assert resp.status_code == 401


def test_password_helpers_handle_malformed_and_long_inputs():
    from app.services.auth_service import hash_password, verify_password

    long_pw = "a" * 100
    hashed = hash_password(long_pw)
    assert hashed.startswith("$2")
    assert verify_password(long_pw, hashed) is True
    assert verify_password("wrong", hashed) is False
    assert verify_password("any", "not-a-valid-hash") is False
    assert verify_password("", hashed) is False


# ── Token type enforcement on protected routes ──────────────────────────────

from datetime import datetime, timedelta, timezone

import pytest
from jose import jwt

from app.config import settings
from app.services.auth_service import create_access_token, create_refresh_token


def _me(client, token):
    return client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})


def test_access_token_authenticates(client, test_user):
    resp = _me(client, create_access_token({"sub": str(test_user.id)}))
    assert resp.status_code == 200
    assert resp.json()["email"] == test_user.email


def test_refresh_token_rejected_on_protected_route(client, test_user):
    resp = _me(client, create_refresh_token({"sub": str(test_user.id)}))
    assert resp.status_code == 401


def test_ws_ticket_rejected_on_protected_route(client, test_user):
    resp = client.post(
        "/api/ws/ticket",
        headers={"Authorization": f"Bearer {create_access_token({'sub': str(test_user.id)})}"},
    )
    assert resp.status_code == 200
    assert _me(client, resp.json()["ticket"]).status_code == 401


@pytest.mark.parametrize(
    "claims", [{"sub": "1"}, {"sub": "abc", "type": "access"}, {"type": "access"}]
)
def test_malformed_tokens_rejected(client, test_user, claims):
    payload = {**claims, "exp": datetime.now(timezone.utc) + timedelta(minutes=5)}
    token = jwt.encode(payload, settings.SECRET_KEY, algorithm=settings.ALGORITHM)
    assert _me(client, token).status_code == 401
