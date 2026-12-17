"""Transcript fetching, storage, honest extraction status and the backfill command."""

import json
import os
import stat

import pytest
import yt_dlp

from app.models.course import Course
from app.models.lesson import Lesson
from app.models.transcript_segment import TranscriptSegment
from app.services import youtube_cookies, youtube_service
from app.services.youtube_service import (
    Transcript,
    TranscriptSegment as Seg,
    TranscriptUnavailable,
)
from tests.conftest import TestingSessionLocal

VIDEO = "abc123def45"


@pytest.fixture()
def task_db(monkeypatch):
    """Point background tasks and the backfill at the test database."""
    monkeypatch.setattr("app.services.database.SessionLocal", TestingSessionLocal)


def _lesson(db, user, **kwargs):
    course = Course(title="C", created_by=user.id)
    db.add(course)
    db.commit()
    fields = {
        "title": "Lesson",
        "order_index": kwargs.pop("order_index", 0),
        "description": "has one",
        "video_url": f"https://www.youtube.com/watch?v={VIDEO}&list=PL123",
        **kwargs,
    }
    lesson = Lesson(course_id=course.id, **fields)
    db.add(lesson)
    db.commit()
    return lesson


def _transcript(*texts, language="en", generated=True):
    segments = [Seg(i * 2000, 1500, t) for i, t in enumerate(texts)]
    return Transcript(segments, language, generated, "yt-dlp")


# --- Parsing -------------------------------------------------------------------------


def test_parse_json3_keeps_timestamps_and_drops_empty_events():
    data = {
        "events": [
            {"tStartMs": 0, "dDurationMs": 5000},  # window setup, no text
            {
                "tStartMs": 1200,
                "dDurationMs": 2300,
                "segs": [{"utf8": "hello "}, {"utf8": "world"}],
            },
            {"tStartMs": 3400, "dDurationMs": 100, "aAppend": 1, "segs": [{"utf8": "\n"}]},
            {"tStartMs": 61000, "dDurationMs": 1000, "segs": [{"utf8": "line\nbreak  here"}]},
        ]
    }
    assert youtube_service.parse_json3_events(data) == [
        Seg(1200, 2300, "hello world"),
        Seg(61000, 1000, "line break here"),
    ]


def _track(url):
    return [{"ext": "vtt", "url": url + ".vtt"}, {"ext": "json3", "url": url}]


def test_pick_track_prefers_english_written_by_a_person():
    info = {
        "subtitles": {"live_chat": _track("chat"), "en-GB": _track("manual-gb")},
        "automatic_captions": {"en": _track("auto-en"), "en-orig": _track("auto-orig")},
    }
    assert youtube_service._pick_json3_track(info) == ("en-GB", False, "manual-gb")


def test_pick_track_falls_back_to_automatic_english_then_original_language():
    auto_en = {"automatic_captions": {"en-orig": _track("orig"), "en": _track("en")}}
    assert youtube_service._pick_json3_track(auto_en) == ("en", True, "orig")

    hindi = {"automatic_captions": {"hi-orig": _track("hi"), "fr": _track("fr")}}
    assert youtube_service._pick_json3_track(hindi) == ("hi", True, "hi")

    assert youtube_service._pick_json3_track({"subtitles": {"live_chat": _track("c")}}) is None


@pytest.mark.parametrize(
    "message,reason",
    [
        ("[youtube] x: Sign in to confirm you're not a bot. Use --cookies", "blocked"),
        ("HTTP Error 429: Too Many Requests", "blocked"),
        ("This content isn't available, try again later. rate-limited", "blocked"),
        ("[youtube] x: Video unavailable. This video is private", "video_unavailable"),
        ("[youtube] x: Private video. Sign in if you've been granted access", "video_unavailable"),
        ("Unable to download webpage: timed out", "error"),
    ],
)
def test_classify_ytdlp_errors(message, reason):
    assert youtube_service._classify_ytdlp_error(message) == reason


# --- Fetchers ------------------------------------------------------------------------


