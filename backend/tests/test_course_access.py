"""Authorization: only a course's creator or a joined friend may read it."""

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.middleware.auth_middleware import get_current_user
from app.models.course import Course
from app.models.course_share import CourseShare
from app.models.lesson import Lesson
from app.models.user import User


@pytest.fixture()
def other_course(db_session):
    """A course with one lesson, owned by someone other than ``test_user``."""
    owner = User(email="owner@example.com", password_hash="x", name="Owner")
    db_session.add(owner)
    db_session.commit()
    course = Course(title="Private Course", created_by=owner.id)
    db_session.add(course)
    db_session.commit()
    lesson = Lesson(
        course_id=course.id,
        title="Secret Lesson",
        order_index=0,
        transcript="A transcript that is long enough to be summarized by the model. " * 5,
        duration=60,
    )
    db_session.add(lesson)
    db_session.commit()
    return {"owner_id": owner.id, "course_id": course.id, "lesson_id": lesson.id}


def _read_routes(course_id: int, lesson_id: int):
    return [
        ("get", f"/api/courses/{course_id}"),
        ("get", f"/api/courses/{course_id}/friends"),
        ("get", f"/api/playlists/{course_id}"),
        ("get", f"/api/lessons/course/{course_id}"),
        ("get", f"/api/lessons/{lesson_id}"),
        ("get", f"/api/lessons/{lesson_id}/summary"),
        ("post", f"/api/lessons/{lesson_id}/generate-summary"),
    ]


def test_stranger_cannot_read_course_or_lessons(auth_client, other_course, monkeypatch):
    calls = []
    monkeypatch.setattr(
        "app.services.llm_service.generate_summary",
        lambda *a, **k: calls.append(1) or "summary",
    )
    for method, path in _read_routes(other_course["course_id"], other_course["lesson_id"]):
        resp = getattr(auth_client, method)(path)
        assert resp.status_code == 404, path
    assert calls == [], "LLM must not be called for a course the user cannot access"


def test_stranger_cannot_mint_share_link(auth_client, db_session, other_course):
    resp = auth_client.post(f"/api/courses/{other_course['course_id']}/share")
    assert resp.status_code == 404
    assert db_session.query(CourseShare).count() == 0


def test_joined_friend_can_read_course_and_lessons(
    auth_client, db_session, test_user, other_course, monkeypatch
):
    db_session.add(
        CourseShare(
            token="tok-1",
            course_id=other_course["course_id"],
            owner_id=other_course["owner_id"],
            friend_id=test_user.id,
        )
    )
    db_session.commit()
    monkeypatch.setattr("app.services.llm_service.generate_summary", lambda *a, **k: "summary")

    for method, path in _read_routes(other_course["course_id"], other_course["lesson_id"]):
        resp = getattr(auth_client, method)(path)
        assert resp.status_code == 200, path

    # A friend still can't create new invite links for someone else's course.
    share_resp = auth_client.post(f"/api/courses/{other_course['course_id']}/share")
    assert share_resp.status_code == 403
    assert db_session.query(CourseShare).count() == 1


def test_unclaimed_share_link_grants_no_access(auth_client, db_session, other_course):
    db_session.add(
        CourseShare(
            token="tok-2",
            course_id=other_course["course_id"],
            owner_id=other_course["owner_id"],
        )
    )
    db_session.commit()
    assert auth_client.get(f"/api/courses/{other_course['course_id']}").status_code == 404


def test_owner_can_read_own_course(auth_client, db_session, other_course):
    owner = db_session.get(User, other_course["owner_id"])
    previous = app.dependency_overrides[get_current_user]
    app.dependency_overrides[get_current_user] = lambda: owner
    try:
        with TestClient(app) as owner_client:
            resp = owner_client.get(f"/api/courses/{other_course['course_id']}")
            assert resp.status_code == 200
    finally:
        app.dependency_overrides[get_current_user] = previous
