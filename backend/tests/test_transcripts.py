"""Transcripts from the transcript APIs, fetched on demand, plus metadata extraction,
the retry cron and the backfill command."""

import pytest

from app.models.course import Course
from app.models.lesson import Lesson
from app.models.transcript_segment import TranscriptSegment
from app.services import transcript_providers, transcript_service, youtube_service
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


@pytest.fixture()
def api_keys(monkeypatch):
    monkeypatch.setattr(transcript_providers.settings, "SERPAPI_API_KEY", "serp-key")
    monkeypatch.setattr(transcript_providers.settings, "SUPADATA_API_KEY", "supa-key")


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
    return Transcript(segments, language, generated, "serpapi")


class _Resp:
    def __init__(self, status_code, body=None):
        self.status_code = status_code
        self._body = body

    def json(self):
        if self._body is None:
            raise ValueError("no json")
        return self._body


@pytest.fixture()
def http(monkeypatch):
    """Fake HTTP: answers per host from queued responses; requests are recorded."""
    state = {"serpapi": [], "supadata": [], "calls": []}

    def fake_get(url, **kwargs):
        host = "serpapi" if "serpapi" in url else "supadata"
        state["calls"].append((host, kwargs))
        return state[host].pop(0)

    monkeypatch.setattr(transcript_providers, "_get", fake_get)
    return state


SERP_OK = {
    "transcript": [
        {"start_ms": 0, "end_ms": 1500, "snippet": "  hello   world ", "start_time_text": "0:00"},
        {"start_ms": 1500, "end_ms": 4000, "snippet": "", "start_time_text": "0:01"},
        {"start_ms": 4000, "end_ms": 6000, "snippet": "second line", "start_time_text": "0:04"},
    ]
}


# --- SerpApi -----------------------------------------------------------------------


def test_serpapi_returns_timestamped_segments(api_keys, http):
    http["serpapi"] = [_Resp(200, SERP_OK)]
    result = transcript_providers.fetch_from_serpapi(VIDEO)
    assert result.segments == [Seg(0, 1500, "hello world"), Seg(4000, 2000, "second line")]
    assert (result.language, result.source) == ("en", "serpapi")
    params = http["calls"][0][1]["params"]
    assert params["engine"] == "youtube_video_transcript"
    assert params["v"] == VIDEO
    assert params["api_key"] == "serp-key"


def test_serpapi_falls_back_to_the_best_available_track(api_keys, http):
    http["serpapi"] = [
        _Resp(
            200,
            {
                "error": "No transcript for en",
                "available_transcripts": [
                    {"language_code": "de", "type": None},
                    {"language_code": "en", "type": "asr"},
                ],
            },
        ),
        _Resp(200, SERP_OK),
    ]
    result = transcript_providers.fetch_from_serpapi(VIDEO)
    assert result.is_generated is True
    second = http["calls"][1][1]["params"]
    assert (second["language_code"], second["type"]) == ("en", "asr")


@pytest.mark.parametrize(
    "response, reason",
    [
        (_Resp(429, {"error": "Your account has run out of searches."}), "quota"),
        (_Resp(401, {"error": "Invalid API key"}), "error"),
        (_Resp(200, {"error": "This video has no transcript."}), "no_captions"),
        (_Resp(503, {"error": "Something failed"}), "error"),
    ],
)
def test_serpapi_errors_are_classified(api_keys, http, response, reason):
    http["serpapi"] = [response]
    with pytest.raises(TranscriptUnavailable) as caught:
        transcript_providers.fetch_from_serpapi(VIDEO)
    assert caught.value.reason == reason


# --- Supadata ----------------------------------------------------------------------


def test_supadata_returns_timestamped_segments(api_keys, http):
    http["supadata"] = [
        _Resp(
            200,
            {
                "lang": "en",
                "content": [
                    {"text": "first", "offset": 100, "duration": 900, "lang": "en"},
                    {"text": " ", "offset": 1000, "duration": 500, "lang": "en"},
                ],
            },
        )
    ]
    result = transcript_providers.fetch_from_supadata(VIDEO)
    assert result.segments == [Seg(100, 900, "first")]
    assert result.is_generated is None
    call = http["calls"][0][1]
    assert call["headers"] == {"x-api-key": "supa-key"}
    assert call["params"]["mode"] == "native", "never pay for AI-generated transcripts"


@pytest.mark.parametrize(
    "status, reason",
    [(429, "quota"), (206, "no_captions"), (404, "video_unavailable"), (401, "error")],
)
def test_supadata_errors_are_classified(api_keys, http, status, reason):
    http["supadata"] = [_Resp(status, {"error": "x"})]
    with pytest.raises(TranscriptUnavailable) as caught:
        transcript_providers.fetch_from_supadata(VIDEO)
    assert caught.value.reason == reason