class _FakeYDL:
    """Stands in for yt_dlp.YoutubeDL; records the options it was built with."""

    instances = []
    info = {}
    error = None
    body = b""

    def __init__(self, opts):
        self.opts = opts
        _FakeYDL.instances.append(self)

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def extract_info(self, url, download):
        assert download is False
        if _FakeYDL.error:
            raise _FakeYDL.error
        return _FakeYDL.info

    signed_in = True

    def get_info_extractor(self, key):
        assert key == "Youtube"

        class _IE:
            is_authenticated = _FakeYDL.signed_in

        return _IE()

    def urlopen(self, url):
        import io

        self.opened = url
        return io.BytesIO(_FakeYDL.body)


@pytest.fixture()
def fake_ydl(monkeypatch):
    _FakeYDL.instances, _FakeYDL.info, _FakeYDL.error, _FakeYDL.body = [], {}, None, b""
    _FakeYDL.signed_in = True
    monkeypatch.setattr(youtube_service.yt_dlp, "YoutubeDL", _FakeYDL)
    return _FakeYDL


def test_ytdlp_fetch_returns_timestamped_segments(fake_ydl):
    fake_ydl.info = {"automatic_captions": {"en": _track("https://captions")}}
    fake_ydl.body = json.dumps(
        {"events": [{"tStartMs": 500, "dDurationMs": 900, "segs": [{"utf8": "hi"}]}]}
    ).encode()

    result = youtube_service._fetch_with_ytdlp(VIDEO)

    assert result == Transcript([Seg(500, 900, "hi")], "en", True, "yt-dlp")
    assert fake_ydl.instances[0].opened == "https://captions"
    assert fake_ydl.instances[0].opts["ignore_no_formats_error"] is True


def test_ytdlp_bot_wall_is_reported_as_blocked(fake_ydl):
    fake_ydl.error = yt_dlp.utils.DownloadError(
        "ERROR: [youtube] abc: Sign in to confirm you're not a bot."
    )
    with pytest.raises(TranscriptUnavailable) as caught:
        youtube_service._fetch_with_ytdlp(VIDEO)
    assert caught.value.reason == "blocked"
    assert not caught.value.permanent


def test_ytdlp_without_captions_is_permanent(fake_ydl):
    fake_ydl.info = {"title": "silent film"}
    with pytest.raises(TranscriptUnavailable) as caught:
        youtube_service._fetch_with_ytdlp(VIDEO)
    assert caught.value.reason == "no_captions"
    assert caught.value.permanent


def test_ytdlp_signed_out_answer_without_captions_is_not_final(fake_ydl, monkeypatch):
    """Regression: a signed-out client offers no captions; that isn't "no captions"."""
    fake_ydl.info = {"title": "has captions really"}
    fake_ydl.signed_in = False

    monkeypatch.setattr(youtube_service, "ydl_cookie_options", _cookie_opts({"cookiefile": "c"}))
    with pytest.raises(TranscriptUnavailable) as caught:
        youtube_service._fetch_with_ytdlp(VIDEO)
    assert caught.value.reason == "blocked"  # the cookies aren't a signed-in session

    monkeypatch.setattr(youtube_service, "ydl_cookie_options", _cookie_opts({}))
    with pytest.raises(TranscriptUnavailable) as caught:
        youtube_service._fetch_with_ytdlp(VIDEO)
    assert caught.value.reason == "error"
    assert not caught.value.permanent


def _cookie_opts(opts):
    import contextlib

    @contextlib.contextmanager
    def fake():
        yield opts

    return fake


class _FakeSnippet:
    def __init__(self, text, start, duration):
        self.text, self.start, self.duration = text, start, duration


class _FakeFetched:
    language_code = "en"
    is_generated = False
    snippets = [
        _FakeSnippet("first", 0.0, 1.5),
        _FakeSnippet("  ", 1.5, 1.0),
        _FakeSnippet("second", 2.25, 1.0),
    ]


class _FakeTranscriptEntry:
    is_translatable = True

    def fetch(self):
        return _FakeFetched()


def _fake_transcript_api(monkeypatch, list_result=None, error=None):
    import youtube_transcript_api

    class FakeApi:
        def list(self, video_id):
            if error:
                raise error
            return list_result

    monkeypatch.setattr(youtube_transcript_api, "YouTubeTranscriptApi", FakeApi)


