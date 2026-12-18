"""
AI model calls for every AI feature, with per-feature model chains and fallback.

Gemini (GEMINI_API_KEY) and Groq (GROQ_API_KEY) are both free tiers. Each feature
tries its own list of models (settings.AI_<TASK>_MODELS) in order; a model whose
provider has no key is skipped, so a missing key degrades a feature rather than
breaking it.
"""

from __future__ import annotations

from app.config import settings
from app.utils.logger import logger

_gemini_ready = False

if settings.GEMINI_API_KEY:
    try:
        import google.generativeai as genai

        genai.configure(api_key=settings.GEMINI_API_KEY)
        _gemini_ready = True
    except ImportError:
        logger.warning("google-generativeai package not installed — Gemini disabled")
else:
    logger.info("GEMINI_API_KEY not set — transcript summarization disabled")


SUMMARY_PROMPT = (
    "You are a helpful assistant. Summarize the following YouTube video transcript "
    "in 3–5 clear, informative sentences. Focus on the key concepts and takeaways. "
    "Be concise and avoid filler phrases. Always write the summary in English, even when "
    "the transcript is in another language.\n\nTranscript:\n{transcript}"
)

METADATA_SUMMARY_PROMPT = (
    "You are an expert educational tutor. A full transcript is unavailable for this video, "
    "so summarize the lesson concepts and key takeaways in 3–5 clear, informative sentences based on "
    "the video title and detailed overview below. Focus on what the student will learn. "
    "Always write in English, even when the title or overview is in another language.\n\n"
    "Lesson Title: {title}\n"
    "Video Overview / Description:\n{description}"
)

# Content thresholds shared with services/summary_service.py
MIN_TRANSCRIPT_LEN = 50
MIN_DESCRIPTION_LEN = 20
MIN_TITLE_LEN = 3


def generate_summary(
    transcript: str | None = None,
    title: str | None = None,
    description: str | None = None,
    **kwargs,
) -> str:
    """
    Generate a plain-text summary of a video.
    Prefers the transcript; falls back to title and description if transcript is unavailable.
    Returns an empty string if the API key is missing or generation fails.
    """
    if not is_ready("summary"):
        return ""

    prompt = ""
    if transcript and len(transcript.strip()) >= MIN_TRANSCRIPT_LEN:
        if len(transcript) > 100000:
            transcript = transcript[:100000]
        prompt = SUMMARY_PROMPT.format(transcript=transcript)
    elif description and len(description.strip()) >= MIN_DESCRIPTION_LEN:
        clean_desc = description.strip()[:4000]
        clean_title = (title or "Lesson").strip()[:200]
        prompt = METADATA_SUMMARY_PROMPT.format(title=clean_title, description=clean_desc)
    elif title and len(title.strip()) >= MIN_TITLE_LEN:
        clean_title = (title or "").strip()[:200]
        prompt = METADATA_SUMMARY_PROMPT.format(
            title=clean_title,
            description="No additional description is available for this lesson.",
        )
    else:
        return ""

    try:
        return call_llm("summary", prompt)
    except Exception as exc:
        logger.error("AI summary generation failed: %s", exc)
        return ""


class GeminiQuotaError(RuntimeError):
    """Every model in the chain refused the call with 429 (the free-tier quota is used up).

    The name predates Groq support; it is raised for Groq 429s too.
    """


LLMQuotaError = GeminiQuotaError

# One model chain per AI feature (settings.AI_<TASK>_MODELS). Each entry is
# "provider:model"; a bare model name means Gemini.
TASKS = ("summary", "quiz", "recommendation", "phases", "tutor")
PROVIDERS = ("gemini", "groq")
GROQ_URL = "https://api.groq.com/openai/v1/chat/completions"
GROQ_TIMEOUT_SECONDS = 30.0


def is_gemini_ready() -> bool:
    return _gemini_ready


def _provider_ready(provider: str) -> bool:
    if provider == "gemini":
        return _gemini_ready
    if provider == "groq":
        return bool(settings.GROQ_API_KEY)
    return False


def parse_model_entry(entry: str) -> tuple[str, str]:
    """Split "groq:openai/gpt-oss-20b" into ("groq", "openai/gpt-oss-20b")."""
    provider, sep, name = entry.strip().partition(":")
    if not sep:
        return "gemini", entry.strip()
    return provider.strip().lower(), name.strip()


