"""
YouTube playlist/video extraction using yt-dlp.
No API key required — works with any public YouTube playlist URL.
"""

from __future__ import annotations

import itertools
import re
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


def _find_cookies_file() -> str | None:
    """Find any available cookies.txt file for authenticated YouTube scraping."""
    import os
    from app.config import settings

    candidates = [
        getattr(settings, "YOUTUBE_COOKIES_PATH", None),
        os.getenv("YOUTUBE_COOKIES_PATH"),
        "/app/cookies.txt",
        "/app/cookies/cookies.txt",
        "/home/ubuntu/youto/cookies.txt",
        "cookies.txt",
    ]
    for c in candidates:
        if not c:
            continue
        try:
            if os.path.isfile(c) and os.path.getsize(c) > 0:
                return c
        except OSError:
            continue
    return None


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

    cookies_file = _find_cookies_file()
    ydl_opts = {"quiet": True, "no_warnings": True, "skip_download": True}
    if cookies_file:
        ydl_opts["cookiefile"] = cookies_file
    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            return ydl.extract_info(url, download=False) or {}
    except Exception as e:
        logger.warning("yt-dlp extract_video_metadata failed for %s: %s", url, e)
        return {}


def get_captions(video_id: str) -> str:
    """
    Attempt to fetch auto-generated English captions for a video using youtube-transcript-api.
    If English isn't natively available, it fetches the first available transcript and translates it.
    If that fails due to YouTube consent/bot walls, it falls back to parsing JSON3 via yt-dlp.
    Returns the raw text, or an empty string if unavailable.
    """
    cookies_file = _find_cookies_file()
    try:
        from youtube_transcript_api import YouTubeTranscriptApi

        kwargs = {}
        if cookies_file:
            kwargs["cookies"] = cookies_file
        transcript_list = YouTubeTranscriptApi.list_transcripts(video_id, **kwargs)

        try:
            transcript = transcript_list.find_transcript(["en", "en-US", "en-GB"])
        except Exception:
            first_available = next(iter(transcript_list))
            transcript = first_available.translate("en")

        data = transcript.fetch()
        text = " ".join([t["text"] for t in data if t.get("text")]).replace("\n", " ").strip()
        if text:
            return text
    except Exception as exc:
        logger.warning(
            "youtube-transcript-api failed for %s: %s. Attempting yt-dlp fallback...", video_id, exc
        )
        try:
            import yt_dlp
            import httpx

            ydl_opts = {
                "quiet": True,
                "no_warnings": True,
                "skip_download": True,
                "writeautomaticsub": True,
                "writesubtitles": True,
                "subtitleslangs": ["en", "en-US", "en-GB"],
                "subtitlesformat": "json3",
            }
            if cookies_file:
                ydl_opts["cookiefile"] = cookies_file
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(
                    f"https://www.youtube.com/watch?v={video_id}", download=False
                )
                info = info or {}
                subs = (info.get("subtitles") or {}).get("en", [])
                if not subs:
                    subs = (info.get("automatic_captions") or {}).get("en", [])
                url = next((s["url"] for s in subs if s.get("ext") == "json3"), None)
                if url:
                    resp = httpx.get(url, timeout=15.0)
                    if resp.status_code == 200 and resp.text:
                        data = resp.json()
                        events = data.get("events", [])
                        text = " ".join(
                            [
                                "".join([seg.get("utf8", "") for seg in ev.get("segs", [])])
                                for ev in events
                            ]
                        )
                        return text.replace("\n", " ").strip()
        except Exception as yt_exc:
            logger.error("yt-dlp fallback failed for %s: %s", video_id, yt_exc)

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
