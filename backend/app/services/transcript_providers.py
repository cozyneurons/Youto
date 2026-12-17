"""Transcript APIs: SerpApi first, Supadata as the backup.

YouTube blocks caption requests from server IPs, so transcripts come from hosted
APIs that fetch them on their own infrastructure. Both free tiers are small
(SerpApi 250 calls a month and 50 an hour, Supadata 100 a month), so callers fetch a
transcript only when a feature needs it and save it for good.

Each provider returns a ``Transcript`` or raises ``TranscriptUnavailable`` with a
reason: ``no_captions`` / ``video_unavailable`` (final), ``quota`` (free tier used up
or rate limited; try again later) or ``error``.
"""

from __future__ import annotations

from typing import Any, Callable, Dict, List

import httpx

from app.config import settings
from app.services.youtube_service import (
    Transcript,
    TranscriptSegment,
    TranscriptUnavailable,
    segment_from_ms,
)
from app.utils.logger import logger

SERPAPI_URL = "https://serpapi.com/search.json"
SUPADATA_URL = "https://api.supadata.ai/v1/transcript"
_TIMEOUT = httpx.Timeout(45.0, connect=10.0)


def _get(url: str, **kwargs) -> httpx.Response:
    try:
        return httpx.get(url, timeout=_TIMEOUT, **kwargs)
    except httpx.HTTPError as exc:
        raise TranscriptUnavailable("error", f"{type(exc).__name__} calling {url}") from exc


# --- SerpApi -----------------------------------------------------------------------


def _serpapi_call(params: Dict[str, str]) -> Dict[str, Any]:
    resp = _get(SERPAPI_URL, params={**params, "api_key": settings.SERPAPI_API_KEY})
    if resp.status_code == 429:
        # Out of monthly searches, or over the hourly throughput.
        raise TranscriptUnavailable("quota", "SerpApi: out of searches or rate limited")
    if resp.status_code in (401, 403):
        raise TranscriptUnavailable("error", f"SerpApi rejected the API key ({resp.status_code})")
    try:
        data = resp.json()
    except ValueError as exc:
        raise TranscriptUnavailable("error", f"SerpApi: HTTP {resp.status_code}") from exc
    if resp.status_code >= 500 and not data.get("available_transcripts"):
        raise TranscriptUnavailable("error", f"SerpApi: HTTP {resp.status_code}")
    return data


def _pick_serpapi_alternative(available: List[Dict[str, Any]]) -> Dict[str, Any] | None:
    """Best other track: English (made by a person, then automatic), else the first."""
    tracks = [t for t in available if isinstance(t, dict) and t.get("language_code")]
    if not tracks:
        return None

    def rank(track: Dict[str, Any]) -> tuple:
        english = str(track["language_code"]).lower().startswith("en")
        return (not english, track.get("type") == "asr")

    return min(tracks, key=rank)


def _serpapi_transcript(data: Dict[str, Any], language: str, is_generated: bool) -> Transcript:
    segments = []
    for item in data.get("transcript") or []:
        start = item.get("start_ms")
        if start is None:
            continue
        end = item.get("end_ms") or start
        segment = segment_from_ms(int(start), max(0, int(end) - int(start)), item.get("snippet"))
        if segment:
            segments.append(segment)
    if not segments:
        raise TranscriptUnavailable("no_captions", "SerpApi: the transcript was empty")
    return Transcript(segments, language, is_generated, "serpapi")


