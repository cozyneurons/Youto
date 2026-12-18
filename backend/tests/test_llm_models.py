"""Per-feature AI model chains: parsing, provider skipping and cross-provider fallback."""

from __future__ import annotations

import httpx
import pytest
from google.api_core.exceptions import ResourceExhausted

from app.config import Settings
from app.services import llm_service


@pytest.fixture()
def providers(monkeypatch):
    """Both providers configured; records every model call in ``state['calls']``."""
    state = {"calls": [], "answers": {}}
    monkeypatch.setattr(llm_service, "_gemini_ready", True)
    monkeypatch.setattr(llm_service.settings, "GROQ_API_KEY", "test-groq-key")

    def fake(provider):
        def call(model_name, prompt, generation_config):
            state["calls"].append((provider, model_name))
            answer = state["answers"].get(model_name, "ok")
            if isinstance(answer, Exception):
                raise answer
            return answer

        return call

    monkeypatch.setattr(llm_service, "_call_gemini_model", fake("gemini"))
    monkeypatch.setattr(llm_service, "_call_groq_model", fake("groq"))
    return state


def _groq_429() -> httpx.HTTPStatusError:
    request = httpx.Request("POST", llm_service.GROQ_URL)
    return httpx.HTTPStatusError(
        "429", request=request, response=httpx.Response(429, request=request)
    )


def test_parse_model_entry():
    assert llm_service.parse_model_entry("groq:openai/gpt-oss-20b") == (
        "groq",
        "openai/gpt-oss-20b",
    )
    assert llm_service.parse_model_entry(" Gemini:gemma-4-31b-it ") == ("gemini", "gemma-4-31b-it")
    assert llm_service.parse_model_entry("gemini-3.5-flash-lite") == (
        "gemini",
        "gemini-3.5-flash-lite",
    )


def test_model_chain_skips_providers_without_a_key_and_unknown_entries(monkeypatch):
    monkeypatch.setattr(llm_service, "_gemini_ready", True)
    monkeypatch.setattr(llm_service.settings, "GROQ_API_KEY", "")
    monkeypatch.setattr(
        llm_service.settings,
        "AI_PHASES_MODELS",
        ["groq:openai/gpt-oss-20b", "openai:gpt-5", "gemini:gemini-3.5-flash-lite"],
    )
    assert llm_service.model_chain("phases") == [("gemini", "gemini-3.5-flash-lite")]


def test_unknown_task_is_rejected():
    with pytest.raises(ValueError):
        llm_service.model_chain("nope")


def test_is_ready_false_without_any_key(monkeypatch):
    monkeypatch.setattr(llm_service, "_gemini_ready", False)
    monkeypatch.setattr(llm_service.settings, "GROQ_API_KEY", "")
    assert not llm_service.is_ready("recommendation")


def test_rate_limited_groq_falls_back_to_gemini(providers, monkeypatch):
    monkeypatch.setattr(
        llm_service.settings,
        "AI_RECOMMENDATION_MODELS",
        ["groq:openai/gpt-oss-120b", "gemini:gemma-4-31b-it"],
    )
    providers["answers"]["openai/gpt-oss-120b"] = _groq_429()
    providers["answers"]["gemma-4-31b-it"] = "from gemma"
    assert llm_service.call_llm("recommendation", "hi") == "from gemma"
    assert providers["calls"] == [("groq", "openai/gpt-oss-120b"), ("gemini", "gemma-4-31b-it")]


def test_every_model_rate_limited_raises_quota_error(providers, monkeypatch):
    monkeypatch.setattr(
        llm_service.settings,
        "AI_SUMMARY_MODELS",
        ["gemini:gemini-3.5-flash-lite", "groq:openai/gpt-oss-120b"],
    )
    providers["answers"]["gemini-3.5-flash-lite"] = ResourceExhausted("quota")
    providers["answers"]["openai/gpt-oss-120b"] = _groq_429()
    with pytest.raises(llm_service.GeminiQuotaError):
        llm_service.call_llm("summary", "hi")


def test_empty_answer_moves_to_next_model(providers, monkeypatch):
    monkeypatch.setattr(llm_service.settings, "AI_QUIZ_MODELS", ["a", "b"])
    providers["answers"]["a"] = ""
    providers["answers"]["b"] = "quiz"
    assert llm_service.call_llm("quiz", "hi") == "quiz"


def test_no_configured_model_raises(monkeypatch):
    monkeypatch.setattr(llm_service, "_gemini_ready", False)
    monkeypatch.setattr(llm_service.settings, "GROQ_API_KEY", "")
    with pytest.raises(RuntimeError):
        llm_service.call_llm("quiz", "hi")


def test_groq_request_uses_low_reasoning_and_json_mode(monkeypatch):
    sent = {}

    def fake_post(url, headers, json, timeout):
        sent.update(url=url, body=json)
        request = httpx.Request("POST", url)
        return httpx.Response(
            200, request=request, json={"choices": [{"message": {"content": ' {"a": 1} '}}]}
        )

    monkeypatch.setattr(llm_service.settings, "GROQ_API_KEY", "test-groq-key")
    monkeypatch.setattr(httpx, "post", fake_post)
    config = {"response_mime_type": "application/json", "temperature": 0.4, "response_schema": {}}
    text = llm_service._call_groq_model("openai/gpt-oss-20b", "hi", config)
    assert text == '{"a": 1}'
    assert sent["body"]["model"] == "openai/gpt-oss-20b"
    assert sent["body"]["response_format"] == {"type": "json_object"}
    assert sent["body"]["reasoning_effort"] == "low"
    assert sent["body"]["include_reasoning"] is False
    assert sent["body"]["temperature"] == 0.4
    assert "response_schema" not in sent["body"]


