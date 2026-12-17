"""Guest demo accounts: creation and daily cap, per-feature quotas, cleanup."""

from datetime import datetime, timedelta, timezone

import pytest
from fastapi import BackgroundTasks, HTTPException

from app.config import settings
from app.models.course import Course
from app.models.course_share import CourseShare
from app.models.lesson import Lesson
from app.models.notification import Notification
from app.models.progress import Progress
from app.models.user import User
from app.models.user_stats import UserStats
from app.services import account_service, guest_service, redis_service
from app.services.auth_service import create_access_token
from app.services.youtube_service import Transcript, TranscriptSegment
from tests.conftest import TestingSessionLocal

PLAYLIST_URL = "https://www.youtube.com/playlist?list=PLguest1"
OTHER_PLAYLIST_URL = "https://www.youtube.com/playlist?list=PLguest2"
# The real counter, kept before the autouse fixture below replaces it.
_REAL_INCR_WITH_TTL = redis_service.incr_with_ttl
TRANSCRIPT = "a fetched transcript that is comfortably longer than fifty characters"


@pytest.fixture(autouse=True)
def _isolated_rate_limits(memory_rate_limit):
    return memory_rate_limit


@pytest.fixture(autouse=True)
def guest_counter(monkeypatch):
    """In-memory stand-in for the Redis daily guest counter."""
    counts: dict[str, int] = {}
    ttls: dict[str, int] = {}

    def incr(key, ttl_seconds):
        counts[key] = counts.get(key, 0) + 1
        ttls[key] = ttl_seconds
        return counts[key]

    monkeypatch.setattr(redis_service, "incr_with_ttl", incr)
    return {"counts": counts, "ttls": ttls}


def _start_guest(client) -> dict:
    resp = client.post("/api/auth/guest")
    assert resp.status_code == 201, resp.text
    return resp.json()


@pytest.fixture()
def guest(client):
    """A guest created through the API, with its client authenticated as it."""
    body = _start_guest(client)
    client.headers["Authorization"] = f"Bearer {body['access_token']}"
    return body["user"]


def _used(db_session, user_id, column):
    db_session.expire_all()
    return getattr(db_session.get(User, user_id), column)


def _regular_user(db_session, email="regular@example.com", **kwargs) -> User:
    user = User(email=email, password_hash="x", name="Regular", email_verified=True, **kwargs)
    db_session.add(user)
    db_session.commit()
    return user


# ── Creation and daily cap ───────────────────────────────────────────────────


def test_guest_creation(client, db_session, guest_counter):
    body = _start_guest(client)
    assert body["user"]["is_guest"] is True
    assert body["user"]["name"] == "Guest"

    user = db_session.get(User, body["user"]["id"])
    assert user.is_guest is True
    assert user.email_verified is False
    assert user.email.startswith("guest-") and user.email.endswith("@guest.youto.invalid")
    assert user.password_hash.startswith("$2")
    assert db_session.query(UserStats).filter(UserStats.user_id == user.id).count() == 1

    me = client.get("/api/auth/me", headers={"Authorization": f"Bearer {body['access_token']}"})
    assert me.status_code == 200
    assert me.json()["is_guest"] is True

    (key,) = guest_counter["counts"]
    assert key == f"guests:created:{datetime.now(timezone.utc):%Y%m%d}"
    assert guest_counter["ttls"][key] >= 24 * 60 * 60


def test_each_guest_is_a_new_account(client):
    assert _start_guest(client)["user"]["id"] != _start_guest(client)["user"]["id"]


def test_guest_refresh_works(client, monkeypatch):
    monkeypatch.setattr("app.routes.auth.consume_refresh_token", lambda jti, ttl_days=30: True)
    body = _start_guest(client)
    resp = client.post("/api/auth/refresh", json={"refresh_token": body["refresh_token"]})
    assert resp.status_code == 200


