"""Email/password auth with verification, password reset and the Google takeover rule."""

from datetime import datetime, timedelta, timezone

import jwt
import pytest

from app.config import settings
from app.models.user import User
from app.services import auth_service, email_service
from app.services.google_oauth_service import GoogleProfile
from tests.conftest import token_from_link

EMAIL = "owner@example.com"
INVALID_TOKEN = {"code": "invalid_token", "message": "This link is invalid or has expired."}


@pytest.fixture(autouse=True)
def _isolated_rate_limits(memory_rate_limit):
    return memory_rate_limit


def _signup(client, email=EMAIL, password="password123", name=None):
    body = {"email": email, "password": password}
    if name:
        body["name"] = name
    return client.post("/api/auth/signup", json=body)


def _login(client, email=EMAIL, password="password123"):
    return client.post("/api/auth/login", json={"email": email, "password": password})


def _last_link(outbox, kind, email=EMAIL):
    links = [link for k, to, link in outbox if k == kind and to == email]
    assert links, f"no {kind} email to {email}"
    return links[-1]


def _verify(client, token):
    return client.post("/api/auth/verify-email", json={"token": token})


def _user(db_session, email=EMAIL) -> User:
    db_session.expire_all()
    return db_session.query(User).filter(User.email == email).one()


def _verified_user(db_session, email=EMAIL, password="password123") -> User:
    user = User(
        email=email,
        password_hash=auth_service.hash_password(password),
        name="Owner",
        email_verified=True,
    )
    db_session.add(user)
    db_session.commit()
    return user


def _me(client, token):
    return client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})


@pytest.fixture()
def google_login(client, monkeypatch):
    """POST /google-oauth as the Google user owning ``email``."""
    monkeypatch.setattr(settings, "GOOGLE_CLIENT_ID", "client-id")

    def login(email=EMAIL):
        monkeypatch.setattr(
            "app.routes.auth.verify_google_access_token",
            lambda token: GoogleProfile(email=email, name="Google Name", picture=None),
        )
        return client.post("/api/auth/google-oauth", json={"id_token": "t"})

    return login


# ── Signup ───────────────────────────────────────────────────────────────────


def test_signup_creates_unverified_user_and_emails_link(client, db_session, outbox, monkeypatch):
    monkeypatch.setattr(settings, "FRONTEND_URL", "https://youto.app/")
    resp = _signup(client, name="Owner")
    assert resp.status_code == 202
    assert resp.json() == {"message": "Check your email to verify your account."}

    user = _user(db_session)
    assert user.email_verified is False
    assert user.is_guest is False
    assert user.name == "Owner"
    assert user.stats is not None
    link = _last_link(outbox, "verify")
    assert link.startswith("https://youto.app/verify-email?token=")


def test_unverified_login_is_403_with_code(client, outbox):
    _signup(client)
    resp = _login(client)
    assert resp.status_code == 403
    assert resp.json()["detail"] == {
        "code": "email_not_verified",
        "message": "Please verify your email first. We can resend the link.",
    }


def test_unverified_login_with_wrong_password_is_plain_401(client, outbox):
    _signup(client)
    resp = _login(client, password="wrong-password")
    assert resp.status_code == 401
    assert "verify" not in resp.text


def test_signup_does_not_reveal_existing_accounts(client, db_session, outbox):
    _verified_user(db_session, email="taken@example.com")
    new = _signup(client, email="fresh@example.com")
    taken = _signup(client, email="taken@example.com")
    assert new.status_code == taken.status_code == 202
    assert new.json() == taken.json()


def test_signup_for_verified_account_changes_nothing(client, db_session, outbox):
    original_hash = _verified_user(db_session).password_hash
    resp = _signup(client, password="attacker-password", name="Mallory")
    assert resp.status_code == 202

    user = _user(db_session)
    assert user.password_hash == original_hash
    assert user.name == "Owner"
    assert _login(client, password="attacker-password").status_code == 401
    assert _login(client).status_code == 200
    assert [(k, to) for k, to, _ in outbox] == [("exists", EMAIL)]
    assert outbox[0][2].endswith("/login")