def test_transcript_api_fetch_keeps_timestamps(monkeypatch):
    class Listing:
        def find_transcript(self, codes):
            assert "en" in codes
            return _FakeTranscriptEntry()

    _fake_transcript_api(monkeypatch, list_result=Listing())
    result = youtube_service._fetch_with_transcript_api(VIDEO)
    assert result.segments == [Seg(0, 1500, "first"), Seg(2250, 1000, "second")]
    assert (result.language, result.is_generated) == ("en", False)


@pytest.mark.parametrize(
    "error_name,reason",
    [
        ("RequestBlocked", "blocked"),
        ("IpBlocked", "blocked"),
        ("TranscriptsDisabled", "no_captions"),
        ("VideoUnavailable", "video_unavailable"),
    ],
)
def test_transcript_api_errors_are_classified(monkeypatch, error_name, reason):
    import youtube_transcript_api

    error = getattr(youtube_transcript_api, error_name)(VIDEO)
    _fake_transcript_api(monkeypatch, error=error)
    with pytest.raises(TranscriptUnavailable) as caught:
        youtube_service._fetch_with_transcript_api(VIDEO)
    assert caught.value.reason == reason


def test_get_transcript_tries_ytdlp_first_when_cookies_are_set(monkeypatch):
    calls = []

    def ytdlp(video_id):
        calls.append("yt-dlp")
        return _transcript("ok")

    def api(video_id):
        calls.append("api")
        raise AssertionError("not reached")

    monkeypatch.setattr(youtube_service, "_fetch_with_ytdlp", ytdlp)
    monkeypatch.setattr(youtube_service, "_fetch_with_transcript_api", api)
    monkeypatch.setattr(youtube_service, "cookies_configured", lambda: True)
    assert youtube_service.get_transcript(VIDEO).text == "ok"
    assert calls == ["yt-dlp"]


def test_get_transcript_prefers_a_definite_no_captions_over_blocked(monkeypatch):
    def blocked(video_id):
        raise TranscriptUnavailable("blocked", "RequestBlocked from YouTube")

    def none(video_id):
        raise TranscriptUnavailable("no_captions", "The video has no captions")

    monkeypatch.setattr(youtube_service, "cookies_configured", lambda: False)
    monkeypatch.setattr(youtube_service, "_fetch_with_transcript_api", blocked)
    monkeypatch.setattr(youtube_service, "_fetch_with_ytdlp", none)
    with pytest.raises(TranscriptUnavailable) as caught:
        youtube_service.get_transcript(VIDEO)
    assert caught.value.reason == "no_captions"
    assert youtube_service.get_captions(VIDEO) == ""


# --- Cookies -------------------------------------------------------------------------


@pytest.fixture()
def cookie_env(tmp_path, monkeypatch):
    monkeypatch.setattr(youtube_cookies.tempfile, "gettempdir", lambda: str(tmp_path / "tmp"))
    os.makedirs(tmp_path / "tmp")
    monkeypatch.setattr(youtube_cookies, "_copied_from_mtime", None)
    monkeypatch.setattr(youtube_cookies, "_warned_missing", False)
    return tmp_path


def test_no_cookie_options_when_unset_or_missing(cookie_env, monkeypatch):
    monkeypatch.setattr(youtube_cookies.settings, "YOUTUBE_COOKIES_PATH", "")
    with youtube_cookies.ydl_cookie_options() as opts:
        assert opts == {}
    monkeypatch.setattr(
        youtube_cookies.settings, "YOUTUBE_COOKIES_PATH", str(cookie_env / "missing.txt")
    )
    with youtube_cookies.ydl_cookie_options() as opts:
        assert opts == {}
    assert youtube_cookies.cookies_configured() is False


def test_cookies_are_copied_to_a_private_writable_file(cookie_env, monkeypatch):
    source = cookie_env / "youtube_cookies.txt"
    source.write_text("# Netscape HTTP Cookie File\nv1\n")
    os.chmod(source, 0o400)  # read-only, like the mounted file
    monkeypatch.setattr(youtube_cookies.settings, "YOUTUBE_COOKIES_PATH", str(source))

    with youtube_cookies.ydl_cookie_options() as opts:
        copy = opts["cookiefile"]
        assert copy != str(source)
        assert stat.S_IMODE(os.stat(copy).st_mode) == 0o600
        with open(copy, "a") as f:  # yt-dlp saving rotated cookies
            f.write("rotated\n")

    # The working copy keeps the rotated cookies; the source is untouched.
    with youtube_cookies.ydl_cookie_options() as opts:
        assert open(opts["cookiefile"]).read().endswith("rotated\n")
    assert source.read_text() == "# Netscape HTTP Cookie File\nv1\n"

    # A newly uploaded file replaces the working copy.
    os.chmod(source, 0o600)
    source.write_text("# Netscape HTTP Cookie File\nv2\n")
    os.utime(source, (1, 2_000_000_000))
    with youtube_cookies.ydl_cookie_options() as opts:
        assert open(opts["cookiefile"]).read().endswith("v2\n")


