"""Progress tracking, watch-time, and lesson notes integration tests."""

from app.models.course import Course
from app.models.lesson import Lesson


def test_course_progress_and_completion(auth_client, db_session, test_user, monkeypatch):
    course = Course(title="FastAPI Course", created_by=test_user.id)
    db_session.add(course)
    db_session.commit()
    db_session.refresh(course)

    l1 = Lesson(course_id=course.id, title="Setup", order_index=0, duration=120)
    l2 = Lesson(course_id=course.id, title="Routing", order_index=1, duration=180)
    db_session.add_all([l1, l2])
    db_session.commit()
    db_session.refresh(l1)
    db_session.refresh(l2)

    # Mock websocket broadcast so test doesn't depend on active WS connections
    broadcasts = []

    async def mock_broadcast(course_id, message, allowed_recipients=None):
        broadcasts.append((course_id, message, allowed_recipients))

    monkeypatch.setattr("app.routes.ws.manager.broadcast_course_update", mock_broadcast)

    # Initial progress is 0/2 (0.0%)
    prog_before = auth_client.get(f"/api/progress/user/{test_user.id}/course/{course.id}")
    assert prog_before.status_code == 200
    assert prog_before.json() == {
        "completed": 0,
        "total": 2,
        "percentage": 0.0,
        "completed_lesson_ids": [],
    }

    # Mark lesson 1 complete
    complete_resp = auth_client.post(f"/api/progress/lesson/{l1.id}/complete")
    assert complete_resp.status_code == 200
    assert complete_resp.json()["completed"] is True
    assert len(broadcasts) == 1
    assert broadcasts[0][0] == course.id

    # Progress is now 1/2 (50.0%)
    prog_after = auth_client.get(f"/api/progress/user/{test_user.id}/course/{course.id}")
    assert prog_after.status_code == 200
    assert prog_after.json() == {
        "completed": 1,
        "total": 2,
        "percentage": 50.0,
        "completed_lesson_ids": [l1.id],
    }


def test_course_progress_lists_only_callers_completed_lessons(auth_client, db_session, test_user):
    from app.models.progress import Progress
    from app.models.user import User

    other = User(email="other@example.com", password_hash="x", name="Other")
    course = Course(title="Ids Course", created_by=test_user.id)
    other_course = Course(title="Elsewhere", created_by=test_user.id)
    db_session.add_all([other, course, other_course])
    db_session.commit()
    lessons = [
        Lesson(course_id=course.id, title=f"L{i}", order_index=i, duration=60) for i in range(3)
    ]
    stray = Lesson(course_id=other_course.id, title="Stray", order_index=0, duration=60)
    db_session.add_all([*lessons, stray])
    db_session.commit()
    l1, l2, l3 = lessons
    db_session.add_all(
        [
            Progress(user_id=test_user.id, lesson_id=l3.id, completed=True),
            Progress(user_id=test_user.id, lesson_id=l1.id, completed=True),
            Progress(user_id=test_user.id, lesson_id=l2.id, completed=False),
            Progress(user_id=other.id, lesson_id=l2.id, completed=True),
            Progress(user_id=test_user.id, lesson_id=stray.id, completed=True),
        ]
    )
    db_session.commit()

    resp = auth_client.get(f"/api/progress/user/{test_user.id}/course/{course.id}")
    assert resp.status_code == 200
    body = resp.json()
    assert body["completed_lesson_ids"] == sorted([l1.id, l3.id])
    assert body["completed"] == 2
    assert body["total"] == 3


def test_watch_time_and_notes(auth_client, db_session, test_user):
    course = Course(title="Notes Course", created_by=test_user.id)
    db_session.add(course)
    db_session.commit()
    db_session.refresh(course)

    lesson = Lesson(course_id=course.id, title="Lesson 1", order_index=0, duration=300)
    db_session.add(lesson)
    db_session.commit()
    db_session.refresh(lesson)

    # Notes start empty before a Progress row exists
    empty_notes = auth_client.get(f"/api/notes/{lesson.id}")
    assert empty_notes.status_code == 200
    assert empty_notes.json() == {"notes": ""}

    # Update watch time
    wt_resp = auth_client.post(
        "/api/progress/watch-time",
        json={"lesson_id": lesson.id, "time_spent": 90, "watched_percentage": 30.0},
    )
    assert wt_resp.status_code == 200
    assert wt_resp.json()["updated"] is True

    # Save notes
    save_resp = auth_client.put(
        f"/api/notes/{lesson.id}",
        json={"notes": "<p>Key concept at 01:23</p>"},
    )
    assert save_resp.status_code == 200
    assert save_resp.json()["saved"] is True

    # Retrieve saved notes
    get_resp = auth_client.get(f"/api/notes/{lesson.id}")
    assert get_resp.status_code == 200
    assert get_resp.json()["notes"] == "<p>Key concept at 01:23</p>"
