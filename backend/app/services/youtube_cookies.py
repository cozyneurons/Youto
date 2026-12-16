"""Cookies for YouTube requests made by yt-dlp.

YouTube answers requests from cloud servers with "Sign in to confirm you're not a bot".
A Netscape ``cookies.txt`` from a signed-in (throwaway) account gets past that wall.
The file is mounted read-only (``YOUTUBE_COOKIES_PATH``), but yt-dlp writes the cookie
jar back when it finishes, so it is given a private, writable copy instead. One lock
serialises the yt-dlp calls that use the copy, so two jobs never write it at once.
That also spaces out requests from this account, which helps it stay unflagged.
"""

from __future__ import annotations

import contextlib
import os
import shutil
import tempfile
import threading
from typing import Iterator

from app.config import settings
from app.utils.logger import logger

_lock = threading.Lock()
_copied_from_mtime: float | None = None
_warned_missing = False


def _working_copy_path() -> str:
    return os.path.join(tempfile.gettempdir(), "youto-youtube-cookies.txt")


def _source_path() -> str | None:
    """Return the configured cookies file if it exists and is non-empty."""
    global _warned_missing
    path = settings.YOUTUBE_COOKIES_PATH
    if not path:
        return None
    try:
        if os.path.isfile(path) and os.path.getsize(path) > 0:
            return path
    except OSError:
        pass
    if not _warned_missing:
        # Path only, never the contents: the file works like a password.
        logger.warning("YOUTUBE_COOKIES_PATH is set but %s is missing or empty", path)
        _warned_missing = True
    return None


def cookies_configured() -> bool:
    return _source_path() is not None


def _refresh_working_copy(source: str) -> str:
    """Copy ``source`` to the working copy when the source is new or has changed.

    Between copies yt-dlp keeps the working copy up to date with the cookies YouTube
    rotates, so it is only replaced when the person uploads a new file.
    """
    global _copied_from_mtime
    target = _working_copy_path()
    mtime = os.path.getmtime(source)
    if _copied_from_mtime == mtime and os.path.isfile(target):
        return target
    fd = os.open(target + ".tmp", os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "wb") as dst, open(source, "rb") as src:
        shutil.copyfileobj(src, dst)
    os.replace(target + ".tmp", target)
    _copied_from_mtime = mtime
    return target


@contextlib.contextmanager
def ydl_cookie_options() -> Iterator[dict]:
    """Yield extra yt-dlp options that use the cookies, or ``{}`` when none are set up.

    Hold the context for the whole ``YoutubeDL`` block: yt-dlp saves the cookie jar
    when the block exits.
    """
    source = _source_path()
    if source is None:
        yield {}
        return
    with _lock:
        try:
            path: str | None = _refresh_working_copy(source)
        except OSError as exc:
            logger.warning("Could not prepare the YouTube cookies file: %s", type(exc).__name__)
            path = None
        yield {"cookiefile": path} if path else {}