# --- Extraction task -----------------------------------------------------------------


def _segments(db, lesson_id):
    return (
        db.query(TranscriptSegment)
        .filter(TranscriptSegment.lesson_id == lesson_id)
        .order_by(TranscriptSegment.position)
        .all()
    )


def test_extract_saves_timestamped_segments(task_db, db_session, test_user, monkeypatch):
    from app.tasks.extract_video import extract_video_task

    lesson = _lesson(db_session, test_user)
    monkeypatch.setattr(
        "app.services.youtube_service.get_transcript",
        lambda vid: _transcript("one", "two", language="en-GB", generated=False),
    )
    extract_video_task(VIDEO, lesson.id)
    # Fetching again replaces the segments instead of colliding with them.
    monkeypatch.setattr(
        "app.services.youtube_service.get_transcript", lambda vid: _transcript("uno")
    )
    extract_video_task(VIDEO, lesson.id)

    db_session.expire_all()
    row = db_session.get(Lesson, lesson.id)
    assert row.extraction_status == "completed"
    assert row.extraction_error is None
    assert row.transcript == "uno"
    assert (row.transcript_language, row.transcript_is_generated) == ("en", True)
    assert [(s.position, s.start_ms, s.text) for s in _segments(db_session, lesson.id)] == [
        (0, 0, "uno")
    ]


def test_extract_without_captions_is_not_marked_completed(
    task_db, db_session, test_user, monkeypatch
):
    """Regression: lessons were marked "completed" even when no transcript came back."""
    from app.tasks.extract_video import extract_video_task

    lesson = _lesson(db_session, test_user)

    def no_captions(video_id):
        raise TranscriptUnavailable("no_captions", "The video has no captions")

    monkeypatch.setattr("app.services.youtube_service.get_transcript", no_captions)
    extract_video_task(VIDEO, lesson.id)

    db_session.expire_all()
    row = db_session.get(Lesson, lesson.id)
    assert row.extraction_status == "no_transcript"
    assert row.extraction_error == "no_captions: The video has no captions"
    assert row.transcript is None


def test_extract_blocked_is_retried_then_fails(task_db, db_session, test_user, monkeypatch):
    from app.tasks.extract_video import extract_video_task

    lesson = _lesson(db_session, test_user)

    def blocked(video_id):
        raise TranscriptUnavailable("blocked", "Sign in to confirm you're not a bot")

    monkeypatch.setattr("app.services.youtube_service.get_transcript", blocked)
    extract_video_task(VIDEO, lesson.id)
    db_session.expire_all()
    row = db_session.get(Lesson, lesson.id)
    assert row.extraction_status == "pending_retry"
    assert row.extraction_error.startswith("blocked: ")

    extract_video_task(VIDEO, lesson.id)
    extract_video_task(VIDEO, lesson.id)
    db_session.expire_all()
    assert db_session.get(Lesson, lesson.id).extraction_status == "failed"


def test_deleting_a_course_deletes_its_segments(task_db, db_session, test_user, monkeypatch):
    from app.tasks.extract_video import extract_video_task

    lesson = _lesson(db_session, test_user)
    monkeypatch.setattr(
        "app.services.youtube_service.get_transcript", lambda vid: _transcript("a", "b")
    )
    extract_video_task(VIDEO, lesson.id)
    db_session.expire_all()
    db_session.delete(db_session.get(Course, lesson.course_id))
    db_session.commit()
    assert db_session.query(TranscriptSegment).count() == 0