def test_guest_cannot_log_in_with_password(client, db_session):
    body = _start_guest(client)
    email = db_session.get(User, body["user"]["id"]).email
    resp = client.post("/api/auth/login", json={"email": email, "password": "anything"})
    assert resp.status_code in (401, 422)  # the .invalid domain isn't even a valid email
    with pytest.raises(HTTPException) as exc:
        account_service.authenticate(db_session, email, "anything")
    assert exc.value.status_code == 401


def test_guest_daily_cap(client, db_session, monkeypatch):
    monkeypatch.setattr(settings, "GUEST_DAILY_CAP", 2)
    _start_guest(client)
    _start_guest(client)
    resp = client.post("/api/auth/guest")
    assert resp.status_code == 429
    assert resp.json()["detail"] == {
        "code": "guest_cap",
        "message": "The demo is busy today. Please sign up instead — it's free.",
    }
    assert db_session.query(User).filter(User.is_guest.is_(True)).count() == 2


def test_guest_creation_fails_closed_without_redis(client, db_session, monkeypatch):
    def down(key, ttl_seconds):
        raise redis_service.RedisUnavailableError("down")

    monkeypatch.setattr(redis_service, "incr_with_ttl", down)
    resp = client.post("/api/auth/guest")
    assert resp.status_code == 503
    assert resp.json()["detail"]["code"] == "guest_unavailable"
    assert db_session.query(User).count() == 0


def test_incr_with_ttl(monkeypatch):
    class FakePipe:
        def __init__(self, store):
            self.store, self.ops = store, []

        def incr(self, key):
            self.ops.append(("incr", key))

        def expire(self, key, ttl):
            self.ops.append(("expire", key, ttl))

        def execute(self):
            key = self.ops[0][1]
            self.store[key] = self.store.get(key, 0) + 1
            return [self.store[key], True]

    class FakeRedis:
        store: dict = {}

        def pipeline(self):
            return FakePipe(self.store)

    monkeypatch.setattr(redis_service, "_redis", FakeRedis())
    assert _REAL_INCR_WITH_TTL("k", 60) == 1
    assert _REAL_INCR_WITH_TTL("k", 60) == 2

    monkeypatch.setattr(redis_service, "_redis", None)
    monkeypatch.setattr(redis_service, "_last_connect_attempt", float("inf"))
    with pytest.raises(redis_service.RedisUnavailableError):
        _REAL_INCR_WITH_TTL("k", 60)


def test_guests_get_no_account_emails(client, db_session):
    body = _start_guest(client)
    email = db_session.get(User, body["user"]["id"]).email
    tasks = BackgroundTasks()
    account_service.forgot_password(db_session, tasks, email)
    account_service.resend_verification(db_session, tasks, email)
    account_service.signup(db_session, tasks, email, "password123", None)
    assert tasks.tasks == []


# ── Quota primitives ─────────────────────────────────────────────────────────


def test_consume_is_single_use_and_refund_restores(client, db_session):
    user = db_session.get(User, _start_guest(client)["user"]["id"])
    guest_service.consume_guest_quota(db_session, user, "summary")
    with pytest.raises(HTTPException) as exc:
        guest_service.consume_guest_quota(db_session, user, "summary")
    assert exc.value.status_code == 403
    assert exc.value.detail["code"] == "guest_limit"
    assert exc.value.detail["feature"] == "summary"
    assert "AI summary" in exc.value.detail["message"]

    # Other features are counted separately.
    guest_service.consume_guest_quota(db_session, user, "import")

    guest_service.refund_guest_quota(db_session, user.id, "summary")
    guest_service.refund_guest_quota(db_session, user.id, "summary")
    assert _used(db_session, user.id, "guest_summaries_used") == 0
    guest_service.consume_guest_quota(db_session, user, "summary")


