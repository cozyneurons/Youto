"""Turn a YouTube playlist into Lessons on an existing (pending) Course."""

from typing import List, Tuple

from sqlalchemy.orm import Session

from app.models.course import Course
from app.models.lesson import Lesson
from app.services import llm_service, youtube_service


class PlaylistImportError(Exception):
    """The playlist could not be imported; the message is safe to log, not to show."""


def _phase_map(phases: object, video_count: int) -> dict:
    """Map video index → phase name from the LLM output, ignoring malformed entries."""
    phase_map: dict = {}
    if not isinstance(phases, list):
        return phase_map
    for item in phases:
        if not isinstance(item, dict):
            continue
        v_idx = item.get("video_index")
        p_name = item.get("phase_name")
        if (
            isinstance(v_idx, int)
            and not isinstance(v_idx, bool)
            and 0 <= v_idx < video_count
            and isinstance(p_name, str)
            and p_name.strip()
            and v_idx not in phase_map
        ):
            phase_map[v_idx] = p_name.strip()
    return phase_map


def import_playlist_into_course(
    db: Session, course: Course, url: str, max_videos: int | None = None
) -> List[Tuple[str, int]]:
    """Fill ``course`` with the playlist's lessons and mark it ready.

    ``max_videos`` keeps only the first N videos (guest imports).

    Returns ``(video_id, lesson_id)`` pairs for transcript extraction.
    Raises ``PlaylistImportError`` if yt-dlp fails or the playlist is empty.
    """
    try:
        playlist_data = youtube_service.extract_playlist_info(url, max_videos=max_videos)
    except Exception as exc:
        raise PlaylistImportError(f"yt-dlp extraction failed: {exc}") from exc

    videos = playlist_data.get("videos", [])
    if max_videos is not None:
        videos = videos[:max_videos]
    if not videos:
        raise PlaylistImportError("No videos found in the playlist")

    playlist_title = playlist_data.get("title", "YouTube Playlist Course")
    phase_map = _phase_map(
        llm_service.generate_course_phases(playlist_title, [v["title"] for v in videos]),
        len(videos),
    )

    course.title = playlist_title
    course.description = playlist_data.get("description") or f"Auto-generated from: {url}"
    course.thumbnail_url = videos[0].get("thumbnail_url")
    course.total_duration = sum(v.get("duration", 0) for v in videos)

    lessons = []
    for idx, v in enumerate(videos):
        lesson = Lesson(
            course_id=course.id,
            title=v["title"],
            description=v.get("description", ""),
            order_index=v["order_index"],
            video_url=v["video_url"],
            duration=v.get("duration", 0),
            phase=phase_map.get(idx),  # LLM phase, or None if grouping failed
        )
        db.add(lesson)
        lessons.append((v["video_id"], lesson))

    course.import_status = "ready"
    db.commit()
    return [(video_id, lesson.id) for video_id, lesson in lessons]
