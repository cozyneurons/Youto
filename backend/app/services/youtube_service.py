"""
YouTube playlist/video extraction using yt-dlp.
No API key required — works with any public YouTube playlist URL.
"""

from __future__ import annotations

import itertools
import json
import re
from dataclasses import dataclass
from typing import Any, Dict, List

import yt_dlp

from app.services.youtube_cookies import cookies_configured, ydl_cookie_options
from app.utils.constants import MAX_PLAYLIST_VIDEOS
from app.utils.logger import logger


def extract_playlist_info(url: str, max_videos: int | None = None) -> Dict[str, Any]:
    """
    Extract all video metadata and playlist details from a YouTube playlist URL.
    Returns a dict with 'title', 'description', and 'videos' (sorted by playlist order).
    At most ``max_videos`` (and never more than MAX_PLAYLIST_VIDEOS) are returned.
    """
    limit = MAX_PLAYLIST_VIDEOS if max_videos is None else min(max_videos, MAX_PLAYLIST_VIDEOS)
    ydl_opts = {
        "quiet": True,
        "no_warnings": True,
        "extract_flat": "in_playlist",  # metadata only, no download
        "ignoreerrors": True,
        "skip_download": True,
        "playlistend": limit,
    }

    videos: List[Dict[str, Any]] = []
    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(url, download=False)
        if not info:
            raise ValueError("yt-dlp returned no info for the given URL")

        entries = info.get("entries")
        if entries is None:
            if info.get("id"):
                entries = [info]
            else:
                entries = []
        # entries may be a lazy generator; cap it ourselves as well as via playlistend.
        for idx, entry in enumerate(itertools.islice(entries, limit)):
            if not entry:
                continue

            video_id = entry.get("id", "")
            title = entry.get("title") or f"Video {idx + 1}"
            duration = entry.get("duration") or 0
            thumbnail = entry.get("thumbnail") or (
                f"https://img.youtube.com/vi/{video_id}/hqdefault.jpg" if video_id else ""
            )

            videos.append(
                {
                    "order_index": idx,
                    "video_id": video_id,
                    "title": title,
                    "description": entry.get("description") or "",
                    "video_url": f"https://www.youtube.com/watch?v={video_id}",
                    "duration": int(duration),
                    "thumbnail_url": thumbnail,
                }
            )

    return {
        "title": info.get("title") or "YouTube Course",
        "description": info.get("description") or "",
        "videos": videos,
    }


# --- Transcripts --------------------------------------------------------------------

ENGLISH_CODES = ("en", "en-US", "en-GB")
_MAX_ERROR_CHARS = 300


@dataclass(frozen=True)
class TranscriptSegment:
    """One caption line: when it appears (ms from the start), for how long, and its text."""

    start_ms: int
    duration_ms: int
    text: str


@dataclass(frozen=True)
class Transcript:
    segments: List[TranscriptSegment]
    language: str
    is_generated: bool
    source: str  # "youtube-transcript-api" or "yt-dlp"

    @property
    def text(self) -> str:
        return " ".join(segment.text for segment in self.segments)


class TranscriptUnavailable(Exception):
    """No transcript could be fetched.

    ``reason`` is one of:
    - ``blocked``: YouTube refused the request (bot check, IP block, sign-in needed).
      Worth retrying, usually after fixing the cookies.
    - ``no_captions``: the video has no captions YouTube will serve.
    - ``video_unavailable``: private, removed or otherwise unplayable.
    - ``error``: anything else (network, parsing).
    """

    PERMANENT_REASONS = ("no_captions", "video_unavailable")

    def __init__(self, reason: str, message: str):
        super().__init__(message[:_MAX_ERROR_CHARS])
        self.reason = reason

    @property
    def permanent(self) -> bool:
        return self.reason in self.PERMANENT_REASONS


def _clean_caption_text(text: str) -> str:
    return " ".join((text or "").split())


def _segment(start_s: float, duration_s: float, text: str) -> TranscriptSegment | None:
    cleaned = _clean_caption_text(text)
    if not cleaned:
        return None
    return TranscriptSegment(
        start_ms=max(0, round(start_s * 1000)),
        duration_ms=max(0, round(duration_s * 1000)),
        text=cleaned,
    )


def parse_json3_events(data: Dict[str, Any]) -> List[TranscriptSegment]:
    """Turn a YouTube ``json3`` caption file into segments, keeping the timestamps."""
    segments: List[TranscriptSegment] = []
    for event in data.get("events") or []:
        segs = event.get("segs")
        if not segs:
            continue
        segment = _segment(
            (event.get("tStartMs") or 0) / 1000,
            (event.get("dDurationMs") or 0) / 1000,
            "".join(seg.get("utf8", "") for seg in segs),
        )
        if segment:
            segments.append(segment)
    return segments