def fetch_from_serpapi(video_id: str) -> Transcript:
    """English transcript if there is one, else the best other track: one or two calls."""
    data = _serpapi_call(
        {"engine": "youtube_video_transcript", "v": video_id, "language_code": "en"}
    )
    if data.get("transcript"):
        return _serpapi_transcript(data, "en", False)

    alternative = _pick_serpapi_alternative(data.get("available_transcripts") or [])
    if alternative is None:
        message = str(data.get("error") or "No transcript")
        if "not available" in message.lower() and "video" in message.lower():
            raise TranscriptUnavailable("video_unavailable", f"SerpApi: {message}")
        raise TranscriptUnavailable("no_captions", f"SerpApi: {message}")

    params = {
        "engine": "youtube_video_transcript",
        "v": video_id,
        "language_code": str(alternative["language_code"]),
    }
    if alternative.get("type"):
        params["type"] = str(alternative["type"])
    data = _serpapi_call(params)
    if not data.get("transcript"):
        raise TranscriptUnavailable("no_captions", f"SerpApi: {data.get('error') or 'empty'}")
    return _serpapi_transcript(data, params["language_code"], params.get("type") == "asr")


# --- Supadata ----------------------------------------------------------------------


def fetch_from_supadata(video_id: str) -> Transcript:
    """The video's own captions (``mode=native``: never AI-generated, so 1 credit)."""
    resp = _get(
        SUPADATA_URL,
        params={"url": f"https://www.youtube.com/watch?v={video_id}", "mode": "native"},
        headers={"x-api-key": settings.SUPADATA_API_KEY},
    )
    status = resp.status_code
    if status == 429:
        raise TranscriptUnavailable("quota", "Supadata: limit exceeded")
    if status == 206:
        raise TranscriptUnavailable("no_captions", "Supadata: transcript unavailable")
    if status in (403, 404):
        raise TranscriptUnavailable("video_unavailable", f"Supadata: HTTP {status}")
    if status in (401, 402):
        raise TranscriptUnavailable("error", f"Supadata rejected the API key ({status})")
    if status != 200:
        raise TranscriptUnavailable("error", f"Supadata: HTTP {status}")
    try:
        data = resp.json()
    except ValueError as exc:
        raise TranscriptUnavailable("error", "Supadata: invalid JSON") from exc

    language = str(data.get("lang") or "")
    segments: List[TranscriptSegment] = []
    for item in data.get("content") or []:
        if not isinstance(item, dict) or item.get("offset") is None:
            continue
        segment = segment_from_ms(
            int(item["offset"]), int(item.get("duration") or 0), item.get("text")
        )
        if segment:
            segments.append(segment)
    if not segments:
        raise TranscriptUnavailable("no_captions", "Supadata: the transcript was empty")
    # Supadata doesn't say whether captions were made by a person.
    return Transcript(segments, language, None, "supadata")


# --- Both --------------------------------------------------------------------------


def configured_providers() -> List[Callable[[str], Transcript]]:
    providers = []
    if settings.SERPAPI_API_KEY:
        providers.append(fetch_from_serpapi)
    if settings.SUPADATA_API_KEY:
        providers.append(fetch_from_supadata)
    return providers


def get_transcript(video_id: str) -> Transcript:
    """Fetch a video's transcript from the first API that has it.

    A definite "no captions" or "video unavailable" stops at once (the backup would
    only spend a credit to say the same). Otherwise the next API is tried. Raises
    ``TranscriptUnavailable``: ``quota`` when every API is out of quota, the most
    telling reason otherwise, and ``error`` when no API key is configured.
    """
    providers = configured_providers()
    if not providers:
        raise TranscriptUnavailable(
            "error", "No transcript API configured (SERPAPI_API_KEY / SUPADATA_API_KEY)"
        )
    failures: List[TranscriptUnavailable] = []
    for fetch in providers:
        try:
            return fetch(video_id)
        except TranscriptUnavailable as exc:
            name = fetch.__name__.removeprefix("fetch_from_")
            logger.warning(
                "%s found no transcript for %s (%s): %s", name, video_id, exc.reason, exc
            )
            if exc.permanent:
                raise
            failures.append(exc)
    if all(exc.reason == "quota" for exc in failures):
        raise TranscriptUnavailable("quota", "Every transcript API is out of quota")
    raise next(exc for exc in failures if exc.reason != "quota")