def test_retry_cron_parses_video_ids_from_playlist_urls(task_db, db_session, test_user):
    from app.tasks.retry_extractions import retry_incomplete_extractions

    lesson = _lesson(
        db_session, test_user, extraction_status="pending_retry", extraction_attempts=1
    )

    class Tasks:
        added = []

        def add_task(self, fn, *args):
            self.added.append(args)

    tasks = Tasks()
    assert retry_incomplete_extractions(tasks) == 1
    # One paced run for all lessons, not a task per lesson.
    assert tasks.added == [([(VIDEO, lesson.id)],)]


# --- Backfill ------------------------------------------------------------------------


def test_backfill_picks_lessons_without_segments(task_db, db_session, test_user, monkeypatch):
    from app.tasks import backfill_transcripts as backfill

    todo = _lesson(db_session, test_user, extraction_status="completed", extraction_attempts=3)
    _lesson(db_session, test_user, extraction_status="no_transcript")
    _lesson(db_session, test_user, extraction_status="processing")
    done = _lesson(db_session, test_user, extraction_status="completed")
    db_session.add(
        TranscriptSegment(lesson_id=done.id, position=0, start_ms=0, duration_ms=1, text="x")
    )
    db_session.commit()

    fetched = []

    def transcript(video_id):
        fetched.append(video_id)
        return _transcript("hello")

    monkeypatch.setattr("app.services.youtube_service.get_transcript", transcript)
    counts = backfill.backfill_transcripts(limit=10, sleep=lambda s: None)

    assert counts["completed"] == 1 and fetched == [VIDEO]
    db_session.expire_all()
    row = db_session.get(Lesson, todo.id)
    assert row.transcript == "hello"
    assert row.extraction_attempts == 1  # budget was reset before the attempt

    with_no_transcript = backfill.lessons_without_segments(db_session, 10, True)
    assert len(with_no_transcript) == 1  # only the no_transcript lesson is left


def test_backfill_stops_when_youtube_keeps_blocking(task_db, db_session, test_user, monkeypatch):
    from app.tasks import backfill_transcripts as backfill

    for i in range(5):
        _lesson(db_session, test_user, order_index=i)

    def blocked(video_id):
        raise TranscriptUnavailable("blocked", "Sign in to confirm you're not a bot")

    monkeypatch.setattr("app.services.youtube_service.get_transcript", blocked)
    pauses = []
    counts = backfill.backfill_transcripts(
        limit=10, delay_seconds=7, stop_after_blocked=2, sleep=pauses.append
    )

    assert counts["blocked"] == 2
    assert pauses == [7]


# --- Cookie expiry alert -------------------------------------------------------------


def _attempt(db, user, status, error=None, hours_ago=1):
    from datetime import datetime, timedelta, timezone

    started = datetime.now(timezone.utc) - timedelta(hours=hours_ago)
    return _lesson(
        db, user, extraction_status=status, extraction_error=error, processing_started_at=started
    )


def test_health_flags_cookies_when_most_attempts_are_blocked(task_db, db_session, test_user):
    from app.tasks.retry_extractions import transcript_health

    for _ in range(3):
        _attempt(db_session, test_user, "pending_retry", "blocked: not a bot")
    _attempt(db_session, test_user, "completed")
    _attempt(db_session, test_user, "failed", "blocked: old", hours_ago=30)  # too old

    assert transcript_health() == {
        "blocked_24h": 3,
        "completed_24h": 1,
        "cookies_need_replacing": True,
    }


def test_health_ignores_a_few_blocked_videos_among_successes(task_db, db_session, test_user):
    from app.tasks.retry_extractions import transcript_health

    for _ in range(3):
        _attempt(db_session, test_user, "failed", "blocked: age-restricted")
    for _ in range(4):
        _attempt(db_session, test_user, "completed")
    _attempt(db_session, test_user, "no_transcript", "no_captions: none")

    assert transcript_health()["cookies_need_replacing"] is False


def test_retry_cron_reports_transcript_health(task_db, client, db_session, test_user, monkeypatch):
    from app.config import settings

    monkeypatch.setattr(settings, "CRON_SECRET", "cron-secret-for-tests-0123456789")
    monkeypatch.setattr("app.tasks.retry_extractions.retry_incomplete_extractions", lambda bg: 0)
    _attempt(db_session, test_user, "completed")

    resp = client.post(
        "/api/cron/retry-extractions",
        headers={"X-Cron-Secret": "cron-secret-for-tests-0123456789"},
    )
    assert resp.status_code == 200
    assert resp.json()["transcripts"] == {
        "blocked_24h": 0,
        "completed_24h": 1,
        "cookies_need_replacing": False,
    }


