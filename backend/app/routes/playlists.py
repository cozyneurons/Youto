import hashlib
from typing import List

from fastapi import APIRouter, BackgroundTasks, Depends
from sqlalchemy.orm import Session

from app.config import settings
from app.middleware.auth_middleware import get_current_user
from app.models.course import Course
from app.models.user import User
from app.schemas.course import CourseDetailResponse, CourseResponse
from app.schemas.playlist import PlaylistExtractRequest
from app.services import guest_service, rate_limit
from app.services.course_access import get_accessible_course
from app.services.database import get_db
from app.services.redis_service import get_cached_curriculum
from app.tasks.import_playlist import import_playlist_task

router = APIRouter()


@router.post("/extract", response_model=CourseDetailResponse, status_code=202)
def extract_playlist(
    payload: PlaylistExtractRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Start importing a YouTube playlist as a Course.

    Returns at once with ``import_status="processing"``; yt-dlp, phase grouping
    and transcript extraction run in the background. Clients poll
    ``GET /api/courses/{id}`` until the status is ``ready``. A failed import deletes
    the placeholder course, so polling then gets 404; imports that die with the
    process are removed by the retry-extractions cron after 30 minutes.
    """
    url = payload.youtube_url

    # ── Cache shortcut ───────────────────────────────────────────────────────
    cache_key = f"playlist:{hashlib.md5(url.encode()).hexdigest()}:{current_user.id}"
    cached = get_cached_curriculum(cache_key)
    if cached:
        existing = (
            db.query(Course)
            .filter(Course.id == cached.get("course_id"), Course.created_by == current_user.id)
            .first()
        )
        if existing:
            return existing

    # Only real extractions (yt-dlp + LLM) count against the quota.
    rate_limit.enforce(rate_limit.PLAYLIST_EXTRACT, str(current_user.id))
    user_id, is_guest = current_user.id, current_user.is_guest
    # Guests get one import, of a capped number of videos.
    guest_service.consume_guest_quota(db, current_user, "import")

    course = Course(
        title="Importing playlist…",
        youtube_url=url,
        created_by=user_id,
        import_status="processing",
    )
    db.add(course)
    db.commit()
    db.refresh(course)

    background_tasks.add_task(
        import_playlist_task,
        course.id,
        url,
        cache_key,
        max_videos=settings.GUEST_MAX_PLAYLIST_VIDEOS if is_guest else None,
        guest_user_id=user_id if is_guest else None,
    )
    return course


@router.get("/user/my-uploads", response_model=List[CourseResponse])
def my_uploads(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return db.query(Course).filter(Course.created_by == current_user.id).all()


@router.get("/{playlist_id}", response_model=CourseDetailResponse)
def get_playlist(
    playlist_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return get_accessible_course(db, playlist_id, current_user)
