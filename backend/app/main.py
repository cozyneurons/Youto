from contextlib import asynccontextmanager

from fastapi import BackgroundTasks, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.config import settings
from app.middleware.error_handler import add_error_handlers
from app.services.database import create_tables

# Import all models so SQLAlchemy registers them before create_all
import app.models  # noqa: F401


@asynccontextmanager
async def lifespan(_app: FastAPI):
    create_tables()
    yield


app = FastAPI(
    title="YouTube Course Converter",
    description="Convert YouTube playlists into structured courses with AI-powered summaries.",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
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
    allow_origin_regex=r"^https:\/\/.*\.vercel\.app$",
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


@app.post("/api/cron/check-overdue", tags=["cron"])
def check_overdue(token: str):
    """Trigger daily check for overdue courses. Protect with a secret token."""
    if token != settings.SECRET_KEY:
        from fastapi import HTTPException

        raise HTTPException(status_code=403, detail="Invalid cron token")
    from app.tasks.check_overdue import check_overdue_courses_task

    check_overdue_courses_task()
    return {"status": "ok", "message": "Overdue check completed"}


@app.post("/api/cron/retry-extractions", tags=["cron"])
def retry_extractions(token: str, background_tasks: BackgroundTasks):
    """Trigger retry for failed video extractions. Protect with a secret token."""
    if token != settings.SECRET_KEY:
        from fastapi import HTTPException

        raise HTTPException(status_code=403, detail="Invalid cron token")
    from app.tasks.retry_extractions import retry_incomplete_extractions

    queued_count = retry_incomplete_extractions(background_tasks)
    return {"status": "ok", "message": f"Queued {queued_count} lessons for retry"}
