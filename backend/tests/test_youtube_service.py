"""Unit tests for youtube_service helpers (no network calls required)."""

from app.utils.helpers import format_duration, extract_video_id, build_thumbnail_url
from app.utils.validators import canonical_youtube_url


def test_format_duration_zero():
    assert format_duration(0) == "0:00"


def test_format_duration_minutes():
    assert format_duration(65) == "1:05"


def test_format_duration_hours():
    assert format_duration(3661) == "1:01:01"


def test_extract_video_id_standard():
    assert extract_video_id("https://www.youtube.com/watch?v=dQw4w9WgXcQ") == "dQw4w9WgXcQ"


def test_extract_video_id_short():
    assert extract_video_id("https://youtu.be/dQw4w9WgXcQ") == "dQw4w9WgXcQ"


def test_build_thumbnail_url():
    url = build_thumbnail_url("abc123")
    assert "abc123" in url
    assert "hqdefault" in url


def test_valid_youtube_playlist_url():
    assert (
        canonical_youtube_url("https://www.youtube.com/playlist?list=PLxxxxxx")
        == "https://www.youtube.com/playlist?list=PLxxxxxx"
    )


def test_invalid_url():
    assert canonical_youtube_url("https://vimeo.com/12345") is None


class _FakeYDL:
    """Stands in for yt_dlp.YoutubeDL and returns an oversized playlist."""

    seen_opts: dict = {}

    def __init__(self, opts):
        _FakeYDL.seen_opts = opts

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def extract_info(self, url, download=False):
        entries = ({"id": f"vid{i:08d}", "title": f"V{i}"} for i in range(600))
        return {"title": "Huge", "entries": entries}


def test_extract_playlist_info_caps_entries(monkeypatch):
    from app.services import youtube_service
    from app.utils.constants import MAX_PLAYLIST_VIDEOS

    monkeypatch.setattr(youtube_service.yt_dlp, "YoutubeDL", _FakeYDL)
    info = youtube_service.extract_playlist_info("https://www.youtube.com/playlist?list=PLx")
    assert MAX_PLAYLIST_VIDEOS == 500
    assert len(info["videos"]) == 500
    assert _FakeYDL.seen_opts["playlistend"] == 500