def test_quota_is_noop_for_regular_users(db_session):
    user = _regular_user(db_session)
    for _ in range(3):
        guest_service.consume_guest_quota(db_session, user, "recommendation")
    guest_service.refund_guest_quota(db_session, user.id, "recommendation")
    assert _used(db_session, user.id, "guest_recommendations_used") == 0


# ── Playlist import ──────────────────────────────────────────────────────────


def _videos(n):
    return [
        {
            "video_id": f"vid{i:08d}",
            "title": f"Video {i}",
            "order_index": i,
            "duration": 10,
            "video_url": f"https://www.youtube.com/watch?v=vid{i:08d}",
        }
        for i in range(n)
    ]


@pytest.fixture()
def import_stubs(monkeypatch):
    """Point the background import at the test DB, stub YouTube/LLM, record the cap."""
    seen = {"max_videos": [], "fail": False}

    def playlist(url, max_videos=None):
        seen["max_videos"].append(max_videos)
        if seen["fail"]:
            raise RuntimeError("yt-dlp failed")
        return {"title": "Guest Playlist", "description": "", "videos": _videos(40)}

    monkeypatch.setattr("app.services.database.SessionLocal", TestingSessionLocal)
    monkeypatch.setattr("app.routes.playlists.get_cached_curriculum", lambda key: None)
    monkeypatch.setattr("app.services.redis_service.cache_curriculum", lambda *a, **k: None)
    monkeypatch.setattr("app.tasks.extract_video.extract_video_task", lambda vid, lid: None)
    monkeypatch.setattr("app.services.llm_service.generate_course_phases", lambda t, ts: [])
    monkeypatch.setattr("app.services.youtube_service.extract_playlist_info", playlist)
    return seen


def _extract(client, url=PLAYLIST_URL):
    return client.post("/api/playlists/extract", json={"youtube_url": url})


def test_guest_gets_one_capped_import(client, guest, db_session, import_stubs, monkeypatch):
    monkeypatch.setattr(settings, "GUEST_MAX_PLAYLIST_VIDEOS", 15)
    resp = _extract(client)
    assert resp.status_code == 202
    course = client.get(f"/api/courses/{resp.json()['id']}").json()
    assert course["import_status"] == "ready"
    assert len(course["lessons"]) == 15
    assert import_stubs["max_videos"] == [15]

    second = _extract(client, OTHER_PLAYLIST_URL)
    assert second.status_code == 403
    assert second.json()["detail"] == {
        "code": "guest_limit",
        "feature": "import",
        "message": "You've used your free demo playlist import. Sign up for full access — it's free.",
    }
    assert db_session.query(Course).count() == 1


def test_failed_guest_import_is_refunded(client, guest, db_session, import_stubs):
    import_stubs["fail"] = True
    resp = _extract(client)
    assert resp.status_code == 202
    assert client.get(f"/api/courses/{resp.json()['id']}").status_code == 404
    assert _used(db_session, guest["id"], "guest_imports_used") == 0

    import_stubs["fail"] = False
    assert _extract(client).status_code == 202
    assert _used(db_session, guest["id"], "guest_imports_used") == 1


def test_regular_imports_are_not_metered_or_capped(auth_client, db_session, import_stubs):
    assert _extract(auth_client).status_code == 202
    assert _extract(auth_client, OTHER_PLAYLIST_URL).status_code == 202
    assert import_stubs["max_videos"] == [None, None]
    assert db_session.query(Lesson).count() == 80


def test_playlist_cap_is_applied_even_if_extractor_ignores_it(db_session, monkeypatch):
    from app.services.playlist_import_service import import_playlist_into_course

    user = _regular_user(db_session)
    course = Course(title="t", created_by=user.id, import_status="processing")
    db_session.add(course)
    db_session.commit()
    monkeypatch.setattr(
        "app.services.youtube_service.extract_playlist_info",
        lambda url, max_videos=None: {"title": "P", "videos": _videos(30)},
    )
    monkeypatch.setattr("app.services.llm_service.generate_course_phases", lambda t, ts: [])
    assert len(import_playlist_into_course(db_session, course, PLAYLIST_URL, max_videos=5)) == 5


