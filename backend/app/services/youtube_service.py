"""
YouTube playlist/video extraction using yt-dlp.
No API key required — works with any public YouTube playlist URL.
"""

from __future__ import annotations

import itertools
import re
from dataclasses import dataclass
from typing import Any, Dict, List

import yt_dlp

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
    is_generated: bool | None  # YouTube's automatic captions; None when the API doesn't say
    source: str  # "serpapi" or "supadata"

    @property
    def text(self) -> str:
        return " ".join(segment.text for segment in self.segments)


class TranscriptUnavailable(Exception):
    """No transcript could be fetched.

    ``reason`` is one of:
    - ``quota``: the transcript APIs' free quota is used up or rate limited. Retry later.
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


def segment_from_ms(start_ms: int, duration_ms: int, text: str | None) -> TranscriptSegment | None:
    """A segment with whitespace-normalised text, or None for an empty caption line."""
    cleaned = _clean_caption_text(text or "")
    if not cleaned:
        return None
    return TranscriptSegment(
        start_ms=max(0, int(start_ms)), duration_ms=max(0, int(duration_ms)), text=cleaned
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
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            return ydl.extract_info(url, download=False) or {}
    except Exception as e:
        logger.warning("yt-dlp extract_video_metadata failed for %s: %s", url, e)
        return {}


def get_transcript(video_id: str) -> Transcript:
    """Fetch a video's captions with their timestamps from the transcript APIs.

    YouTube blocks caption requests from server IPs, so this goes through hosted APIs
    (``services/transcript_providers.py``). Each call can spend free-tier quota: fetch
    only when a feature needs the transcript, and save it.
    """
    from app.services import transcript_providers

    return transcript_providers.get_transcript(video_id)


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