def _pick_json3_track(info: Dict[str, Any]) -> tuple[str, bool, str] | None:
    """Choose the caption track to use: (language, is_generated, url) or None.

    Prefers English captions written by a person, then YouTube's automatic English
    captions, then the video's own language.
    """
    manual = {k: v for k, v in (info.get("subtitles") or {}).items() if k != "live_chat"}
    auto = info.get("automatic_captions") or {}

    def json3_url(tracks: List[Dict[str, Any]]) -> str | None:
        return next((t["url"] for t in tracks if t.get("ext") == "json3" and t.get("url")), None)

    english_manual = list(ENGLISH_CODES) + sorted(k for k in manual if k.startswith("en-"))
    for lang in english_manual:
        url = json3_url(manual.get(lang) or [])
        if url:
            return lang, False, url
    for lang in ("en-orig", *ENGLISH_CODES):
        url = json3_url(auto.get(lang) or [])
        if url:
            return lang.removesuffix("-orig"), True, url
    for lang, tracks in sorted(manual.items()):
        url = json3_url(tracks)
        if url:
            return lang, False, url
    for lang, tracks in sorted(auto.items()):
        if lang.endswith("-orig"):
            url = json3_url(tracks)
            if url:
                return lang.removesuffix("-orig"), True, url
    return None


_BLOCKED_MARKERS = (
    "not a bot",
    "sign in to confirm",
    "http error 429",
    "too many requests",
    "age-restricted",
    "inappropriate for some users",
    "rate-limited",
    "try again later",
)
_UNAVAILABLE_MARKERS = (
    "video unavailable",
    "private video",
    "has been removed",
    "video is not available",
    "account associated with this video has been terminated",
)


def _classify_ytdlp_error(message: str) -> str:
    lowered = message.lower()
    if any(marker in lowered for marker in _BLOCKED_MARKERS):
        return "blocked"
    if any(marker in lowered for marker in _UNAVAILABLE_MARKERS):
        return "video_unavailable"
    return "error"


def _signed_in(ydl: Any) -> bool:
    """Whether yt-dlp sees a signed-in YouTube session in its cookies."""
    try:
        return bool(ydl.get_info_extractor("Youtube").is_authenticated)
    except Exception:
        return False


def _no_track_error(ydl: Any, cookies_given: bool) -> TranscriptUnavailable:
    """Explain a missing caption track without trusting a signed-out answer.

    Signed out, YouTube may answer with a client that offers no captions at all, so
    "no captions" is only final when yt-dlp is signed in.
    """
    if _signed_in(ydl):
        return TranscriptUnavailable("no_captions", "The video has no captions")
    if cookies_given:
        logger.warning(
            "YOUTUBE_COOKIES_PATH has no signed-in YouTube session (expired or exported "
            "while signed out); export the cookies again"
        )
        return TranscriptUnavailable(
            "blocked", "The cookies file is not a signed-in YouTube session"
        )
    return TranscriptUnavailable("error", "No captions offered without signing in")


def _fetch_with_ytdlp(video_id: str) -> Transcript:
    ydl_opts = {
        "quiet": True,
        "no_warnings": True,
        "skip_download": True,
        "noplaylist": True,
        # Formats can be missing (no JS runtime, PO tokens); captions don't need them.
        "ignore_no_formats_error": True,
    }
    url = f"https://www.youtube.com/watch?v={video_id}"
    try:
        with ydl_cookie_options() as cookie_opts:
            with yt_dlp.YoutubeDL({**ydl_opts, **cookie_opts}) as ydl:
                info = ydl.extract_info(url, download=False) or {}
                track = _pick_json3_track(info)
                if track is None:
                    raise _no_track_error(ydl, bool(cookie_opts))
                language, is_generated, track_url = track
                # ydl.urlopen sends the same cookies and headers as the page request.
                with ydl.urlopen(track_url) as response:
                    data = json.loads(response.read().decode("utf-8"))
    except TranscriptUnavailable:
        raise
    except yt_dlp.utils.DownloadError as exc:
        message = str(exc).removeprefix("ERROR: ")
        raise TranscriptUnavailable(_classify_ytdlp_error(message), message) from exc
    except Exception as exc:
        raise TranscriptUnavailable("error", f"yt-dlp: {type(exc).__name__}") from exc

    segments = parse_json3_events(data)
    if not segments:
        raise TranscriptUnavailable("no_captions", "The caption track was empty")
    return Transcript(segments, language, is_generated, "yt-dlp")