def test_youtube_service_honours_max_videos(monkeypatch):
    from app.services import youtube_service
    from tests.test_youtube_service import _FakeYDL

    monkeypatch.setattr(youtube_service.yt_dlp, "YoutubeDL", _FakeYDL)
    info = youtube_service.extract_playlist_info(PLAYLIST_URL, max_videos=15)
    assert len(info["videos"]) == 15
    assert _FakeYDL.seen_opts["playlistend"] == 15
    big = youtube_service.extract_playlist_info(PLAYLIST_URL, max_videos=10_000)
    assert len(big["videos"]) == 500


# ── Summaries ────────────────────────────────────────────────────────────────


def _lesson_for(db_session, user_id) -> int:
    course = Course(title="C", created_by=user_id)
    db_session.add(course)
    db_session.commit()
    lesson = Lesson(
        course_id=course.id,
        title="Lesson title",
        order_index=0,
        duration=100,
        video_url="https://www.youtube.com/watch?v=abc123def45",
    )
    db_session.add(lesson)
    db_session.commit()
    return lesson.id


@pytest.fixture()
def summary_stubs(monkeypatch):
    state = {"summary": "the summary"}
    monkeypatch.setattr(
        "app.services.youtube_service.get_transcript",
        lambda vid: Transcript([TranscriptSegment(0, 1000, TRANSCRIPT)], "en", True, "serpapi"),
    )
    monkeypatch.setattr("app.services.llm_service.generate_summary", lambda **kw: state["summary"])
    return state


def test_guest_gets_one_summary(client, guest, db_session, summary_stubs):
    lesson_id = _lesson_for(db_session, guest["id"])
    first = client.post(f"/api/lessons/{lesson_id}/generate-summary")
    assert first.status_code == 200
    assert first.json() == {"summary": "the summary"}

    second = client.post(f"/api/lessons/{lesson_id}/generate-summary")
    assert second.status_code == 403
    assert second.json()["detail"]["code"] == "guest_limit"
    assert second.json()["detail"]["feature"] == "summary"


def test_failed_guest_summary_is_refunded(client, guest, db_session, summary_stubs):
    lesson_id = _lesson_for(db_session, guest["id"])
    summary_stubs["summary"] = ""
    assert client.post(f"/api/lessons/{lesson_id}/generate-summary").status_code == 503
    assert _used(db_session, guest["id"], "guest_summaries_used") == 0

    summary_stubs["summary"] = "works now"
    assert client.post(f"/api/lessons/{lesson_id}/generate-summary").status_code == 200
    assert _used(db_session, guest["id"], "guest_summaries_used") == 1


def test_guest_summary_needs_course_access_first(client, guest, db_session, summary_stubs):
    other = _regular_user(db_session)
    lesson_id = _lesson_for(db_session, other.id)
    assert client.post(f"/api/lessons/{lesson_id}/generate-summary").status_code == 404
    assert _used(db_session, guest["id"], "guest_summaries_used") == 0


def test_regular_summaries_are_not_metered(client, db_session, summary_stubs):
    user = _regular_user(db_session)
    lesson_id = _lesson_for(db_session, user.id)
    client.headers["Authorization"] = f"Bearer {create_access_token({'sub': str(user.id)})}"
    for _ in range(3):
        assert client.post(f"/api/lessons/{lesson_id}/generate-summary").status_code == 200


# ── Recommendations ──────────────────────────────────────────────────────────


@pytest.fixture()
def rec_stubs(monkeypatch):
    state = {"cached": None, "result": {"playlist_url": "https://www.youtube.com/playlist?list=X"}}
    monkeypatch.setattr(
        "app.routes.recommendations.get_cached_curriculum", lambda key: state["cached"]
    )
    monkeypatch.setattr("app.routes.recommendations.cache_curriculum", lambda *a, **k: None)
    monkeypatch.setattr(
        "app.routes.recommendations.get_recommendation", lambda topic, level: state["result"]
    )
    return state


