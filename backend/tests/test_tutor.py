"""The "Ask this video" AI tutor: answers, saved chats, timestamps, limits and access."""

from datetime import datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.models.course import Course
from app.models.course_share import CourseShare
from app.models.lesson import Lesson
from app.models.transcript_segment import TranscriptSegment
from app.models.tutor_message import TutorMessage
from app.models.user import User
from app.services import guest_service, llm_service, rate_limit, tutor_service
from app.services.auth_service import create_access_token
from app.services.database import get_db
from app.services.tutor_service import Passage
from tests.conftest import TestingSessionLocal

ANSWER = "Plants turn light into sugar [0:45]. Later it covers roots [99:00]."
# Caption lines every 15 seconds for 3 minutes.
LINES = [
    (i * 15_000, 15_000, f"Line {i}: photosynthesis uses chlorophyll to capture light.")
    for i in range(12)
]


@pytest.fixture()
def gemini(monkeypatch):
    """Fake Gemini: answers come from ``state['answers']`` in order; prompts are recorded."""
    state = {"answers": [ANSWER], "prompts": []}

    def fake_call(task, prompt, generation_config=None):
        assert task == "tutor"
        state["prompts"].append(prompt)
        answer = state["answers"][min(len(state["prompts"]) - 1, len(state["answers"]) - 1)]
        if isinstance(answer, Exception):
            raise answer
        return answer

    monkeypatch.setattr(llm_service, "call_llm", fake_call)
    monkeypatch.setattr(llm_service, "is_ready", lambda task: True)
    return state


def _lesson(db, user_id, *, lines=LINES, transcript=None, video_url=None, duration=180) -> int:
    course = Course(title="Course", created_by=user_id)
    db.add(course)
    db.commit()
    text = transcript if transcript is not None else " ".join(t for _, _, t in lines or [])
    lesson = Lesson(
        course_id=course.id,
        title="Photosynthesis",
        description="How plants make food.",
        order_index=0,
        transcript=text or None,
        video_url=video_url,
        duration=duration,
    )
    db.add(lesson)
    db.commit()
    for position, (start_ms, duration_ms, line) in enumerate(lines or []):
        db.add(
            TranscriptSegment(
                lesson_id=lesson.id,
                position=position,
                start_ms=start_ms,
                duration_ms=duration_ms,
                text=line,
            )
        )
    db.commit()
    return lesson.id


def _client_for(user):
    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    client = TestClient(app)
    client.headers["Authorization"] = f"Bearer {create_access_token({'sub': str(user.id)})}"
    return client


@pytest.fixture()
def as_user():
    """Make a TestClient signed in as a given user (real auth, real DB sessions)."""
    previous = dict(app.dependency_overrides)
    clients = []

    def make(user):
        client = _client_for(user)
        clients.append(client)
        return client

    yield make
    for client in clients:
        client.close()
    app.dependency_overrides = previous


def _user(db, email, **kwargs) -> User:
    user = User(email=email, password_hash="x", name=email.split("@")[0], **kwargs)
    db.add(user)
    db.commit()
    return user


# --- Asking and the saved chat ------------------------------------------------------------


def test_empty_chat(auth_client, db_session, test_user):
    lesson_id = _lesson(db_session, test_user.id)
    resp = auth_client.get(f"/api/lessons/{lesson_id}/tutor")
    assert resp.status_code == 200
    assert resp.json() == {"messages": [], "has_transcript": True}


