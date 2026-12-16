"""Google OAuth must fail closed unless Google confirms the token is ours."""

import httpx
import pytest

from app.config import settings
from app.models.user import User
from app.services import google_oauth_service

CLIENT_ID = "our-client.apps.googleusercontent.com"
EMAIL = "learner@example.com"


def _install(monkeypatch, tokeninfo, userinfo=None):
    """Route the service's HTTP calls to canned responses and record them."""
    calls = []
    userinfo = userinfo or httpx.Response(200, json={"email": EMAIL, "name": "Learner"})

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(request.url.path)
        if "tokeninfo" in str(request.url):
            if isinstance(tokeninfo, Exception):
                raise tokeninfo
            return tokeninfo
        return userinfo

    monkeypatch.setattr(settings, "GOOGLE_CLIENT_ID", CLIENT_ID)
    monkeypatch.setattr(
        google_oauth_service,
        "_client",
        lambda: httpx.Client(transport=httpx.MockTransport(handler)),
    )
    monkeypatch.setattr("app.services.account_service.send_welcome_email", lambda *a, **k: None)
    return calls


def _good_tokeninfo(**overrides):
    body = {"aud": CLIENT_ID, "email": EMAIL, "email_verified": "true"}
    body.update(overrides)
    return httpx.Response(200, json=body)


def _login(client):
    return client.post("/api/auth/google-oauth", json={"id_token": "google-access-token"})


@pytest.mark.parametrize("status", [500, 502, 503])
def test_tokeninfo_server_error_fails_closed(client, db_session, monkeypatch, status):
    calls = _install(monkeypatch, httpx.Response(status))
    resp = _login(client)
    assert resp.status_code == 503
    assert all("userinfo" not in c for c in calls), "must not fall through to userinfo"
    assert db_session.query(User).count() == 0


def test_tokeninfo_network_error_fails_closed(client, db_session, monkeypatch):
    _install(monkeypatch, httpx.ConnectError("boom"))
    assert _login(client).status_code == 503
    assert db_session.query(User).count() == 0


@pytest.mark.parametrize("status", [400, 401, 404])
def test_tokeninfo_client_error_rejected(client, monkeypatch, status):
    _install(monkeypatch, httpx.Response(status))
    assert _login(client).status_code == 401


def test_audience_mismatch_rejected(client, db_session, monkeypatch):
    _install(monkeypatch, _good_tokeninfo(aud="someone-elses-client"))
    resp = _login(client)
    assert resp.status_code == 401
    assert db_session.query(User).count() == 0


def test_unverified_email_rejected(client, monkeypatch):
    _install(monkeypatch, _good_tokeninfo(email_verified="false"))
    assert _login(client).status_code == 401


def test_userinfo_email_must_match_tokeninfo(client, db_session, monkeypatch):
    _install(
        monkeypatch,
        _good_tokeninfo(),
        userinfo=httpx.Response(200, json={"email": "victim@example.com"}),
    )
    assert _login(client).status_code == 401
    assert db_session.query(User).count() == 0


def test_valid_token_signs_up_user(client, db_session, monkeypatch):
    _install(monkeypatch, _good_tokeninfo())
    resp = _login(client)
    assert resp.status_code == 200
    body = resp.json()
    assert body["user"]["email"] == EMAIL
    assert body["access_token"] and body["refresh_token"]
    assert db_session.query(User).filter(User.email == EMAIL).count() == 1


def test_missing_client_id_returns_503(client, monkeypatch):
    _install(monkeypatch, _good_tokeninfo())
    monkeypatch.setattr(settings, "GOOGLE_CLIENT_ID", "")
    assert _login(client).status_code == 503