def test_signup_again_while_unverified_replaces_password_and_old_link(client, db_session, outbox):
    _signup(client, password="first-password")
    first_link = _last_link(outbox, "verify")
    _signup(client, password="second-password", name="Second")
    second_link = _last_link(outbox, "verify")

    assert _verify(client, token_from_link(first_link)).status_code == 400
    assert _verify(client, token_from_link(second_link)).status_code == 200
    assert _user(db_session).name == "Second"
    assert _login(client, password="first-password").status_code == 401
    assert _login(client, password="second-password").status_code == 200


# ── Verify email ─────────────────────────────────────────────────────────────


def test_verify_email_logs_in_once(client, db_session, outbox):
    _signup(client)
    token = token_from_link(_last_link(outbox, "verify"))

    resp = _verify(client, token)
    assert resp.status_code == 200
    body = resp.json()
    assert body["user"]["email"] == EMAIL
    assert body["user"]["is_guest"] is False
    assert _me(client, body["access_token"]).status_code == 200
    assert _user(db_session).email_verified is True
    assert _login(client).status_code == 200

    # Single use: a replayed link must not log anyone in again.
    again = _verify(client, token)
    assert again.status_code == 400
    assert again.json()["detail"]["code"] == "already_verified"
    assert [k for k, _, _ in outbox].count("welcome") == 1


@pytest.mark.parametrize("token", ["", "not-a-jwt", "a.b.c"])
def test_verify_email_rejects_garbage(client, token):
    resp = _verify(client, token)
    assert resp.status_code in (400, 422)
    if resp.status_code == 400:
        assert resp.json()["detail"] == INVALID_TOKEN


def test_verify_email_rejects_expired_token(client, db_session, outbox):
    _signup(client)
    user = _user(db_session)
    expired = jwt.encode(
        {
            "sub": str(user.id),
            "type": "email_verify",
            "pwh": auth_service.password_fingerprint(user.password_hash),
            "exp": datetime.now(timezone.utc) - timedelta(seconds=1),
        },
        settings.SECRET_KEY,
        algorithm=settings.ALGORITHM,
    )
    resp = _verify(client, expired)
    assert resp.status_code == 400
    assert resp.json()["detail"] == INVALID_TOKEN
    assert _user(db_session).email_verified is False


def test_verify_email_rejects_wrong_token_types(client, db_session, outbox):
    _signup(client)
    user = _user(db_session)
    wrong = [
        auth_service.create_access_token({"sub": str(user.id)}),
        auth_service.create_refresh_token({"sub": str(user.id)}),
        auth_service.create_ws_ticket(user.id),
        auth_service.create_password_reset_token(user.id, user.password_hash),
    ]
    for token in wrong:
        resp = _verify(client, token)
        assert resp.status_code == 400
        assert resp.json()["detail"] == INVALID_TOKEN
    assert _user(db_session).email_verified is False


def test_account_link_tokens_cannot_authenticate(client, db_session, outbox, monkeypatch):
    user = _verified_user(db_session)
    verify = auth_service.create_email_verify_token(user.id, user.password_hash)
    reset = auth_service.create_password_reset_token(user.id, user.password_hash)
    monkeypatch.setattr("app.routes.auth.consume_refresh_token", lambda jti, ttl_days=30: True)
    for token in (verify, reset):
        assert _me(client, token).status_code == 401
        assert client.post("/api/auth/refresh", json={"refresh_token": token}).status_code == 401


def test_verify_token_with_unknown_user_is_invalid(client):
    token = auth_service.create_email_verify_token(999, "whatever")
    assert _verify(client, token).status_code == 400


# ── Resend verification ──────────────────────────────────────────────────────


