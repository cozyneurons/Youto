"""Course CRUD, sharing, and friend-progress integration tests."""

from fastapi.testclient import TestClient

from app.main import app
from app.middleware.auth_middleware import get_current_user
from app.models.lesson import Lesson
from app.models.progress import Progress
from app.models.user import User


def test_course_crud_lifecycle(auth_client):
    # Create
    create_resp = auth_client.post(
        "/api/courses/",
        json={
            "title": "Python Mastery",
            "description": "Complete Python course",
            "youtube_url": "https://www.youtube.com/playlist?list=PLpython123",
        },
    )
    assert create_resp.status_code == 200
    course = create_resp.json()
    course_id = course["id"]
    assert course["title"] == "Python Mastery"

    # List
    list_resp = auth_client.get("/api/courses/")
    assert list_resp.status_code == 200
    assert len(list_resp.json()) == 1

    # Get
    get_resp = auth_client.get(f"/api/courses/{course_id}")
    assert get_resp.status_code == 200
    assert get_resp.json()["id"] == course_id

    # Update
    upd_resp = auth_client.put(
        f"/api/courses/{course_id}",
        json={"title": "Python Mastery v2"},
    )
    assert upd_resp.status_code == 200
    assert upd_resp.json()["title"] == "Python Mastery v2"

    # Delete
    del_resp = auth_client.delete(f"/api/courses/{course_id}")
    assert del_resp.status_code == 200
    assert del_resp.json()["deleted"] is True

    # Verify deleted
    missing_resp = auth_client.get(f"/api/courses/{course_id}")
    assert missing_resp.status_code == 404


def test_course_share_join_and_friends(auth_client, db_session, test_user):
    # Owner creates course + 2 lessons
    course_resp = auth_client.post(
        "/api/courses/",
        json={
            "title": "Shared Course",
            "youtube_url": "https://www.youtube.com/playlist?list=PLshared123",
        },
    )
    assert course_resp.status_code == 200
    course_id = course_resp.json()["id"]

    l1 = Lesson(course_id=course_id, title="Intro", order_index=0, duration=60)
    l2 = Lesson(course_id=course_id, title="Deep Dive", order_index=1, duration=120)
    db_session.add_all([l1, l2])
    db_session.commit()
    db_session.refresh(l1)

    # Owner generates share link
    share_resp = auth_client.post(f"/api/courses/{course_id}/share")
    assert share_resp.status_code == 200
    token = share_resp.json()["token"]

    # Owner cannot join their own invite link
    self_join = auth_client.post(f"/api/courses/join/{token}")
    assert self_join.status_code == 400

    # Create a second user (friend) and mark lesson 0 completed for friend
    friend = User(
        email="friend@example.com",
        password_hash="hashed-friend",
        name="Friend User",
    )
    db_session.add(friend)
    db_session.commit()
    db_session.refresh(friend)

    db_session.add(Progress(user_id=friend.id, lesson_id=l1.id, completed=True))
    db_session.commit()

    # Switch auth override temporarily to friend to join the course
    previous_user_override = app.dependency_overrides[get_current_user]
    app.dependency_overrides[get_current_user] = lambda: friend
    try:
        with TestClient(app) as friend_client:
            join_resp = friend_client.post(f"/api/courses/join/{token}")
            assert join_resp.status_code == 200
            assert join_resp.json()["course_id"] == course_id

            # Idempotent re-join by same friend
            rejoin_resp = friend_client.post(f"/api/courses/join/{token}")
            assert rejoin_resp.status_code == 200
            assert rejoin_resp.json()["message"] == "Already joined"
    finally:
        app.dependency_overrides[get_current_user] = previous_user_override

    # Owner sees friend's active_index == 1 (lesson 0 completed, lesson 1 next)
    friends_resp = auth_client.get(f"/api/courses/{course_id}/friends")
    assert friends_resp.status_code == 200
    friends_data = friends_resp.json()
    assert len(friends_data) == 1
    assert friends_data[0]["user_id"] == friend.id
    assert friends_data[0]["active_index"] == 1


def _create_course(client, **overrides):
    body = {
        "title": "Course",
        "youtube_url": "https://www.youtube.com/playlist?list=PLx",
        **overrides,
    }
    return client.post("/api/courses/", json=body)


def test_delete_course_with_notification(auth_client, db_session, test_user):
    from app.models.course import Course
    from app.models.notification import Notification

    course_id = _create_course(auth_client).json()["id"]
    db_session.add(
        Notification(user_id=test_user.id, course_id=course_id, message="late", type="overdue")
    )
    db_session.commit()

    resp = auth_client.delete(f"/api/courses/{course_id}")
    assert resp.status_code == 200

    db_session.expire_all()
    assert db_session.get(Course, course_id) is None
    assert db_session.query(Notification).count() == 0


def test_update_course_rejects_null_title(auth_client):
    course_id = _create_course(auth_client, title="Keep me").json()["id"]

    resp = auth_client.put(f"/api/courses/{course_id}", json={"title": None})
    assert resp.status_code == 422
    assert auth_client.get(f"/api/courses/{course_id}").json()["title"] == "Keep me"

    # Omitting the title is still a valid partial update.
    resp = auth_client.put(f"/api/courses/{course_id}", json={"description": "new"})
    assert resp.status_code == 200
    assert resp.json()["title"] == "Keep me"


def test_course_field_length_limits(auth_client):
    assert _create_course(auth_client, title="t" * 201).status_code == 422
    assert _create_course(auth_client, title="").status_code == 422
    assert _create_course(auth_client, description="d" * 10_001).status_code == 422
    assert _create_course(auth_client, youtube_url="u" * 2049).status_code == 422
    assert _create_course(auth_client, title="t" * 200, description="d" * 10_000).status_code == 200

    course_id = _create_course(auth_client).json()["id"]
    resp = auth_client.put(f"/api/courses/{course_id}", json={"title": "t" * 201})
    assert resp.status_code == 422
    resp = auth_client.put(f"/api/courses/{course_id}", json={"thumbnail_url": "u" * 2049})
    assert resp.status_code == 422