def test_default_phase_model_is_not_the_retired_groq_model():
    # llama-3.1-8b-instant was shut down for free Groq accounts on 2026-08-16, which
    # silently turned every import's phases into equal chunks.
    defaults = Settings(_env_file=None)
    assert defaults.AI_PHASES_MODELS[0] == "groq:openai/gpt-oss-20b"
    every_default = (
        defaults.AI_SUMMARY_MODELS
        + defaults.AI_QUIZ_MODELS
        + defaults.AI_RECOMMENDATION_MODELS
        + defaults.AI_PHASES_MODELS
    )
    assert not any("llama-3.1-8b-instant" in entry for entry in every_default)


def test_model_chains_configurable_from_env(monkeypatch):
    monkeypatch.setenv("AI_QUIZ_MODELS", "gemini:model-a, groq:model-b")
    assert Settings(_env_file=None).AI_QUIZ_MODELS == ["gemini:model-a", "groq:model-b"]


def test_phases_use_the_phases_chain(providers, monkeypatch):
    monkeypatch.setattr(llm_service.settings, "AI_PHASES_MODELS", ["groq:openai/gpt-oss-20b"])
    providers["answers"]["openai/gpt-oss-20b"] = (
        '```json\n[{"video_index": 0, "phase_name": "Basics"},'
        ' {"video_index": 1, "phase_name": "Basics"}]\n```'
    )
    phases = llm_service.generate_course_phases("Course", ["Intro", "Setup"])
    assert phases == [
        {"video_index": 0, "phase_name": "Basics"},
        {"video_index": 1, "phase_name": "Basics"},
    ]
    assert providers["calls"] == [("groq", "openai/gpt-oss-20b")]


def test_phases_fall_back_to_equal_chunks_on_a_non_list_answer(providers, monkeypatch):
    monkeypatch.setattr(llm_service.settings, "AI_PHASES_MODELS", ["groq:openai/gpt-oss-20b"])
    providers["answers"]["openai/gpt-oss-20b"] = '{"phases": []}'
    phases = llm_service.generate_course_phases("Course", ["Intro", "Setup", "Deploy"])
    assert [p["phase_name"] for p in phases] == ["Phase 1", "Phase 2", "Phase 3"]


# --- Thinking parts in Gemini answers --------------------------------------------------------


def _wire_response(*parts: tuple[str, bool]):
    """A Gemini response as the SDK gets it over gRPC: (text, thought) parts.

    The pinned protos have no ``thought`` field, so it is written on the wire by hand
    (field 11, varint) the way the API sends it.
    """
    from google.ai import generativelanguage as glm
    from google.generativeai.types.generation_types import GenerateContentResponse

    def field(number: int, data: bytes) -> bytes:
        size, length = len(data), bytearray()
        while True:
            byte, size = size & 0x7F, size >> 7
            length.append(byte | (0x80 if size else 0))
            if not size:
                break
        return bytes([number << 3 | 2]) + bytes(length) + data

    content = b"".join(
        field(1, glm.Part.serialize(glm.Part(text=text)) + (b"\x58\x01" if thought else b""))
        for text, thought in parts
    )
    raw = field(1, field(1, content))  # response.candidates[0].content
    return GenerateContentResponse.from_response(glm.GenerateContentResponse.deserialize(raw))


def test_gemini_thinking_parts_are_dropped_from_the_answer():
    response = _wire_response(("* User Role: tutor.\n* Language: English.", True), ("Hi!", False))
    assert "User Role" in response.text  # what the SDK alone would return
    assert llm_service._answer_text(response) == "Hi!"


def test_gemini_answer_without_thinking_is_unchanged():
    response = _wire_response(("First part.", False), ("Second part.", False))
    assert llm_service._answer_text(response) == "First part.\nSecond part."


def test_gemini_answer_of_only_thinking_is_empty_so_the_next_model_is_tried(monkeypatch):
    calls = []

    class FakeModel:
        def __init__(self, name):
            self.name = name

        def generate_content(self, prompt, generation_config=None):
            calls.append(self.name)
            if self.name == "gemma-4-31b-it":
                return _wire_response(("Thinking about it...", True))
            return _wire_response(("Answer.", False))

    import google.generativeai as genai

    monkeypatch.setattr(genai, "GenerativeModel", FakeModel)
    monkeypatch.setattr(llm_service, "_gemini_ready", True)
    monkeypatch.setattr(
        llm_service.settings,
        "AI_TUTOR_MODELS",
        ["gemini:gemma-4-31b-it", "gemini:gemini-3.5-flash-lite"],
    )
    assert llm_service.call_llm("tutor", "Question?") == "Answer."
    assert calls == ["gemma-4-31b-it", "gemini-3.5-flash-lite"]
