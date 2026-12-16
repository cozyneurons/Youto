"""Auth endpoint tests using shared test fixtures."""

from tests.conftest import token_from_link


def test_signup_success(client, outbox):
    resp = client.post(
        "/api/auth/signup",
        json={
            "email": "newuser@example.com",
            "password": "password123",
            "name": "Test User",
        },
    )
    assert resp.status_code == 202
    assert resp.json() == {"message": "Check your email to verify your account."}
    assert "access_token" not in resp.text
    assert [(kind, email) for kind, email, _ in outbox] == [("verify", "newuser@example.com")]


def test_signup_duplicate_email_looks_the_same(client, outbox):
    payload = {"email": "dup@example.com", "password": "password123"}
    first = client.post("/api/auth/signup", json=payload)
    second = client.post("/api/auth/signup", json=payload)
    assert first.status_code == second.status_code == 202
    assert first.json() == second.json()


def _signup_and_verify(client, outbox, email, password):
    assert (
        client.post("/api/auth/signup", json={"email": email, "password": password}).status_code
        == 202
    )
    link = [link for kind, to, link in outbox if kind == "verify" and to == email][-1]
    resp = client.post("/api/auth/verify-email", json={"token": token_from_link(link)})
    assert resp.status_code == 200


def test_login_success(client, outbox):
    _signup_and_verify(client, outbox, "login@example.com", "pass1234")
    resp = client.post(
        "/api/auth/login", json={"email": "login@example.com", "password": "pass1234"}
    )
    assert resp.status_code == 200
    assert "access_token" in resp.json()


def test_login_wrong_password(client, outbox):
    _signup_and_verify(client, outbox, "wp@example.com", "correct123")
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

import base64
import hashlib
import hmac
import json
from datetime import datetime, timedelta, timezone

import pytest
import jwt

from app.config import settings
from app.services.auth_service import create_access_token, create_refresh_token, verify_token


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


# ── JWT library compatibility (python-jose -> PyJWT) ─────────────────────────


