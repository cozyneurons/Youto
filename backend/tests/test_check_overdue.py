"""Overdue reminder task: one reminder per missed deadline, none for finished courses."""

from datetime import date, timedelta

import pytest

from app.models.course import Course
from app.models.lesson import Lesson
from app.models.notification import Notification
from app.models.progress import Progress
from app.tasks import check_overdue
from tests.conftest import TestingSessionLocal


@pytest.fixture()
def sent_emails(monkeypatch):
    sent: list[tuple[str, str]] = []
    monkeypatch.setattr(check_overdue, "SessionLocal", TestingSessionLocal)
    monkeypatch.setattr(
        check_overdue, "send_overdue_email", lambda email, title: sent.append((email, title))
    )
    return sent


def _course(db, user, deadline, n_lessons=2):
    course = Course(title="Late Course", created_by=user.id, deadline=deadline)
    db.add(course)
    db.commit()
    lessons = [
        Lesson(course_id=course.id, title=f"L{i}", order_index=i, duration=60)
        for i in range(n_lessons)
    ]
    db.add_all(lessons)
    db.commit()
    return course, lessons


def _overdue_count(db, course_id):
    return (
        db.query(Notification)
        .filter(Notification.course_id == course_id, Notification.type == "overdue")
        .count()
    )


def test_overdue_reminder_sent_once_even_after_read(db_session, test_user, sent_emails):
    course, _ = _course(db_session, test_user, date.today() - timedelta(days=2))

    check_overdue.check_overdue_courses_task()
    db_session.query(Notification).update({Notification.is_read: True})
    db_session.commit()
    check_overdue.check_overdue_courses_task()

    assert _overdue_count(db_session, course.id) == 1
    assert sent_emails == [(test_user.email, "Late Course")]


def test_completed_course_gets_no_overdue_reminder(db_session, test_user, sent_emails):
    course, lessons = _course(db_session, test_user, date.today() - timedelta(days=2))
    db_session.add_all(
        [Progress(user_id=test_user.id, lesson_id=lesson.id, completed=True) for lesson in lessons]
    )
    db_session.commit()

    check_overdue.check_overdue_courses_task()

    assert _overdue_count(db_session, course.id) == 0
    assert sent_emails == []


def test_partially_completed_course_still_gets_reminder(db_session, test_user, sent_emails):
    course, lessons = _course(db_session, test_user, date.today() - timedelta(days=2))
    db_session.add(Progress(user_id=test_user.id, lesson_id=lessons[0].id, completed=True))
    db_session.commit()

    check_overdue.check_overdue_courses_task()

    assert _overdue_count(db_session, course.id) == 1


def test_future_deadline_gets_no_reminder(db_session, test_user, sent_emails):
    course, _ = _course(db_session, test_user, date.today() + timedelta(days=3))

    check_overdue.check_overdue_courses_task()

    assert _overdue_count(db_session, course.id) == 0
    assert sent_emails == []


def test_smtp_connection_uses_timeout(monkeypatch):
    from app.services import email_service

    captured = {}

    class FakeSMTP:
        def __init__(self, host, port, timeout=None):
            captured["timeout"] = timeout

        def starttls(self):
            pass

        def login(self, *_):
            pass

        def send_message(self, _msg):
            pass

        def quit(self):
            pass

    monkeypatch.setattr(email_service.settings, "SMTP_HOST", "smtp.example.test")
    monkeypatch.setattr(email_service.settings, "SMTP_PORT", 587)
    monkeypatch.setattr(email_service.smtplib, "SMTP", FakeSMTP)

    email_service.send_overdue_email("someone@example.com", "Course")

    assert captured["timeout"] == email_service.SMTP_TIMEOUT_SECONDS