def test_resend_verification_only_for_unverified_accounts(client, db_session, outbox):
    _signup(client, email="pending@example.com")
    _verified_user(db_session, email="done@example.com")
    outbox.clear()

    responses = [
        client.post("/api/auth/resend-verification", json={"email": email})
        for email in ("pending@example.com", "done@example.com", "nobody@example.com")
    ]
    assert {r.status_code for r in responses} == {202}
    assert len({r.text for r in responses}) == 1
    assert [(k, to) for k, to, _ in outbox] == [("verify", "pending@example.com")]
    token = token_from_link(outbox[0][2])
    assert _verify(client, token).status_code == 200


def test_resend_verification_is_rate_limited_per_email(client, outbox):
    _signup(client)
    codes = [
        client.post("/api/auth/resend-verification", json={"email": EMAIL}).status_code
        for _ in range(4)
    ]
    assert codes == [202, 202, 202, 429]
    other = client.post("/api/auth/resend-verification", json={"email": "x@example.com"})
    assert other.status_code == 202


# ── Forgot / reset password ──────────────────────────────────────────────────


def test_forgot_password_does_not_reveal_accounts(client, db_session, outbox):
    _verified_user(db_session)
    known = client.post("/api/auth/forgot-password", json={"email": EMAIL})
    unknown = client.post("/api/auth/forgot-password", json={"email": "nobody@example.com"})
    assert known.status_code == unknown.status_code == 202
    assert known.json() == unknown.json()
    assert [(k, to) for k, to, _ in outbox] == [("reset", EMAIL)]
    assert "/reset-password?token=" in outbox[0][2]


def test_forgot_password_is_rate_limited_per_email(client, outbox):
    codes = [
        client.post("/api/auth/forgot-password", json={"email": EMAIL}).status_code
        for _ in range(4)
    ]
    assert codes == [202, 202, 202, 429]


def test_reset_password_logs_in_and_link_is_single_use(client, db_session, outbox):
    _verified_user(db_session, password="old-password")
    client.post("/api/auth/forgot-password", json={"email": EMAIL})
    token = token_from_link(_last_link(outbox, "reset"))

    resp = client.post(
        "/api/auth/reset-password", json={"token": token, "password": "brand-new-password"}
    )
    assert resp.status_code == 200
    assert _me(client, resp.json()["access_token"]).status_code == 200
    assert _login(client, password="old-password").status_code == 401
    assert _login(client, password="brand-new-password").status_code == 200

    reuse = client.post(
        "/api/auth/reset-password", json={"token": token, "password": "attacker-password"}
    )
    assert reuse.status_code == 400
    assert reuse.json()["detail"] == INVALID_TOKEN
    assert _login(client, password="brand-new-password").status_code == 200


def test_reset_password_verifies_email_and_kills_old_verify_link(client, db_session, outbox):
    _signup(client, password="first-password")
    verify_token = token_from_link(_last_link(outbox, "verify"))
    client.post("/api/auth/forgot-password", json={"email": EMAIL})
    reset_token = token_from_link(_last_link(outbox, "reset"))

    resp = client.post(
        "/api/auth/reset-password", json={"token": reset_token, "password": "second-password"}
    )
    assert resp.status_code == 200
    assert _user(db_session).email_verified is True
    assert _verify(client, verify_token).status_code == 400
    assert _login(client, password="second-password").status_code == 200


def test_reset_password_rejects_other_token_types(client, db_session):
    user = _verified_user(db_session)
    for token in (
        auth_service.create_email_verify_token(user.id, user.password_hash),
        auth_service.create_access_token({"sub": str(user.id)}),
    ):
        resp = client.post(
            "/api/auth/reset-password", json={"token": token, "password": "new-password-1"}
        )
        assert resp.status_code == 400
    assert _login(client).status_code == 200


