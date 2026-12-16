"""SEC-1: only YouTube links reach yt-dlp, and only in canonical form."""

import pytest

from app.models.course import Course
from app.utils.validators import canonical_youtube_url

REJECTED = [
    "http://169.254.169.254/latest/meta-data/",
    "http://localhost:8000/",
    "https://evil.example/youtube.com/playlist?list=PLx",
    # Passed the old unanchored regex.
    "https://evil.example/?u=https://www.youtube.com/playlist?list=PLabc",
    "https://www.youtube.com.evil.example/playlist?list=PLabc",
    "https://user@www.youtube.com/playlist?list=PLabc",
    "https://www.youtube.com:8443/playlist?list=PLabc",
    "https://www.youtube.com:bad/playlist?list=PLabc",
    "file:///etc/passwd",
    "ytsearch:foo",
    "javascript:alert(1)",
    "https://www.youtube.com/playlist?list=../../x",
    "https://www.youtube.com/watch?v=short",
    "https://youtu.be/",
    "https://www.youtube.com/",
    "",
    "https://www.youtube.com/playlist?list=PL" + "a" * 3000,
]

ACCEPTED = [
    (
        "https://www.youtube.com/playlist?list=PLabc_-123",
        "https://www.youtube.com/playlist?list=PLabc_-123",
    ),
    (
        "https://m.youtube.com/watch?v=abc123def45&list=PLabc",
        "https://www.youtube.com/playlist?list=PLabc",
    ),
    ("https://youtu.be/abc123def45", "https://www.youtube.com/watch?v=abc123def45"),
    ("https://youtu.be/abc123def45?list=PLq", "https://www.youtube.com/playlist?list=PLq"),
    ("https://www.youtube.com/shorts/abc123def45", "https://www.youtube.com/watch?v=abc123def45"),
    ("http://youtube.com/watch?v=abc123def45", "https://www.youtube.com/watch?v=abc123def45"),
    (
        "  https://music.youtube.com/playlist?list=OLAK5uy_abc  ",
        "https://www.youtube.com/playlist?list=OLAK5uy_abc",
    ),
]


@pytest.mark.parametrize("url", REJECTED)
def test_canonical_rejects(url):
    assert canonical_youtube_url(url) is None


@pytest.mark.parametrize("url,expected", ACCEPTED)
def test_canonical_accepts(url, expected):
    assert canonical_youtube_url(url) == expected


@pytest.fixture()
def scheduled(monkeypatch):
    calls = []
    monkeypatch.setattr(
        "app.routes.playlists.import_playlist_task", lambda *args, **kw: calls.append(args)
    )
    monkeypatch.setattr("app.routes.playlists.get_cached_curriculum", lambda key: None)
    return calls


@pytest.mark.parametrize("url", REJECTED)
def test_extract_rejects_non_youtube_urls(auth_client, scheduled, db_session, url):
    resp = auth_client.post("/api/playlists/extract", json={"youtube_url": url})
    assert resp.status_code == 422
    assert scheduled == []
    assert db_session.query(Course).count() == 0


@pytest.mark.parametrize("url,expected", ACCEPTED)
def test_extract_stores_canonical_url(auth_client, scheduled, db_session, url, expected):
    resp = auth_client.post("/api/playlists/extract", json={"youtube_url": url})
    assert resp.status_code == 202
    assert resp.json()["youtube_url"] == expected
    assert len(scheduled) == 1
    assert scheduled[0][1] == expected