def model_chain(task: str) -> list[tuple[str, str]]:
    """The usable (provider, model) pairs for a task, in the order they are tried.

    Entries whose provider has no API key, or that name an unknown provider, are skipped.
    """
    if task not in TASKS:
        raise ValueError(f"Unknown AI task: {task}")
    chain = []
    for entry in getattr(settings, f"AI_{task.upper()}_MODELS"):
        provider, name = parse_model_entry(entry)
        if provider not in PROVIDERS or not name:
            logger.warning("Ignoring AI model entry %r for task %s", entry, task)
            continue
        if _provider_ready(provider):
            chain.append((provider, name))
    return chain


def is_ready(task: str) -> bool:
    """Whether at least one model for this task has its API key configured."""
    return bool(model_chain(task))


def _call_gemini_model(model_name: str, prompt: str, generation_config: dict | None) -> str:
    import google.generativeai as genai  # noqa: F811

    model = genai.GenerativeModel(model_name)
    if generation_config is None:
        response = model.generate_content(prompt)
    else:
        response = model.generate_content(prompt, generation_config=generation_config)
    return _answer_text(response)


# Part.thought in google.ai.generativelanguage v1beta (content.proto).
_THOUGHT_FIELD_NUMBER = 11


def _is_thought(part) -> bool:
    """Whether a response part is the model's thinking rather than its answer.

    The pinned SDK's protos predate the ``thought`` flag, so it arrives as an unknown
    field (kept by protobuf when the response is parsed from the wire) instead of an
    attribute. A newer SDK that knows the field exposes it directly.
    """
    if "thought" in type(part).meta.fields:
        return bool(part.thought)
    from google.protobuf.unknown_fields import UnknownFieldSet

    raw = type(part).pb(part)
    return any(
        field.field_number == _THOUGHT_FIELD_NUMBER and field.wire_type == 0 and field.data
        for field in UnknownFieldSet(raw)
    )


def _answer_text(response) -> str:
    """A Gemini response's text without the model's thinking.

    Thinking models such as Gemma 4 send their reasoning as extra text parts flagged
    ``thought``, and the SDK's ``response.text`` joins those onto the answer, so users
    would see the model's private notes. Those parts are dropped here.
    """
    # Raises ValueError when the response was blocked (e.g. safety filters).
    text = response.text
    try:
        parts = list(response.parts)
        thoughts = [_is_thought(part) for part in parts]
    except Exception as exc:  # never lose an answer over this check
        logger.warning("Couldn't check a Gemini response for thinking parts: %s", exc)
        return text.strip()
    if not any(thoughts):
        return text.strip()
    kept = [part.text for part, thought in zip(parts, thoughts) if not thought and "text" in part]
    logger.info("Dropped %d thinking part(s) from a Gemini answer", sum(thoughts))
    return "\n".join(kept).strip()


def _call_groq_model(model_name: str, prompt: str, generation_config: dict | None) -> str:
    """One Groq chat completion (OpenAI-compatible API) for a single prompt."""
    import httpx

    config = generation_config or {}
    body: dict = {"model": model_name, "messages": [{"role": "user", "content": prompt}]}
    if "temperature" in config:
        body["temperature"] = config["temperature"]
    if config.get("response_mime_type") == "application/json":
        body["response_format"] = {"type": "json_object"}
    if model_name.startswith("openai/gpt-oss"):
        # Reasoning models: keep thinking short (fewer tokens against the free
        # 8K-tokens-per-minute limit) and out of the answer.
        body["reasoning_effort"] = "low"
        body["include_reasoning"] = False
    response = httpx.post(
        GROQ_URL,
        headers={"Authorization": f"Bearer {settings.GROQ_API_KEY}"},
        json=body,
        timeout=GROQ_TIMEOUT_SECONDS,
    )
    response.raise_for_status()
    content = response.json()["choices"][0]["message"]["content"] or ""
    return content.strip()


def _is_quota_error(exc: Exception) -> bool:
    from google.api_core.exceptions import ResourceExhausted
    import httpx

    if isinstance(exc, ResourceExhausted):
        return True
    return isinstance(exc, httpx.HTTPStatusError) and exc.response.status_code == 429