def test_reset_password_link_dies_after_password_change(client, db_session):
    user = _verified_user(db_session)
    token = auth_service.create_password_reset_token(user.id, user.password_hash)
    user.password_hash = auth_service.hash_password("changed-elsewhere")
    db_session.commit()
    resp = client.post("/api/auth/reset-password", json={"token": token, "password": "new-pass-1"})
    assert resp.status_code == 400


def test_reset_password_validates_new_password(client, db_session):
    user = _verified_user(db_session)
    token = auth_service.create_password_reset_token(user.id, user.password_hash)
    for password in ("short", "x" * 129):
        resp = client.post("/api/auth/reset-password", json={"token": token, "password": password})
        assert resp.status_code == 422


def test_reset_password_token_expires_after_30_minutes(db_session):
    user = _verified_user(db_session)
    token = auth_service.create_password_reset_token(user.id, user.password_hash)
    claims = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
    lifetime = claims["exp"] - datetime.now(timezone.utc).timestamp()
    assert 29 * 60 < lifetime <= 30 * 60
    assert claims["type"] == "password_reset"
    assert claims["pwh"] == auth_service.password_fingerprint(user.password_hash)
    assert len(claims["pwh"]) == 16


# ── Google sign-in and pre-account takeover ──────────────────────────────────


def test_google_takes_over_unverified_account_and_kills_attacker_password(
    client, db_session, outbox, google_login
):
    _signup(client, password="attacker-password")
    attacker_link = _last_link(outbox, "verify")

    resp = google_login()
    assert resp.status_code == 200
    user = _user(db_session)
    assert resp.json()["user"]["id"] == user.id
    assert user.email_verified is True
    assert _login(client, password="attacker-password").status_code == 401
    assert _verify(client, token_from_link(attacker_link)).status_code == 400


def test_google_into_verified_account_keeps_password(client, db_session, outbox, google_login):
    original_hash = _verified_user(db_session).password_hash
    assert google_login().status_code == 200
    assert _user(db_session).password_hash == original_hash
    assert _login(client).status_code == 200


def test_google_signup_is_verified(client, db_session, outbox, google_login):
    resp = google_login("new-google@example.com")
    assert resp.status_code == 200
    user = _user(db_session, "new-google@example.com")
    assert user.email_verified is True
    assert user.stats is not None
    assert ("welcome", "new-google@example.com", "") in outbox


# ── Emails ───────────────────────────────────────────────────────────────────


@pytest.fixture()
def captured_emails(monkeypatch):
    sent = []
    monkeypatch.setattr(
        email_service, "_send_email", lambda to, subject, body: sent.append((to, subject, body))
    )
    return sent


def test_account_emails_escape_user_values(captured_emails):
    email_service.send_verification_email(
        "a@example.com", "<script>x</script>", 'https://youto.app/verify-email?token=a"b'
    )
    body = captured_emails[0][2]
    assert "<script>" not in body
    assert "&lt;script&gt;" in body
    assert 'token=a"b' not in body
    assert "#f3efe4" in body


def test_reset_and_exists_emails_contain_links(captured_emails):
    email_service.send_password_reset_email("a@example.com", "https://youto.app/reset-password?t=1")
    email_service.send_account_exists_email("a@example.com", "https://youto.app/login")
    assert "https://youto.app/reset-password?t=1" in captured_emails[0][2]
    assert "https://youto.app/login" in captured_emails[1][2]


def test_dev_link_logged_outside_production_only(captured_emails, monkeypatch):
    logged = []
    monkeypatch.setattr(email_service.logger, "info", lambda *args: logged.append(args))

    monkeypatch.setattr(settings, "APP_ENV", "development")
    email_service.send_password_reset_email("a@example.com", "https://x/reset-password?token=1")
    assert any("https://x/reset-password?token=1" in args for args in logged)

    logged.clear()
    monkeypatch.setattr(settings, "APP_ENV", "production")
    email_service.send_password_reset_email("a@example.com", "https://x/reset-password?token=2")
    email_service.send_verification_email("a@example.com", "n", "https://x/verify?token=3")
    assert logged == []