def _fetch_with_transcript_api(video_id: str) -> Transcript:
    from youtube_transcript_api import (
        AgeRestricted,
        InvalidVideoId,
        NoTranscriptFound,
        RequestBlocked,
        TranscriptsDisabled,
        VideoUnavailable,
        VideoUnplayable,
        YouTubeTranscriptApi,
    )

    try:
        listing = YouTubeTranscriptApi().list(video_id)
        try:
            chosen = listing.find_transcript(ENGLISH_CODES)
        except NoTranscriptFound:
            first = next(iter(listing), None)
            if first is None:
                raise TranscriptUnavailable("no_captions", "The video has no captions")
            chosen = first.translate("en") if first.is_translatable else first
        fetched = chosen.fetch()
    except TranscriptUnavailable:
        raise
    except (RequestBlocked, AgeRestricted) as exc:  # IpBlocked is a RequestBlocked
        raise TranscriptUnavailable("blocked", f"{type(exc).__name__} from YouTube") from exc
    except (TranscriptsDisabled, NoTranscriptFound) as exc:
        raise TranscriptUnavailable("no_captions", "The video has no captions") from exc
    except (VideoUnavailable, VideoUnplayable, InvalidVideoId) as exc:
        raise TranscriptUnavailable("video_unavailable", type(exc).__name__) from exc
    except Exception as exc:
        raise TranscriptUnavailable(
            "error", f"youtube-transcript-api: {type(exc).__name__}"
        ) from exc

    segments = [s for s in (_segment(x.start, x.duration, x.text) for x in fetched.snippets) if s]
    if not segments:
        raise TranscriptUnavailable("no_captions", "The caption track was empty")
    return Transcript(
        segments, fetched.language_code, fetched.is_generated, "youtube-transcript-api"
    )


def extract_video_metadata(url: str) -> Dict[str, Any]:
    """Return full metadata dict for a single YouTube video. Uses official API if available to bypass yt-dlp rate limits."""
    from app.config import settings
    import httpx

    video_id = extract_video_id_from_url(url)

    if video_id and settings.YOUTUBE_API_KEY:
        try:
            api_url = f"https://www.googleapis.com/youtube/v3/videos?part=snippet&id={video_id}&key={settings.YOUTUBE_API_KEY}"
            resp = httpx.get(api_url, timeout=10.0)
            resp.raise_for_status()
            data = resp.json()
            items = data.get("items", [])
            if items:
                snippet = items[0].get("snippet", {})
                return {
                    "title": snippet.get("title", ""),
                    "description": snippet.get("description", ""),
                }
        except Exception as e:
            logger.warning("YouTube Data API failed for %s: %s", video_id, e)

    ydl_opts = {
        "quiet": True,
        "no_warnings": True,
        "skip_download": True,
        "ignore_no_formats_error": True,
    }
    try:
        with ydl_cookie_options() as cookie_opts:
            with yt_dlp.YoutubeDL({**ydl_opts, **cookie_opts}) as ydl:
                return ydl.extract_info(url, download=False) or {}
    except Exception as e:
        logger.warning("yt-dlp extract_video_metadata failed for %s: %s", url, e)
        return {}


def get_transcript(video_id: str) -> Transcript:
    """Fetch a video's captions with their timestamps.

    Tries yt-dlp with the cookies first when they are set up, since only it can send
    them (youtube-transcript-api has cookie support switched off), then the other
    library. Raises ``TranscriptUnavailable`` with the most telling reason when both
    fail: a definite "no captions" or "video unavailable" beats "blocked".
    """
    fetchers = [_fetch_with_transcript_api, _fetch_with_ytdlp]
    if cookies_configured():
        fetchers.reverse()

    failures: List[TranscriptUnavailable] = []
    for fetch in fetchers:
        try:
            return fetch(video_id)
        except TranscriptUnavailable as exc:
            logger.warning(
                "%s found no transcript for %s (%s): %s",
                fetch.__name__.removeprefix("_fetch_with_"),
                video_id,
                exc.reason,
                exc,
            )
            failures.append(exc)

    rank = {"no_captions": 0, "video_unavailable": 0, "blocked": 1, "error": 2}
    raise min(failures, key=lambda exc: rank.get(exc.reason, 3))


def get_captions(video_id: str) -> str:
    """Return a video's transcript as plain text, or "" when none can be fetched."""
    try:
        return get_transcript(video_id).text
    except TranscriptUnavailable:
        return ""


def get_thumbnail(video_id: str) -> str:
    """Return the high-quality thumbnail URL for a YouTube video."""
    return f"https://img.youtube.com/vi/{video_id}/hqdefault.jpg"


def extract_video_id_from_url(url: str | None) -> str:
    """Parse a YouTube video ID from various URL formats."""
    if not url:
        return ""
    patterns = [
        r"(?:v=|youtu\.be/|embed/|shorts/|live/)([a-zA-Z0-9_-]{11})",
    ]
    for pattern in patterns:
        m = re.search(pattern, url)
        if m:
            return m.group(1)
    return ""