def test_ask_answers_from_the_timestamped_transcript_and_saves_the_chat(
    auth_client, db_session, test_user, gemini
):
    lesson_id = _lesson(db_session, test_user.id)
    resp = auth_client.post(
        f"/api/lessons/{lesson_id}/tutor", json={"question": "  What is chlorophyll for?  "}
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["question"]["role"] == "user"
    assert body["question"]["content"] == "What is chlorophyll for?"
    assert body["answer"]["role"] == "assistant"
    assert body["answer"]["grounded"] is True
    # A time past the end of the video can't be a jump button, so it loses its brackets.
    assert body["answer"]["content"] == (
        "Plants turn light into sugar [0:45]. Later it covers roots 99:00."
    )

    prompt = gemini["prompts"][0]
    assert "Lesson title: Photosynthesis" in prompt
    assert "[0:00] Line 0: photosynthesis" in prompt
    assert "[0:30] Line 2" in prompt
    assert "What is chlorophyll for?" in prompt
    assert "moment at" not in prompt

    chat = auth_client.get(f"/api/lessons/{lesson_id}/tutor").json()["messages"]
    assert [m["role"] for m in chat] == ["user", "assistant"]
    assert chat[1]["content"] == body["answer"]["content"]


# What Gemma 4 sent in production (2026-12-18): its checklist of the prompt's rules, then
# the reply. Only the reply may reach the student.
LEAKED_REASONING = (
    "* User Role: Youto's AI tutor.\n"
    '* Student Question: "explain how this thing at 2:33 happended"\n'
    "* Base on video? Yes.\n"
    "* Add own knowledge? Yes.\n"
    "* Cite moments? Yes, e.g. [2:35].\n"
    "* Language: English.\n"
)
REPLY = (
    "At [2:35], the browser refreshes on its own because of **Fast Refresh**: the dev "
    "server sees the saved file and swaps in the new code."
)


def test_the_models_reasoning_never_reaches_the_student(auth_client, db_session, test_user, gemini):
    gemini["answers"] = [f"{LEAKED_REASONING}\n<answer>\n{REPLY}\n</answer>"]
    lesson_id = _lesson(db_session, test_user.id)
    resp = auth_client.post(
        f"/api/lessons/{lesson_id}/tutor", json={"question": "explain this", "at_seconds": 153}
    )
    assert resp.status_code == 200
    assert resp.json()["answer"]["content"] == REPLY
    assert "<answer>" in gemini["prompts"][0]
    chat = auth_client.get(f"/api/lessons/{lesson_id}/tutor").json()["messages"]
    assert chat[1]["content"] == REPLY


def test_attached_moment_is_saved_and_given_to_the_tutor(
    auth_client, db_session, test_user, gemini
):
    lesson_id = _lesson(db_session, test_user.id)
    resp = auth_client.post(
        f"/api/lessons/{lesson_id}/tutor",
        json={"question": "What does this part mean?", "at_seconds": 95},
    )
    assert resp.status_code == 200
    assert resp.json()["question"]["at_seconds"] == 95
    assert "asking about the moment at 1:35 of the video" in gemini["prompts"][0]


def test_a_time_typed_in_the_question_is_the_moment(auth_client, db_session, test_user, gemini):
    lesson_id = _lesson(db_session, test_user.id)
    auth_client.post(f"/api/lessons/{lesson_id}/tutor", json={"question": "Why at 2:05?"})
    assert "asking about the moment at 2:05 of the video" in gemini["prompts"][0]


def test_moment_past_the_end_of_the_video_is_ignored(auth_client, db_session, test_user, gemini):
    lesson_id = _lesson(db_session, test_user.id, duration=180)
    resp = auth_client.post(
        f"/api/lessons/{lesson_id}/tutor", json={"question": "Huh?", "at_seconds": 4000}
    )
    assert resp.status_code == 200
    assert resp.json()["question"]["at_seconds"] is None
    assert "moment at" not in gemini["prompts"][0]


def test_follow_ups_carry_the_earlier_chat(auth_client, db_session, test_user, gemini):
    lesson_id = _lesson(db_session, test_user.id)
    gemini["answers"] = ["It captures light [0:15].", "Because light is energy."]
    path = f"/api/lessons/{lesson_id}/tutor"
    auth_client.post(path, json={"question": "What does chlorophyll do?"})
    auth_client.post(path, json={"question": "Why?"})
    second = gemini["prompts"][1]
    assert "Earlier in this chat" in second
    assert "Student: What does chlorophyll do?" in second
    assert "Tutor: It captures light [0:15]." in second
    assert "Earlier in this chat" not in gemini["prompts"][0]
    contents = [m["content"] for m in auth_client.get(path).json()["messages"]]
    assert contents == [
        "What does chlorophyll do?",
        "It captures light [0:15].",
        "Why?",
        "Because light is energy.",
    ]


def test_clear_chat_deletes_only_this_users_chat(db_session, gemini, as_user):
    owner = _user(db_session, "owner@example.com")
    friend = _user(db_session, "friend@example.com")
    lesson_id = _lesson(db_session, owner.id)
    course_id = db_session.get(Lesson, lesson_id).course_id
    db_session.add(
        CourseShare(token="share-1", course_id=course_id, owner_id=owner.id, friend_id=friend.id)
    )
    db_session.commit()
    path = f"/api/lessons/{lesson_id}/tutor"
    owner_client, friend_client = as_user(owner), as_user(friend)

    assert owner_client.post(path, json={"question": "Owner question"}).status_code == 200
    assert friend_client.post(path, json={"question": "Friend question"}).status_code == 200

    # Chats are private, also on a shared course.
    owner_chat = owner_client.get(path).json()["messages"]
    assert [m["content"] for m in owner_chat if m["role"] == "user"] == ["Owner question"]

    assert friend_client.delete(path).status_code == 204
    assert friend_client.get(path).json()["messages"] == []
    assert len(owner_client.get(path).json()["messages"]) == 2


def test_tutor_needs_course_access(auth_client, db_session, gemini):
    other = _user(db_session, "other@example.com")
    lesson_id = _lesson(db_session, other.id)
    path = f"/api/lessons/{lesson_id}/tutor"
    assert auth_client.get(path).status_code == 404
    assert auth_client.post(path, json={"question": "Hi?"}).status_code == 404
    assert auth_client.delete(path).status_code == 404
    assert gemini["prompts"] == []


@pytest.mark.parametrize(
    "body",
    [
        {"question": "   "},
        {"question": "x" * 1001},
        {"question": "Hi?", "at_seconds": -1},
        {},
    ],
)
def test_invalid_questions_are_422(auth_client, db_session, test_user, gemini, body):
    lesson_id = _lesson(db_session, test_user.id)
    assert auth_client.post(f"/api/lessons/{lesson_id}/tutor", json=body).status_code == 422
    assert gemini["prompts"] == []


# --- Without a transcript -----------------------------------------------------------------


def test_video_without_captions_is_answered_from_title_and_description(
    auth_client, db_session, test_user, gemini
):
    lesson_id = _lesson(db_session, test_user.id, lines=None, transcript="")
    assert auth_client.get(f"/api/lessons/{lesson_id}/tutor").json()["has_transcript"] is False
    resp = auth_client.post(f"/api/lessons/{lesson_id}/tutor", json={"question": "What's this?"})
    assert resp.status_code == 200
    assert resp.json()["answer"]["grounded"] is False
    prompt = gemini["prompts"][0]
    assert "has no transcript you can read" in prompt
    assert "How plants make food." in prompt


def test_transcript_without_timings_is_used_without_citations(
    auth_client, db_session, test_user, gemini
):
    lesson_id = _lesson(
        db_session, test_user.id, lines=None, transcript="Chlorophyll captures light. " * 10
    )
    resp = auth_client.post(f"/api/lessons/{lesson_id}/tutor", json={"question": "Chlorophyll?"})
    assert resp.json()["answer"]["grounded"] is True
    prompt = gemini["prompts"][0]
    assert "Transcript (without timings" in prompt
    assert "[0:00]" not in prompt


@pytest.fixture()
def transcript_api(monkeypatch):
    """A configured transcript API whose answer comes from ``state['result']``."""
    from app.services import transcript_providers, youtube_service
    from app.services.youtube_service import Transcript, TranscriptSegment as Segment

    monkeypatch.setattr(transcript_providers.settings, "SERPAPI_API_KEY", "k")
    state = {
        "result": Transcript([Segment(s, d, t) for s, d, t in LINES], "en", False, "serpapi"),
        "calls": 0,
    }

    def fake(video_id):
        state["calls"] += 1
        if isinstance(state["result"], Exception):
            raise state["result"]
        return state["result"]

    monkeypatch.setattr(youtube_service, "get_transcript", fake)
    return state


VIDEO = "https://www.youtube.com/watch?v=abc123def45"


def test_missing_transcript_is_fetched_once_and_saved(
    auth_client, db_session, test_user, gemini, transcript_api
):
    lesson_id = _lesson(db_session, test_user.id, lines=None, transcript="", video_url=VIDEO)
    path = f"/api/lessons/{lesson_id}/tutor"
    assert auth_client.get(path).json()["has_transcript"] is True
    resp = auth_client.post(path, json={"question": "Chlorophyll?"})
    assert resp.status_code == 200
    assert resp.json()["answer"]["grounded"] is True
    assert "[0:30] Line 2" in gemini["prompts"][0]
    auth_client.post(path, json={"question": "And light?"})
    assert transcript_api["calls"] == 1
    db_session.expire_all()
    assert db_session.get(Lesson, lesson_id).transcript.startswith("Line 0")


def test_transcript_api_outage_still_gets_an_answer(
    auth_client, db_session, test_user, gemini, transcript_api
):
    from app.services.youtube_service import TranscriptUnavailable

    transcript_api["result"] = TranscriptUnavailable("quota", "Every transcript API is out")
    lesson_id = _lesson(db_session, test_user.id, lines=None, transcript="", video_url=VIDEO)
    resp = auth_client.post(f"/api/lessons/{lesson_id}/tutor", json={"question": "What's this?"})
    assert resp.status_code == 200
    assert resp.json()["answer"]["grounded"] is False


# --- Failures and limits ------------------------------------------------------------------


def test_gemini_quota_is_a_friendly_503_and_nothing_is_saved(
    auth_client, db_session, test_user, gemini
):
    gemini["answers"] = [llm_service.GeminiQuotaError("429")]
    lesson_id = _lesson(db_session, test_user.id)
    resp = auth_client.post(f"/api/lessons/{lesson_id}/tutor", json={"question": "Hi?"})
    assert resp.status_code == 503
    assert resp.json()["detail"] == tutor_service.BUSY_DETAIL
    assert resp.headers["Retry-After"] == "60"
    assert db_session.query(TutorMessage).count() == 0


def test_tutor_has_its_own_model_chain(monkeypatch):
    from app.config import settings

    monkeypatch.setattr(llm_service, "_gemini_ready", True)
    monkeypatch.setattr(settings, "GROQ_API_KEY", "")
    monkeypatch.setattr(
        settings, "AI_TUTOR_MODELS", ["gemini:gemma-4-31b-it", "groq:openai/gpt-oss-20b", "x"]
    )
    # Groq is skipped without its key; a bare name means Gemini.
    assert llm_service.model_chain("tutor") == [("gemini", "gemma-4-31b-it"), ("gemini", "x")]


def test_tutor_not_configured_is_503(auth_client, db_session, test_user, monkeypatch):
    monkeypatch.setattr(llm_service, "is_ready", lambda task: False)
    lesson_id = _lesson(db_session, test_user.id)
    resp = auth_client.post(f"/api/lessons/{lesson_id}/tutor", json={"question": "Hi?"})
    assert resp.status_code == 503
    assert resp.json()["detail"] == tutor_service.NOT_CONFIGURED_DETAIL


def test_questions_are_rate_limited(auth_client, db_session, test_user, gemini, monkeypatch):
    monkeypatch.setattr(rate_limit, "ASK_TUTOR", rate_limit.Limit("ask-tutor", 2, 3600))
    lesson_id = _lesson(db_session, test_user.id)
    path = f"/api/lessons/{lesson_id}/tutor"
    assert auth_client.post(path, json={"question": "One?"}).status_code == 200
    assert auth_client.post(path, json={"question": "Two?"}).status_code == 200
    resp = auth_client.post(path, json={"question": "Three?"})
    assert resp.status_code == 429
    assert "Retry-After" in resp.headers
    # Reading the chat isn't limited.
    assert auth_client.get(path).status_code == 200


def test_guest_gets_three_questions_and_failures_are_refunded(db_session, gemini, as_user):
    guest = _user(db_session, "g@guest.youto.invalid", is_guest=True)
    lesson_id = _lesson(db_session, guest.id)
    path = f"/api/lessons/{lesson_id}/tutor"
    client = as_user(guest)

    gemini["answers"] = [llm_service.GeminiQuotaError("429"), ANSWER]
    assert client.post(path, json={"question": "Fails?"}).status_code == 503
    db_session.expire_all()
    assert db_session.get(User, guest.id).guest_questions_used == 0

    for n in range(guest_service.GUEST_TUTOR_QUESTIONS):
        assert client.post(path, json={"question": f"Q{n}?"}).status_code == 200
    resp = client.post(path, json={"question": "One more?"})
    assert resp.status_code == 403
    assert resp.json()["detail"]["code"] == "guest_limit"
    assert resp.json()["detail"]["feature"] == "tutor"
    db_session.expire_all()
    assert db_session.get(User, guest.id).guest_questions_used == 3


# --- Cleanup ------------------------------------------------------------------------------


def test_deleting_a_course_deletes_its_tutor_chats(auth_client, db_session, test_user, gemini):
    lesson_id = _lesson(db_session, test_user.id)
    auth_client.post(f"/api/lessons/{lesson_id}/tutor", json={"question": "Hi?"})
    assert db_session.query(TutorMessage).count() == 2
    course_id = db_session.get(Lesson, lesson_id).course_id
    assert auth_client.delete(f"/api/courses/{course_id}").status_code == 200
    db_session.expire_all()
    assert db_session.query(TutorMessage).count() == 0


def test_expired_guest_cleanup_deletes_tutor_chats(db_session):
    long_ago = datetime.now(timezone.utc).replace(tzinfo=None) - timedelta(hours=30)
    guest = _user(db_session, "old@guest.youto.invalid", is_guest=True, created_at=long_ago)
    regular = _user(db_session, "regular@example.com")
    guest_lesson = _lesson(db_session, guest.id)
    regular_lesson = _lesson(db_session, regular.id)
    for user_id, lesson_id in [
        (guest.id, guest_lesson),
        (guest.id, regular_lesson),
        (regular.id, guest_lesson),
        (regular.id, regular_lesson),
    ]:
        db_session.add(TutorMessage(user_id=user_id, lesson_id=lesson_id, role="user", content="q"))
    db_session.commit()

    assert guest_service.delete_expired_guests(db_session) == 1
    left = db_session.query(TutorMessage.user_id, TutorMessage.lesson_id).all()
    assert left == [(regular.id, regular_lesson)]


# --- Helpers: times, passage selection, answer clean-up --------------------------------------


@pytest.mark.parametrize(
    ("question", "at_seconds", "expected"),
    [
        ("What is said at 4:32?", None, 272),
        ("Explain 1:02:03 please", None, 3723),
        ("[12:05] why?", None, 725),
        ("A 16:9 screen?", None, None),
        ("Version 2.10:30?", None, None),
        ("No time here", None, None),
        ("Typed 4:32 but attached", 10, 10),
    ],
)
def test_question_moment(question, at_seconds, expected):
    assert tutor_service.question_moment(question, at_seconds) == expected


def test_format_timestamp():
    assert tutor_service.format_timestamp(0) == "0:00"
    assert tutor_service.format_timestamp(272) == "4:32"
    assert tutor_service.format_timestamp(3723) == "1:02:03"


def test_clean_answer_normalises_citations_and_drops_impossible_ones():
    text = "See [04:32], [1:02:03] and [9:99]. Also [20:00]."
    assert tutor_service.clean_answer(text, 1200) == "See [4:32], 1:02:03 and [9:99]. Also [20:00]."
    assert tutor_service.clean_answer(" [4:32] ", None) == "[4:32]"


@pytest.mark.parametrize(
    "raw",
    [
        f"{LEAKED_REASONING}<answer>{REPLY}</answer>",
        # A plan that mentions or drafts the tags first: the last block is the reply.
        f"Plan: write it inside <answer> tags.\n<answer>draft</answer>\n<answer>{REPLY}</answer>",
        # Cut off before the closing tag.
        f"{LEAKED_REASONING}<ANSWER>\n{REPLY}",
        # An empty last block doesn't hide the reply before it.
        f"<answer>{REPLY}</answer>\n<answer> </answer>",
        # No tags at all: the whole text is the reply.
        REPLY,
        f"{REPLY}</answer>",
    ],
)
def test_extract_answer_keeps_only_the_reply(raw):
    assert tutor_service.extract_answer(raw) == REPLY


def test_timed_passages_group_caption_lines():
    lines = [(i * 10_000, 10_000, f"w{i}") for i in range(10)]
    passages = tutor_service.timed_passages(lines)
    assert [(p.start, p.end) for p in passages] == [
        (0, 20),
        (20, 40),
        (40, 60),
        (60, 80),
        (80, 100),
    ]
    assert passages[0].render() == "[0:00] w0 w1"


def _long_video(count=300):
    return [
        Passage(f"filler talk number {i} " * 12, start=i * 45, end=(i + 1) * 45)
        for i in range(count)
    ]


def test_short_transcripts_are_sent_whole():
    passages = _long_video(5)
    assert tutor_service.select_passages(passages, "anything", None) == [0, 1, 2, 3, 4]


def test_long_transcripts_keep_the_moment_and_the_matching_passages():
    passages = _long_video()
    passages[200] = Passage("Mitochondria are the powerhouse of the cell.", 9000, 9045)
    budget = 3_000
    chosen = tutor_service.select_passages(
        passages, "What are mitochondria?", moment=50 * 45 + 10, budget=budget
    )
    assert 200 in chosen and 50 in chosen and 0 in chosen
    assert sum(len(passages[i].render()) + 1 for i in chosen) <= budget
    assert chosen == sorted(chosen)
    context = tutor_service.render_context(passages, chosen)
    assert "…" in context
    assert "[2:30:00] Mitochondria" in context


def test_long_transcripts_without_clues_are_spread_over_the_video():
    passages = _long_video()
    chosen = tutor_service.select_passages(passages, "Summarise it", None, budget=6_000)
    assert chosen[0] == 0
    assert chosen[-1] > len(passages) * 0.8