def _recommend(client, topic="python"):
    return client.get(f"/api/recommendations/?topic={topic}")


def test_guest_gets_one_recommendation_cached_ones_are_free(client, guest, db_session, rec_stubs):
    assert _recommend(client).status_code == 200
    second = _recommend(client, "rust")
    assert second.status_code == 403
    assert second.json()["detail"]["feature"] == "recommendation"

    rec_stubs["cached"] = {"playlist_url": "cached"}
    cached = _recommend(client, "go")
    assert cached.status_code == 200
    assert cached.json()["_cached"] is True
    assert _used(db_session, guest["id"], "guest_recommendations_used") == 1


@pytest.mark.parametrize(
    "result,status",
    [({"error": "x", "code": "unavailable"}, 503), ({"error": "x", "code": "not_configured"}, 424)],
)
def test_failed_guest_recommendation_is_refunded(
    client, guest, db_session, rec_stubs, result, status
):
    rec_stubs["result"] = result
    assert _recommend(client).status_code == status
    assert _used(db_session, guest["id"], "guest_recommendations_used") == 0


def test_crashing_guest_recommendation_is_refunded(client, guest, db_session, monkeypatch):
    monkeypatch.setattr("app.routes.recommendations.get_cached_curriculum", lambda key: None)

    def boom(topic, level):
        raise RuntimeError("boom")

    monkeypatch.setattr("app.routes.recommendations.get_recommendation", boom)
    with pytest.raises(RuntimeError):
        _recommend(client)
    assert _used(db_session, guest["id"], "guest_recommendations_used") == 0


def test_regular_recommendations_are_not_metered(auth_client, rec_stubs):
    for topic in ("python", "rust", "go"):
        assert _recommend(auth_client, topic).status_code == 200


# ── Cleanup ──────────────────────────────────────────────────────────────────


def _ago(**delta):
    return datetime.now(timezone.utc).replace(tzinfo=None) - timedelta(**delta)


def _populate(db, user, title):
    """A course with two lessons, progress with notes, a notification and stats."""
    course = Course(title=title, created_by=user.id)
    db.add(course)
    db.flush()
    lessons = [Lesson(course_id=course.id, title=f"{title} {i}", order_index=i) for i in range(2)]
    db.add_all(lessons)
    db.flush()
    db.add(Progress(user_id=user.id, lesson_id=lessons[0].id, completed=True, notes="<p>n</p>"))
    db.add(Notification(user_id=user.id, course_id=course.id, message="m", type="overdue"))
    db.add(UserStats(user_id=user.id))
    db.flush()
    return course, lessons


def _guest_user(db, email, created_at):
    user = User(email=email, password_hash="x", name="Guest", is_guest=True, created_at=created_at)
    db.add(user)
    db.flush()
    return user


