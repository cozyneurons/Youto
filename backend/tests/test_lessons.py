from app.models.course import Course
from app.models.lesson import Lesson


def test_generate_summary_provider_failure(auth_client, db_session, test_user, monkeypatch):
    course = Course(title="Test Course", created_by=test_user.id)
    db_session.add(course)
    db_session.commit()

    lesson = Lesson(
        course_id=course.id,
        title="Test Lesson",
        order_index=1,
        transcript="This is a test transcript with some content so it doesn't fail length validation.",
        duration=100,
    )
    db_session.add(lesson)
    db_session.commit()
    lesson_id = lesson.id

    monkeypatch.setattr("app.services.llm_service.generate_summary", lambda *args, **kwargs: "")

    resp = auth_client.post(f"/api/lessons/{lesson_id}/generate-summary")

    assert resp.status_code == 503
    assert "unavailable" in resp.json()["detail"].lower()


def test_generate_summary_fallback_to_description(auth_client, db_session, test_user, monkeypatch):
    course = Course(title="Test Course 2", created_by=test_user.id)
    db_session.add(course)
    db_session.commit()

    lesson = Lesson(
        course_id=course.id,
        title="Lesson Without Transcript",
        order_index=1,
        transcript=None,
        description="Comprehensive overview covering all components, props, and state management techniques.",
        duration=120,
    )
    db_session.add(lesson)
    db_session.commit()
    lesson_id = lesson.id

    monkeypatch.setattr(
        "app.services.llm_service.generate_summary",
        lambda *args, **kwargs: "Mocked AI Summary from Description",
    )

    resp = auth_client.post(f"/api/lessons/{lesson_id}/generate-summary")
    assert resp.status_code == 200
    assert resp.json()["summary"] == "Mocked AI Summary from Description"
