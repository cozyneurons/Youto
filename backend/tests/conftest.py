import os

# Relax production secret checks before app settings are first imported.
os.environ.setdefault("APP_ENV", "test")
# Background metadata fetches pause between videos; tests don't wait.
os.environ.setdefault("VIDEO_METADATA_DELAY_SECONDS", "0")

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker

from app import models  # noqa: F401
from app.main import app
from app.middleware.auth_middleware import get_current_user
from app.models.base import Base
from app.models.user import User
from app.services.database import get_db

TEST_DATABASE_URL = os.environ.get("DATABASE_URL", "sqlite:///./test.db")

connect_args = {"check_same_thread": False} if TEST_DATABASE_URL.startswith("sqlite") else {}
engine = create_engine(TEST_DATABASE_URL, connect_args=connect_args)

if TEST_DATABASE_URL.startswith("sqlite"):
    # Enforce foreign keys like Postgres does in CI, so FK bugs also fail locally.
    @event.listens_for(engine, "connect")
    def _sqlite_foreign_keys(dbapi_connection, _record):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()


TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


@pytest.fixture(autouse=True)
def reset_db():
    """Recreate all tables before each test for deterministic isolation."""
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)


@pytest.fixture()
def db_session():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


@pytest.fixture()
def test_user(db_session) -> User:
    user = User(
        email="test@example.com",
        password_hash="hashed-password-placeholder",
        name="Test User",
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)
    return user


@pytest.fixture()
def client():
    """Unauthenticated TestClient with get_db overridden to the test database."""

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    previous_overrides = dict(app.dependency_overrides)
    app.dependency_overrides[get_db] = override_get_db
    try:
        with TestClient(app) as test_client:
            yield test_client
    finally:
        app.dependency_overrides = previous_overrides


@pytest.fixture()
def auth_client(test_user):
    """Authenticated TestClient with both get_db and get_current_user overridden."""

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    def override_get_current_user():
        return test_user

    previous_overrides = dict(app.dependency_overrides)
    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_current_user] = override_get_current_user
    try:
        with TestClient(app) as test_client:
            yield test_client
    finally:
        app.dependency_overrides = previous_overrides


@pytest.fixture()
def outbox(monkeypatch):
    """Capture account emails instead of sending them: a list of (kind, email, link)."""
    sent: list[tuple[str, str, str]] = []
    from app.services import account_service

    monkeypatch.setattr(
        account_service,
        "send_verification_email",
        lambda email, name, link: sent.append(("verify", email, link)),
    )
    monkeypatch.setattr(
        account_service,
        "send_password_reset_email",
        lambda email, link: sent.append(("reset", email, link)),
    )
    monkeypatch.setattr(
        account_service,
        "send_account_exists_email",
        lambda email, link: sent.append(("exists", email, link)),
    )
    monkeypatch.setattr(
        account_service,
        "send_welcome_email",
        lambda email, name: sent.append(("welcome", email, "")),
    )
    return sent


@pytest.fixture(autouse=True)
def memory_rate_limit(request, monkeypatch):
    """Per-test in-memory rate-limit counters, so a real Redis (as in CI, or a local
    Redis reused across runs) can't leak counts between tests or test runs.

    Tests of the Redis-backed counter itself opt out with ``@pytest.mark.real_rate_limit``.
    """
    if request.node.get_closest_marker("real_rate_limit"):
        return None
    from collections import Counter

    from app.services import rate_limit

    hits: Counter = Counter()

    def fake_incr(key, window_seconds):
        hits[key] += 1
        return hits[key]

    monkeypatch.setattr(rate_limit, "_incr_window", fake_incr)
    return hits


@pytest.fixture(autouse=True)
def memory_password_resets(monkeypatch):
    """Per-test in-memory password-reset markers (stand-in for Redis ``pw_reset:*``)."""
    from app.services import redis_service

    marked: set[int] = set()
    monkeypatch.setattr(
        redis_service, "mark_password_reset", lambda user_id, ttl_days=30: marked.add(user_id)
    )
    monkeypatch.setattr(redis_service, "password_reset_marked", lambda user_id: user_id in marked)
    return marked


def token_from_link(link: str) -> str:
    """The ``token`` query parameter of an emailed link."""
    from urllib.parse import parse_qs, urlparse

    return parse_qs(urlparse(link).query)["token"][0]
