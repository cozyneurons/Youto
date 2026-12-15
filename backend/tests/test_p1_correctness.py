"""Regression tests for the PLAN.md P1 correctness fixes."""

import inspect

import pytest
from starlette.websockets import WebSocketDisconnect

from app.config import Settings
from app.main import app
from app.models.course import Course
from app.models.course_share import CourseShare
from app.models.lesson import Lesson
from app.models.user import User
from app.routes import progress as progress_routes
from app.services.auth_service import create_access_token


@pytest.fixture()
def foreign_lesson(db_session):
    owner = User(email="owner@example.com", password_hash="x", name="Owner")
    db_session.add(owner)
    db_session.commit()
    course = Course(title="Not yours", created_by=owner.id)
    db_session.add(course)
    db_session.commit()
    lesson = Lesson(course_id=course.id, title="L", order_index=0, duration=60)
    db_session.add(lesson)
    db_session.commit()
    return {"owner_id": owner.id, "course_id": course.id, "lesson_id": lesson.id}


@pytest.fixture()
def own_lesson(db_session, test_user):
    course = Course(title="Mine", created_by=test_user.id)
    db_session.add(course)
    db_session.commit()
    lesson = Lesson(course_id=course.id, title="L", order_index=0, duration=60)
    db_session.add(lesson)
    db_session.commit()
    return {"course_id": course.id, "lesson_id": lesson.id}


# ── Notes / watch-time / completion on unknown or foreign lessons ────────────


@pytest.mark.parametrize("lesson_id", [999999, "foreign"])
def test_notes_and_progress_reject_unknown_or_foreign_lessons(
    auth_client, foreign_lesson, lesson_id
):
    lid = foreign_lesson["lesson_id"] if lesson_id == "foreign" else lesson_id
    assert auth_client.put(f"/api/notes/{lid}", json={"notes": "x"}).status_code == 404
    assert auth_client.get(f"/api/notes/{lid}").status_code == 404
    watch = {"lesson_id": lid, "time_spent": 5, "watched_percentage": 10}
    assert auth_client.post("/api/progress/watch-time", json=watch).status_code == 404
    assert auth_client.post(f"/api/progress/lesson/{lid}/complete").status_code == 404


@pytest.mark.parametrize("time_spent,percentage", [(-1, 10), (5, -0.1), (5, 100.5)])
def test_watch_time_bounds(auth_client, own_lesson, time_spent, percentage):
    body = {
        "lesson_id": own_lesson["lesson_id"],
        "time_spent": time_spent,
        "watched_percentage": percentage,
    }
    assert auth_client.post("/api/progress/watch-time", json=body).status_code == 422


def test_watch_time_accepts_valid_values(auth_client, own_lesson):
    body = {"lesson_id": own_lesson["lesson_id"], "time_spent": 30, "watched_percentage": 100}
    assert auth_client.post("/api/progress/watch-time", json=body).status_code == 200


def test_mark_complete_does_not_block_event_loop():
    # Sync route → FastAPI runs it in a worker thread instead of on the event loop.
    assert not inspect.iscoroutinefunction(progress_routes.mark_complete)


# ── Course progress path param ───────────────────────────────────────────────


def test_course_progress_rejects_other_user_id(auth_client, test_user, own_lesson):
    cid = own_lesson["course_id"]
    assert auth_client.get(f"/api/progress/user/{test_user.id}/course/{cid}").status_code == 200
    other = test_user.id + 1
    assert auth_client.get(f"/api/progress/user/{other}/course/{cid}").status_code == 404


def test_course_progress_rejects_foreign_course(auth_client, test_user, foreign_lesson):
    cid = foreign_lesson["course_id"]
    assert auth_client.get(f"/api/progress/user/{test_user.id}/course/{cid}").status_code == 404


# ── WebSocket: no pinned DB session, course access enforced ──────────────────


@pytest.fixture()
def ws_client(client, monkeypatch, test_user):
    from tests.conftest import TestingSessionLocal

    monkeypatch.setattr("app.routes.ws.SessionLocal", TestingSessionLocal)
    token = create_access_token({"sub": str(test_user.id)})

    def connect(course_id):
        ticket = client.post("/api/ws/ticket", headers={"Authorization": f"Bearer {token}"}).json()[
            "ticket"
        ]
        return client.websocket_connect(f"/api/ws/courses/{course_id}/ws?ticket={ticket}")

    return connect


def test_websocket_endpoint_has_no_db_dependency():
    route = next(
        r for r in app.routes if getattr(r, "path", "") == "/api/ws/courses/{course_id}/ws"
    )
    params = inspect.signature(route.endpoint).parameters
    assert "db" not in params, "an open socket must not hold a request-scoped DB session"


def test_websocket_accepts_course_owner(ws_client, own_lesson):
    with ws_client(own_lesson["course_id"]) as ws:
        ws.send_text("ping")  # connection is open


def test_websocket_rejects_user_without_course_access(ws_client, foreign_lesson):
    with pytest.raises(WebSocketDisconnect):
        with ws_client(foreign_lesson["course_id"]) as ws:
            ws.receive_text()


def test_websocket_accepts_joined_friend(ws_client, db_session, test_user, foreign_lesson):
    db_session.add(
        CourseShare(
            token="t",
            course_id=foreign_lesson["course_id"],
            owner_id=foreign_lesson["owner_id"],
            friend_id=test_user.id,
        )
    )
    db_session.commit()
    with ws_client(foreign_lesson["course_id"]) as ws:
        ws.send_text("ping")


# ── Welcome email runs after the response ────────────────────────────────────


def test_signup_sends_welcome_email_in_background(client, monkeypatch):
    sent = []
    monkeypatch.setattr(
        "app.routes.auth.send_welcome_email", lambda email, name: sent.append(email)
    )
    resp = client.post(
        "/api/auth/signup",
        json={"email": "new@example.com", "password": "a-strong-password"},
    )
    assert resp.status_code == 200
    assert sent == ["new@example.com"]


# ── Model names come from config ─────────────────────────────────────────────


def test_gemini_models_configurable(monkeypatch):
    monkeypatch.setenv("GEMINI_MODELS", "model-a, model-b")
    assert Settings(_env_file=None).GEMINI_MODELS == ["model-a", "model-b"]


def test_summary_and_recommendations_share_model_list(monkeypatch):
    from app.services import llm_service, recommendation_service

    assert recommendation_service.call_gemini is llm_service.call_gemini
    tried = []

    class FakeModel:
        def __init__(self, name):
            tried.append(name)

        def generate_content(self, prompt):
            raise RuntimeError("unavailable")

    monkeypatch.setattr(llm_service.settings, "GEMINI_MODELS", ["first", "second"])
    monkeypatch.setattr("google.generativeai.GenerativeModel", FakeModel)
    with pytest.raises(RuntimeError):
        llm_service.call_gemini("hi")
    assert tried == ["first", "second"]
