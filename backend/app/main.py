from fastapi import BackgroundTasks, Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from app.config import settings
from app.middleware.cron_auth import require_cron_secret
from app.middleware.error_handler import add_error_handlers
from app.services import health_service
from app.services.database import get_db

# Import all models so SQLAlchemy relationships resolve (schema is managed by Alembic)
import app.models  # noqa: F401


app = FastAPI(
    title="YouTube Course Converter",
    description="Convert YouTube playlists into structured courses with AI-powered summaries.",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

# ── CORS ────────────────────────────────────────────────────────────────────
extra_origins = (
    settings.ALLOWED_ORIGINS
    if isinstance(settings.ALLOWED_ORIGINS, list)
    else [settings.ALLOWED_ORIGINS]
)
cors_origins = list(
    set(
        [
            "https://youto.app",
            "https://www.youto.app",
            "http://localhost:5173",
            "http://localhost:3000",
        ]
        + extra_origins
    )
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins,
    allow_origin_regex=settings.CORS_ORIGIN_REGEX or None,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Error handlers ───────────────────────────────────────────────────────────
add_error_handlers(app)

# ── Routers ──────────────────────────────────────────────────────────────────
from app.routes import (
    auth,
    playlists,
    courses,
    lessons,
    progress,
    notes,
    users,
    recommendations,
    notifications,
    ws,
)  # noqa: E402

app.include_router(auth.router, prefix="/api/auth", tags=["auth"])
app.include_router(playlists.router, prefix="/api/playlists", tags=["playlists"])
app.include_router(courses.router, prefix="/api/courses", tags=["courses"])
app.include_router(lessons.router, prefix="/api/lessons", tags=["lessons"])
app.include_router(progress.router, prefix="/api/progress", tags=["progress"])
app.include_router(notes.router, prefix="/api/notes", tags=["notes"])
app.include_router(users.router, prefix="/api/users", tags=["users"])
app.include_router(recommendations.router, prefix="/api/recommendations", tags=["recommendations"])
app.include_router(notifications.router, prefix="/api/notifications", tags=["notifications"])
app.include_router(ws.router, prefix="/api/ws", tags=["websockets"])


# ── Lifecycle ────────────────────────────────────────────────────────────────
@app.api_route("/api/health", methods=["GET", "HEAD"], tags=["health"])
def health():
    return {"status": "ok"}


@app.api_route("/api/ready", methods=["GET", "HEAD"], tags=["health"])
def ready(db: Session = Depends(get_db)):
    """Readiness probe for deploys: the DB is reachable and has a migration stamp."""
    if not health_service.is_ready(db):
        raise HTTPException(status_code=503, detail="Service not ready")
    return {"status": "ready"}


@app.post("/api/cron/check-overdue", tags=["cron"], dependencies=[Depends(require_cron_secret)])
def check_overdue():
    """Trigger daily check for overdue courses. Requires the X-Cron-Secret header."""
    from app.tasks.check_overdue import check_overdue_courses_task

    check_overdue_courses_task()
    return {"status": "ok", "message": "Overdue check completed"}


@app.post("/api/cron/retry-extractions", tags=["cron"], dependencies=[Depends(require_cron_secret)])
def retry_extractions(background_tasks: BackgroundTasks):
    """Retry failed video extractions, delete imports that died mid-way and expired guests.

    ``transcripts`` reports the last day's blocked and completed transcript attempts;
    the scheduled job fails when ``cookies_need_replacing`` is true. Requires the
    X-Cron-Secret header.
    """
    from app.tasks.cleanup_guests import cleanup_expired_guests
    from app.tasks.cleanup_imports import cleanup_stuck_imports
    from app.tasks.retry_extractions import retry_incomplete_extractions, transcript_health

    removed = cleanup_stuck_imports()
    removed_guests = cleanup_expired_guests()
    queued_count = retry_incomplete_extractions(background_tasks)
    return {
        "status": "ok",
        "message": (
            f"Queued {queued_count} lessons for retry; removed {removed} stuck imports "
            f"and {removed_guests} expired guests"
        ),
        "queued": queued_count,
        "removed_imports": removed,
        "removed_guests": removed_guests,
        "transcripts": transcript_health(),
    }