def test_delete_expired_guests_removes_all_their_data_and_nothing_else(db_session):
    db = db_session
    old_guest = _guest_user(db, "guest-old@guest.youto.invalid", _ago(hours=25))
    fresh_guest = _guest_user(db, "guest-new@guest.youto.invalid", _ago(hours=1))
    regular = _regular_user(db, created_at=_ago(days=30))
    friend = _regular_user(db, email="friend@example.com")

    guest_course, guest_lessons = _populate(db, old_guest, "guest")
    fresh_course, _ = _populate(db, fresh_guest, "fresh")
    regular_course, regular_lessons = _populate(db, regular, "regular")

    # A regular user joined the old guest's course and has progress/notifications on it.
    db.add(
        CourseShare(
            token="t1", course_id=guest_course.id, owner_id=old_guest.id, friend_id=friend.id
        )
    )
    db.add(Progress(user_id=friend.id, lesson_id=guest_lessons[1].id))
    db.add(Notification(user_id=friend.id, course_id=guest_course.id, message="m", type="overdue"))
    # The old guest joined a regular user's course and has progress on it.
    db.add(
        CourseShare(
            token="t2", course_id=regular_course.id, owner_id=regular.id, friend_id=old_guest.id
        )
    )
    db.add(CourseShare(token="t3", course_id=regular_course.id, owner_id=regular.id))
    db.add(Progress(user_id=old_guest.id, lesson_id=regular_lessons[1].id))
    db.add(Notification(user_id=old_guest.id, course_id=regular_course.id, message="m", type="t"))
    db.commit()
    ids = {
        "old": old_guest.id,
        "fresh": fresh_guest.id,
        "regular": regular.id,
        "friend": friend.id,
        "guest_course": guest_course.id,
        "fresh_course": fresh_course.id,
        "regular_course": regular_course.id,
    }

    assert guest_service.delete_expired_guests(db, older_than_hours=24) == 1

    db.expire_all()
    assert {u.id for u in db.query(User)} == {ids["fresh"], ids["regular"], ids["friend"]}
    assert {c.id for c in db.query(Course)} == {ids["fresh_course"], ids["regular_course"]}
    assert db.query(Lesson).filter(Lesson.course_id == ids["guest_course"]).count() == 0
    assert db.query(Lesson).count() == 4
    assert {s.user_id for s in db.query(UserStats)} == {ids["fresh"], ids["regular"]}
    assert [s.token for s in db.query(CourseShare)] == ["t3"]
    assert {p.user_id for p in db.query(Progress)} == {ids["fresh"], ids["regular"]}
    assert db.query(Progress).filter(Progress.user_id == ids["regular"]).one().notes == "<p>n</p>"
    assert {n.user_id for n in db.query(Notification)} == {ids["fresh"], ids["regular"]}


def test_delete_expired_guests_without_guests_is_noop(db_session):
    _regular_user(db_session, created_at=_ago(days=3))
    assert guest_service.delete_expired_guests(db_session) == 0
    assert db_session.query(User).count() == 1


def test_delete_expired_guests_uses_ttl_setting(db_session, monkeypatch):
    _guest_user(db_session, "guest-a@guest.youto.invalid", _ago(hours=5))
    db_session.commit()
    monkeypatch.setattr(settings, "GUEST_TTL_HOURS", 6)
    assert guest_service.delete_expired_guests(db_session) == 0
    monkeypatch.setattr(settings, "GUEST_TTL_HOURS", 4)
    assert guest_service.delete_expired_guests(db_session) == 1


def test_retry_cron_removes_expired_guests(client, db_session, monkeypatch):
    from tests.test_playlists_and_cron import CRON_SECRET

    monkeypatch.setattr(settings, "CRON_SECRET", CRON_SECRET)
    monkeypatch.setattr("app.services.database.SessionLocal", TestingSessionLocal)
    monkeypatch.setattr("app.tasks.retry_extractions.retry_incomplete_extractions", lambda bg: 0)
    guest = _guest_user(db_session, "guest-b@guest.youto.invalid", _ago(days=2))
    _populate(db_session, guest, "g")
    db_session.commit()

    resp = client.post("/api/cron/retry-extractions", headers={"X-Cron-Secret": CRON_SECRET})
    assert resp.status_code == 200
    assert resp.json()["removed_guests"] == 1
    db_session.expire_all()
    assert db_session.query(User).count() == 0


def test_cleanup_task_failure_is_logged_not_raised(monkeypatch):
    from app.tasks.cleanup_guests import cleanup_expired_guests

    def boom(db):
        raise RuntimeError("db down")

    monkeypatch.setattr("app.services.database.SessionLocal", TestingSessionLocal)
    monkeypatch.setattr(guest_service, "delete_expired_guests", boom)
    assert cleanup_expired_guests() == 0