def _b64url(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _hand_built_token(header: dict, payload: dict, key: str | None) -> str:
    """Build a compact JWS without any JWT library, like an independent issuer would."""
    signing_input = ".".join(
        _b64url(json.dumps(part, separators=(",", ":")).encode()) for part in (header, payload)
    )
    if key is None:
        return f"{signing_input}."
    digestmod = {"HS256": hashlib.sha256, "HS512": hashlib.sha512}[header["alg"]]
    sig = hmac.new(key.encode(), signing_input.encode(), digestmod).digest()
    return f"{signing_input}.{_b64url(sig)}"


def _claims(user_id: int) -> dict:
    exp = int((datetime.now(timezone.utc) + timedelta(minutes=5)).timestamp())
    return {"sub": str(user_id), "exp": exp, "type": "access"}


def test_standard_hs256_token_still_verifies(client, test_user):
    """Tokens issued before the library swap (HS256, int exp, str sub) keep working."""
    claims = _claims(test_user.id)
    token = _hand_built_token({"alg": "HS256", "typ": "JWT"}, claims, settings.SECRET_KEY)
    assert verify_token(token) == claims
    assert _me(client, token).status_code == 200


def test_alg_none_token_rejected(client, test_user):
    token = _hand_built_token({"alg": "none", "typ": "JWT"}, _claims(test_user.id), None)
    assert verify_token(token) is None
    assert _me(client, token).status_code == 401


def test_other_algorithm_rejected_even_with_right_key(client, test_user):
    token = _hand_built_token(
        {"alg": "HS512", "typ": "JWT"}, _claims(test_user.id), settings.SECRET_KEY
    )
    assert verify_token(token) is None
    assert _me(client, token).status_code == 401


def test_expired_token_rejected(test_user):
    claims = {**_claims(test_user.id), "exp": 1_000_000}
    token = _hand_built_token({"alg": "HS256", "typ": "JWT"}, claims, settings.SECRET_KEY)
    assert verify_token(token) is None


def test_missing_bearer_header_is_401(client):
    # FastAPI >= 0.12x answers a missing bearer with 401 (it used to be 403).
    resp = client.get("/api/auth/me")
    assert resp.status_code == 401
    assert resp.headers.get("www-authenticate") == "Bearer"


# ── Logout revokes the refresh token ─────────────────────────────────────────


@pytest.fixture()
def fake_revocation_store(monkeypatch):
    """In-memory stand-in for the Redis revocation list used by the auth routes."""
    revoked: set[str] = set()
    monkeypatch.setattr(
        "app.routes.auth.revoke_refresh_token", lambda jti, ttl_days=30: revoked.add(jti)
    )

    def consume(jti, ttl_days=30):
        if jti in revoked:
            return False
        revoked.add(jti)
        return True

    monkeypatch.setattr("app.routes.auth.consume_refresh_token", consume)
    return revoked


def test_logout_revokes_refresh_token(client, test_user, fake_revocation_store):
    refresh = create_refresh_token({"sub": str(test_user.id)})

    resp = client.post("/api/auth/logout", json={"refresh_token": refresh})
    assert resp.status_code == 200
    assert len(fake_revocation_store) == 1

    reuse = client.post("/api/auth/refresh", json={"refresh_token": refresh})
    assert reuse.status_code == 401


def test_logout_works_without_access_token(client, test_user, fake_revocation_store):
    """An expired access token must not stop the user from revoking their session."""
    refresh = create_refresh_token({"sub": str(test_user.id)})
    resp = client.post("/api/auth/logout", json={"refresh_token": refresh})
    assert resp.status_code == 200


@pytest.mark.parametrize("body", [None, {}, {"refresh_token": "not-a-jwt"}])
def test_logout_without_usable_refresh_token_is_noop(client, fake_revocation_store, body):
    resp = client.post("/api/auth/logout", json=body)
    assert resp.status_code == 200
    assert fake_revocation_store == set()


def test_logout_ignores_access_token_in_body(client, test_user, fake_revocation_store):
    access = create_access_token({"sub": str(test_user.id)})
    assert client.post("/api/auth/logout", json={"refresh_token": access}).status_code == 200
    assert fake_revocation_store == set()


def test_logout_reports_503_when_revocation_store_down(client, test_user, monkeypatch):
    from app.services.redis_service import RedisUnavailableError

    def boom(jti, ttl_days=30):
        raise RedisUnavailableError("down")

    monkeypatch.setattr("app.routes.auth.revoke_refresh_token", boom)
    refresh = create_refresh_token({"sub": str(test_user.id)})
    assert client.post("/api/auth/logout", json={"refresh_token": refresh}).status_code == 503


def test_refresh_token_is_single_use(client, test_user, fake_revocation_store):
    refresh = create_refresh_token({"sub": str(test_user.id)})
    first = client.post("/api/auth/refresh", json={"refresh_token": refresh})
    assert first.status_code == 200
    assert first.json()["refresh_token"] != refresh
    second = client.post("/api/auth/refresh", json={"refresh_token": refresh})
    assert second.status_code == 401


def test_consume_refresh_token_uses_atomic_set_nx(monkeypatch):
    from app.services import redis_service

    calls = []

    class FakeRedis:
        def __init__(self):
            self.keys = set()

        def set(self, key, value, nx=False, ex=None):
            calls.append((key, nx, ex))
            if nx and key in self.keys:
                return None
            self.keys.add(key)
            return True

    monkeypatch.setattr(redis_service, "_redis", FakeRedis())
    assert redis_service.consume_refresh_token("abc", ttl_days=1) is True
    assert redis_service.consume_refresh_token("abc", ttl_days=1) is False
    assert calls[0] == ("revoked_token:abc", True, 86400)


def test_refresh_with_non_numeric_subject_is_401(client, fake_revocation_store):
    token = create_refresh_token({"sub": "abc"})
    assert client.post("/api/auth/refresh", json={"refresh_token": token}).status_code == 401