def _run_chain(
    chain: list[tuple[str, str]], prompt: str, generation_config: dict | None, label: str
) -> str:
    """Try each model in turn; return the first non-empty answer.

    Each model has its own free-tier quota, so a 429 on one moves on to the next.
    Raises ``GeminiQuotaError`` when every model answered 429.
    """
    if not chain:
        raise RuntimeError(f"No AI model is configured for {label}")
    last_err: Exception | None = None
    quota_failures = 0
    for provider, model_name in chain:
        call = _call_groq_model if provider == "groq" else _call_gemini_model
        try:
            text = call(model_name, prompt, generation_config)
        except Exception as exc:
            last_err = exc
            if _is_quota_error(exc):
                quota_failures += 1
                logger.warning("%s model %s is rate limited. Trying next...", provider, model_name)
            else:
                logger.warning("%s model %s failed: %s. Trying next...", provider, model_name, exc)
            continue
        if text:
            return text
        logger.warning(
            "%s model %s returned an empty response. Trying next...", provider, model_name
        )
        last_err = RuntimeError(f"Empty response from {model_name}")

    if quota_failures == len(chain):
        raise GeminiQuotaError(f"Every model for {label} is rate limited") from last_err
    raise last_err or RuntimeError(f"No model succeeded for {label}")


def call_llm(task: str, prompt: str, generation_config: dict | None = None) -> str:
    """Run a prompt through the model chain configured for one AI feature.

    ``generation_config`` uses Gemini's keys. Groq models get ``temperature`` and JSON
    mode (from ``response_mime_type``); schema-only options are ignored there.
    """
    return _run_chain(model_chain(task), prompt, generation_config, task)


def call_gemini(prompt: str, generation_config: dict | None = None) -> str:
    """Gemini-only chain from ``settings.GEMINI_MODELS``, for callers without a task."""
    chain = [("gemini", name) for name in settings.GEMINI_MODELS]
    return _run_chain(chain, prompt, generation_config, "Gemini")


def generate_course_phases(playlist_title: str, video_titles: list[str]) -> list[dict]:
    """
    Asks the "phases" model chain (Groq first by default) to group video titles into
    logical phases. Falls back to equal-sized phases when no model is configured or the
    answer is unusable.
    Returns a list of dicts: [{"video_index": 0, "phase_name": "Fundamentals"}, ...]
    """
    import json

    if not video_titles:
        return []

    def get_fallback():
        section_size = max(1, (len(video_titles) + 2) // 3)
        return [
            {"video_index": i, "phase_name": f"Phase {i // section_size + 1}"}
            for i in range(len(video_titles))
        ]

    if not is_ready("phases"):
        logger.warning("No AI model configured for phases — falling back to equal phases")
        return get_fallback()

    titles_str = "\n".join(f"{i}: {title}" for i, title in enumerate(video_titles))

    prompt = f"""You are an expert curriculum designer. Given a YouTube playlist title and a list of video titles in order, logically group these videos into 3 to 6 distinct phases (e.g., "Fundamentals", "Core Concepts", "Advanced", "Projects").

IMPORTANT: You MUST group multiple consecutive videos into the EXACT SAME phase. DO NOT create a unique phase for every single video. For example, if videos 0, 1, and 2 are all about Basics, they should ALL have the phase_name "Module 1: Basics".

Playlist Title: {playlist_title}

Videos:
{titles_str}

Output ONLY a raw JSON array of objects. Do not include markdown code blocks (like ```json), just the raw JSON.
Each object must have exactly two keys:
- "video_index": the integer index of the video (from the list above)
- "phase_name": a concise, descriptive name for the phase (e.g., "Module 1: Basics")

The array must have exactly one object for every video provided, in the exact same order.
"""
    try:
        content = call_llm("phases", prompt, generation_config={"temperature": 0.2})

        # Clean up markdown formatting if present
        if content.startswith("```json"):
            content = content[7:]
        if content.startswith("```"):
            content = content[3:]
        if content.endswith("```"):
            content = content[:-3]

        phases = json.loads(content.strip())
        if not isinstance(phases, list) or not all(isinstance(p, dict) for p in phases):
            raise ValueError("phases is not a JSON array of objects")
        return phases
    except Exception as exc:
        logger.error("AI phase generation failed: %s", exc)
        return get_fallback()