# --- Both --------------------------------------------------------------------------


def test_supadata_is_the_backup_when_serpapi_is_out_of_quota(api_keys, http):
    http["serpapi"] = [_Resp(429, {})]
    http["supadata"] = [_Resp(200, {"lang": "en", "content": [{"text": "x", "offset": 0}]})]
    assert youtube_service.get_transcript(VIDEO).source == "supadata"


def test_no_captions_from_serpapi_doesnt_spend_supadata_credit(api_keys, http):
    http["serpapi"] = [_Resp(200, {"error": "No transcript"})]
    with pytest.raises(TranscriptUnavailable) as caught:
        youtube_service.get_transcript(VIDEO)
    assert caught.value.reason == "no_captions"
    assert [host for host, _ in http["calls"]] == ["serpapi"]


def test_every_api_out_of_quota_is_quota(api_keys, http):
    http["serpapi"] = [_Resp(429, {})]
    http["supadata"] = [_Resp(429, {})]
    with pytest.raises(TranscriptUnavailable) as caught:
        youtube_service.get_transcript(VIDEO)
    assert caught.value.reason == "quota"


def test_without_api_keys_nothing_is_called(http):
    with pytest.raises(TranscriptUnavailable) as caught:
        youtube_service.get_transcript(VIDEO)
    assert caught.value.reason == "error"
    assert http["calls"] == []


# --- On-demand fetching ------------------------------------------------------------


def _segments(db, lesson_id):
    db.expire_all()
    return [
        (s.position, s.start_ms, s.text)
        for s in db.query(TranscriptSegment)
        .filter(TranscriptSegment.lesson_id == lesson_id)
        .order_by(TranscriptSegment.position)
    ]


def test_ensure_transcript_fetches_once_and_saves_segments(db_session, test_user, monkeypatch):
    calls = []
    monkeypatch.setattr(
        youtube_service, "get_transcript", lambda vid: calls.append(vid) or _transcript("a", "b")
    )
    lesson = _lesson(db_session, test_user, extraction_status="completed")
    assert transcript_service.ensure_transcript(db_session, lesson.id) == "a b"
    assert transcript_service.ensure_transcript(db_session, lesson.id) == "a b"
    assert calls == [VIDEO], "the saved transcript is reused"
    assert _segments(db_session, lesson.id) == [(0, 0, "a"), (1, 2000, "b")]
    row = db_session.get(Lesson, lesson.id)
    assert (row.transcript_language, row.transcript_is_generated) == ("en", True)


def test_api_no_captions_verdict_is_remembered(db_session, test_user, monkeypatch, api_keys):
    calls = []

    def none(vid):
        calls.append(vid)
        raise TranscriptUnavailable("no_captions", "SerpApi: No transcript")

    monkeypatch.setattr(youtube_service, "get_transcript", none)
    lesson = _lesson(db_session, test_user)
    for _ in range(2):
        with pytest.raises(TranscriptUnavailable):
            transcript_service.ensure_transcript(db_session, lesson.id)
    assert calls == [VIDEO]
    db_session.expire_all()
    row = db_session.get(Lesson, lesson.id)
    assert row.extraction_status == "no_transcript"
    assert transcript_service.transcript_obtainable(row) is False


def test_quota_errors_are_not_remembered(db_session, test_user, monkeypatch, api_keys):
    def quota(vid):
        raise TranscriptUnavailable("quota", "Every transcript API is out of quota")

    monkeypatch.setattr(youtube_service, "get_transcript", quota)
    lesson = _lesson(db_session, test_user, extraction_status="completed")
    with pytest.raises(TranscriptUnavailable):
        transcript_service.ensure_transcript(db_session, lesson.id)
    db_session.expire_all()
    row = db_session.get(Lesson, lesson.id)
    assert row.extraction_status == "completed"
    assert transcript_service.transcript_obtainable(row) is True


def test_old_youtube_no_transcript_marks_are_retried(db_session, test_user, api_keys):
    # Marked by the old direct-from-YouTube fetchers, which servers can't trust.
    lesson = _lesson(
        db_session,
        test_user,
        extraction_status="no_transcript",
        extraction_error="no_captions: The video has no captions",
    )
    assert transcript_service.transcript_obtainable(lesson) is True