# --- Paced fetching (imports and the retry cron) ---------------------------------------


def _fake_extract(monkeypatch, outcomes, calls):
    """Stub extract_video_task: each call writes the next outcome onto the lesson."""
    from app.tasks import extract_video

    results = iter(outcomes)

    def fake(video_id, lesson_id):
        calls.append(lesson_id)
        status, error = next(results)
        db = TestingSessionLocal()
        try:
            lesson = db.get(Lesson, lesson_id)
            lesson.extraction_status, lesson.extraction_error = status, error
            db.commit()
        finally:
            db.close()

    monkeypatch.setattr(extract_video, "extract_video_task", fake)


BLOCKED = ("pending_retry", "blocked: The cookies file is not a signed-in YouTube session")


def test_paced_fetching_waits_between_videos(task_db, db_session, test_user, monkeypatch):
    from app.tasks.extract_video import extract_videos_paced

    ids = [_lesson(db_session, test_user, order_index=i).id for i in range(3)]
    calls, sleeps = [], []
    _fake_extract(
        monkeypatch, [("completed", None), ("no_transcript", "no_captions: x"), BLOCKED], calls
    )
    counts = extract_videos_paced(
        [(VIDEO, i) for i in ids], delay_seconds=7, stop_after_blocked=3, sleep=sleeps.append
    )
    assert calls == ids
    assert sleeps == [7, 7], "a pause between videos, none before the first"
    assert counts == {
        "completed": 1,
        "no_transcript": 1,
        "blocked": 1,
        "other": 0,
        "not_started": 0,
    }


def test_paced_fetching_stops_after_blocked_in_a_row(task_db, db_session, test_user, monkeypatch):
    from app.tasks.extract_video import extract_videos_paced

    ids = [_lesson(db_session, test_user, order_index=i).id for i in range(6)]
    calls = []
    # A success resets the streak; then three blocked in a row stop the run.
    _fake_extract(monkeypatch, [BLOCKED, ("completed", None), BLOCKED, BLOCKED, BLOCKED], calls)
    counts = extract_videos_paced(
        [(VIDEO, i) for i in ids], delay_seconds=0, stop_after_blocked=3, sleep=lambda s: None
    )
    assert calls == ids[:5]
    assert counts["blocked"] == 4
    assert counts["not_started"] == 1
    db_session.expire_all()
    assert db_session.get(Lesson, ids[5]).extraction_status == "pending", "left for the cron"


def test_paced_fetching_never_stops_when_disabled(task_db, db_session, test_user, monkeypatch):
    from app.tasks.extract_video import extract_videos_paced

    ids = [_lesson(db_session, test_user, order_index=i).id for i in range(4)]
    calls = []
    _fake_extract(monkeypatch, [BLOCKED] * 4, calls)
    extract_videos_paced(
        [(VIDEO, i) for i in ids], delay_seconds=0, stop_after_blocked=0, sleep=lambda s: None
    )
    assert calls == ids


def test_import_fetches_transcripts_paced(monkeypatch):
    from app.tasks import import_playlist as task_module

    seen = {}

    class FakeCourse:
        id = 1

    monkeypatch.setattr(
        "app.services.playlist_import_service.import_playlist_into_course",
        lambda db, course, url, max_videos=None: [("v1", 11), ("v2", 12)],
    )
    monkeypatch.setattr("app.services.redis_service.cache_curriculum", lambda *a, **k: None)
    monkeypatch.setattr(
        "app.tasks.extract_video.extract_videos_paced", lambda videos: seen.setdefault("v", videos)
    )

    class FakeQuery:
        def filter(self, *a):
            return self

        def first(self):
            return FakeCourse()

    class FakeDB:
        def query(self, model):
            return FakeQuery()

        def commit(self):
            pass

        def close(self):
            pass

    monkeypatch.setattr("app.services.database.SessionLocal", FakeDB)
    task_module.import_playlist_task(1, "https://www.youtube.com/playlist?list=PL1", "key")
    assert seen["v"] == [("v1", 11), ("v2", 12)]
