import re
from urllib.parse import parse_qs, urlsplit


YOUTUBE_HOSTS = frozenset({"youtube.com", "www.youtube.com", "m.youtube.com", "music.youtube.com"})
SHORT_HOSTS = frozenset({"youtu.be"})
_LIST_ID_RE = re.compile(r"^[A-Za-z0-9_-]{2,64}$")
_VIDEO_ID_RE = re.compile(r"^[A-Za-z0-9_-]{11}$")
_VIDEO_PATH_RE = re.compile(r"^/(?:shorts|embed|live)/([^/?#]+)")


def canonical_youtube_url(raw: str) -> str | None:
    """Return a canonical ``https://www.youtube.com`` URL for a playlist or video link.

    Only the playlist/video id survives, so nothing else the user typed (host, port,
    credentials, path, redirects) ever reaches yt-dlp. Returns None for anything that is
    not a YouTube playlist or video link. A ``list`` parameter wins over ``v``.
    """
    try:
        parts = urlsplit(raw.strip())
        port = parts.port
    except (ValueError, AttributeError):
        return None
    if parts.scheme not in ("http", "https") or parts.username or parts.password or port:
        return None

    host = (parts.hostname or "").lower()
    query = parse_qs(parts.query)
    list_id = (query.get("list") or [""])[0]
    if host not in YOUTUBE_HOSTS and host not in SHORT_HOSTS:
        return None
    if list_id and _LIST_ID_RE.match(list_id):
        return f"https://www.youtube.com/playlist?list={list_id}"

    if host in SHORT_HOSTS:
        video_id = parts.path.lstrip("/").split("/")[0]
    else:
        video_id = (query.get("v") or [""])[0]
        if not video_id:
            match = _VIDEO_PATH_RE.match(parts.path)
            video_id = match.group(1) if match else ""
    if _VIDEO_ID_RE.match(video_id):
        return f"https://www.youtube.com/watch?v={video_id}"
    return None


def is_valid_email(email: str) -> bool:
    pattern = r"^[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}$"
    return bool(re.match(pattern, email))


def is_strong_password(password: str) -> bool:
    """Minimum 8 chars; at least one letter and one digit."""
    return (
        len(password) >= 8
        and any(c.isalpha() for c in password)
        and any(c.isdigit() for c in password)
    )