def test_deleting_a_course_deletes_its_segments(db_session, test_user, monkeypatch):
    lesson = _lesson(db_session, test_user)
    monkeypatch.setattr(youtube_service, "get_transcript", lambda vid: _transcript("a", "b"))
    transcript_service.ensure_transcript(db_session, lesson.id)
    db_session.expire_all()
    db_session.delete(db_session.get(Course, lesson.course_id))
    db_session.commit()
    assert db_session.query(TranscriptSegment).count() == 0


# --- Metadata task, imports and the retry cron -------------------------------------


def test_extract_task_fills_description_without_fetching_transcripts(
    task_db, db_session, test_user, monkeypatch
):
    from app.tasks.extract_video import extract_video_task

    monkeypatch.setattr(
        youtube_service,
        "get_transcript",
        lambda vid: pytest.fail("imports must not spend transcript quota"),
    )
    monkeypatch.setattr(
        "app.services.youtube_service.extract_video_metadata",
        lambda url: {"description": "from metadata"},
    )
    lesson = _lesson(db_session, test_user, description=None)
    extract_video_task(VIDEO, lesson.id)
    db_session.expire_all()
    row = db_session.get(Lesson, lesson.id)
    assert (row.description, row.extraction_status, row.transcript) == (
        "from metadata",
        "completed",
        None,
    )


def test_paced_runner_waits_between_videos(task_db, db_session, test_user, monkeypatch):
    from app.tasks import extract_video

    calls, sleeps = [], []
    monkeypatch.setattr(extract_video, "extract_video_task", lambda vid, lid: calls.append(lid))
    count = extract_video.extract_videos_paced(
        [(VIDEO, 1), (VIDEO, 2), (VIDEO, 3)], delay_seconds=2, sleep=sleeps.append
    )
    assert (count, calls, sleeps) == (3, [1, 2, 3], [2, 2])


def test_import_runs_metadata_paced(monkeypatch):
    from app.tasks import import_playlist as task_module

    seen = {}

    class FakeCourse:
        id = 1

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

    monkeypatch.setattr(
        "app.services.playlist_import_service.import_playlist_into_course",
        lambda db, course, url, max_videos=None: [("v1", 11), ("v2", 12)],
    )
    monkeypatch.setattr("app.services.redis_service.cache_curriculum", lambda *a, **k: None)
    monkeypatch.setattr(
        "app.tasks.extract_video.extract_videos_paced", lambda videos: seen.setdefault("v", videos)
    )
    monkeypatch.setattr("app.services.database.SessionLocal", FakeDB)
    task_module.import_playlist_task(1, "https://www.youtube.com/playlist?list=PL1", "key")
    assert seen["v"] == [("v1", 11), ("v2", 12)]


def test_retry_cron_queues_one_paced_run(task_db, db_session, test_user):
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
    # Video IDs are parsed from playlist-style URLs; one run for all lessons.
    assert tasks.added == [([(VIDEO, lesson.id)],)]


# --- Backfill ----------------------------------------------------------------------


def test_backfill_skips_lessons_with_a_transcript_or_api_verdict(
    task_db, db_session, test_user, monkeypatch
):
    from app.tasks import backfill_transcripts as backfill

    todo = _lesson(db_session, test_user, extraction_status="completed")
    _lesson(db_session, test_user, transcript="already here")
    _lesson(
        db_session,
        test_user,
        extraction_status="no_transcript",
        extraction_error="no_captions: SerpApi: No transcript",
    )
    old_mark = _lesson(
        db_session,
        test_user,
        extraction_status="no_transcript",
        extraction_error="no_captions: The video has no captions",
    )
    calls, sleeps = [], []
    monkeypatch.setattr(
        youtube_service, "get_transcript", lambda vid: calls.append(vid) or _transcript("x")
    )
    counts = backfill.backfill_transcripts(limit=10, delay_seconds=75, sleep=sleeps.append)
    assert counts["completed"] == 2
    assert len(calls) == 2
    assert sleeps == [75]
    db_session.expire_all()
    assert db_session.get(Lesson, todo.id).transcript == "x"
    assert db_session.get(Lesson, old_mark.id).transcript == "x"


def test_backfill_stops_when_quota_runs_out(task_db, db_session, test_user, monkeypatch):
    from app.tasks import backfill_transcripts as backfill

    for i in range(4):
        _lesson(db_session, test_user, order_index=i)
    calls = []

    def quota(vid):
        calls.append(vid)
        raise TranscriptUnavailable("quota", "Every transcript API is out of quota")

    monkeypatch.setattr(youtube_service, "get_transcript", quota)
    counts = backfill.backfill_transcripts(limit=10, delay_seconds=0, sleep=lambda s: None)
    assert counts["quota"] == 1
    assert len(calls) == 1
