# YouTube Course Converter - Backend Architecture

## ⚙️ BACKEND ARCHITECTURE

```text
backend/
├── app/
│   ├── main.py                      # App factory, CORS, routers, /api/health, /api/ready, /api/cron/*
│   ├── config.py                    # Settings (pydantic-settings, .env); the only place settings are read
│   │
│   ├── models/                      # SQLAlchemy ORM models
│   │   ├── base.py                  # Base model class
│   │   ├── user.py                  # User model
│   │   │   ├── id, email, password_hash, email_verified
│   │   │   ├── name, avatar_url
│   │   │   ├── is_guest, guest_{imports,summaries,recommendations,quizzes,questions}_used
│   │   │   ├── created_at, updated_at
│   │   │   └── relationships: courses, progress, stats
│   │   │
│   │   ├── course.py                # Course model
│   │   │   ├── id, title, description
│   │   │   ├── created_by (user_id)
│   │   │   ├── youtube_url, thumbnail_url
│   │   │   ├── total_duration, deadline, import_status
│   │   │   └── relationships: creator, lessons
│   │   │
│   │   ├── course_share.py          # Shared course invites (token, course_id, owner_id, friend_id)
│   │   │
│   │   ├── lesson.py                # Lesson model
│   │   │   ├── id, title, description
│   │   │   ├── course_id, order_index  # order_index = playlist video position
│   │   │   ├── video_url, duration, phase
│   │   │   ├── transcript, transcript_language, transcript_is_generated
│   │   │   ├── summary, quiz, quiz_generated_at
│   │   │   ├── extraction_status, extraction_attempts, extraction_error, processing_started_at
│   │   │   └── relationships: course, progress, transcript_segments
│   │   │
│   │   ├── transcript_segment.py    # Timed transcript lines (position, start_ms, duration_ms, text)
│   │   ├── tutor_message.py         # AI tutor chat turns (user_id, lesson_id, role, content, at_seconds, grounded)
│   │   │
│   │   ├── progress.py              # User progress tracking
│   │   │   ├── id, user_id, lesson_id
│   │   │   ├── completed, completion_date
│   │   │   ├── time_spent
│   │   │   ├── watched_percentage
│   │   │   └── notes (TEXT)         # User's notes for this lesson
│   │   │
│   │   ├── notification.py          # In-app notifications (user_id, course_id, message, type, is_read)
│   │   │
│   │   └── user_stats.py            # Basic stats
│   │       ├── id, user_id
│   │       ├── total_courses_completed
│   │       └── achievements (JSON)
│   │
│   ├── schemas/                     # Pydantic request/response models
│   │   ├── base.py, user.py, course.py, course_share.py, lesson.py
│   │   ├── progress.py, notification.py, recommendation.py, quiz.py
│   │   └── playlist.py              # PlaylistExtractRequest
│   │
│   ├── routes/                      # API endpoints
│   │   ├── __init__.py
│   │   ├── auth.py                  # /api/auth/*
│   │   │   ├── POST /signup             # 202, emails a verification link
│   │   │   ├── POST /login              # 403 email_not_verified until verified
│   │   │   ├── POST /verify-email       # logs in
│   │   │   ├── POST /resend-verification
│   │   │   ├── POST /forgot-password
│   │   │   ├── POST /reset-password     # logs in
│   │   │   ├── POST /google-oauth
│   │   │   ├── POST /guest              # 201, guest demo account
│   │   │   ├── POST /refresh
│   │   │   ├── POST /logout
│   │   │   └── GET /me
│   │   │
│   │   ├── playlists.py             # /api/playlists/*
│   │   │   ├── POST /extract        # Create a pending course, import in the background
│   │   │   ├── GET /{id}
│   │   │   └── GET /user/my-uploads
│   │   │
│   │   ├── courses.py               # /api/courses/*
│   │   │   ├── GET / (list own + shared)
│   │   │   ├── GET /{id} (details)
│   │   │   ├── POST / (create)
│   │   │   ├── PUT /{id}
│   │   │   ├── DELETE /{id}
│   │   │   ├── POST /{id}/share     # Creator only: mint an invite link
│   │   │   ├── POST /join/{token}   # Join a shared course
│   │   │   └── GET /{id}/friends    # Friends' progress on a shared course
│   │   │
│   │   ├── lessons.py               # /api/lessons/*
│   │   │   ├── GET /course/{course_id}   # Returns lessons in order_index order
│   │   │   ├── GET /{id}
│   │   │   ├── GET /{id}/summary
│   │   │   ├── POST /{id}/generate-summary
│   │   │   ├── GET /{id}/quiz            # Saved quiz, if any
│   │   │   ├── POST /{id}/quiz           # Generate the 10-question quiz
│   │   │   ├── GET /{id}/tutor           # The user's saved tutor chat on this lesson
│   │   │   ├── POST /{id}/tutor          # Ask the AI tutor (optional at_seconds)
│   │   │   └── DELETE /{id}/tutor        # Clear the user's tutor chat
│   │   │
│   │   ├── progress.py              # /api/progress/*
│   │   │   ├── GET /user/{user_id}/course/{course_id}
│   │   │   ├── POST /lesson/{lesson_id}/complete
│   │   │   ├── GET /user/stats
│   │   │   └── POST /watch-time
│   │   │
│   │   ├── notes.py                 # /api/notes/*
│   │   │   ├── GET /{lesson_id}     # Get notes for a lesson
│   │   │   └── PUT /{lesson_id}     # Save/update notes for a lesson
│   │   │
│   │   ├── users.py                 # /api/users/*
│   │   │   ├── GET /profile
│   │   │   ├── PUT /profile
│   │   │   ├── GET /stats
│   │   │   └── GET /activity
│   │   │
│   │   ├── recommendations.py       # GET /api/recommendations/ (Discover)
│   │   ├── notifications.py         # GET /api/notifications/ · PUT /{id}/read
│   │   └── ws.py                    # POST /api/ws/ticket · WS /api/ws/courses/{id}/ws?ticket=…
│   │
│   ├── services/                    # Business logic layer
│   │   ├── youtube_service.py       # yt-dlp + YouTube Data API v3
│   │   │   ├── extract_playlist_info(url)    # Returns videos in playlist order
│   │   │   ├── extract_video_metadata(url)
│   │   │   └── get_transcript(video_id)
│   │   ├── transcript_providers.py  # fetch_from_serpapi (first), fetch_from_supadata (backup)
│   │   ├── transcript_service.py    # ensure_transcript(): fetch on demand, save text + segments
│   │   ├── llm_service.py           # Gemini (model fallback chain) + Groq
│   │   │   ├── generate_summary(...)         # Per-video summary
│   │   │   ├── call_gemini(prompt)
│   │   │   └── generate_course_phases(...)   # Groq phase grouping
│   │   ├── summary_service.py       # Lesson summaries (transcript or metadata fallback, guest quota)
│   │   ├── quiz_service.py          # get_or_generate_quiz(): 10 MCQs, saved per lesson
│   │   ├── tutor_service.py         # ask(): transcript passages around the moment + Gemini, saved chat
│   │   ├── playlist_import_service.py  # import_playlist_into_course()
│   │   ├── recommendation_service.py   # Discover: YouTube search + Reddit sentiment + Gemini
│   │   ├── youtube_search_service.py   # YouTube Data API playlist search
│   │   ├── reddit_service.py        # Arctic Shift / PullPush historical Reddit data
│   │   ├── account_service.py       # Signup, login, verify email, reset password, Google sign-in
│   │   ├── auth_service.py          # Password hashing, JWT (access / refresh / ws_ticket), link tokens
│   │   ├── google_oauth_service.py  # tokeninfo (audience check) + userinfo
│   │   ├── guest_service.py         # Guest accounts, daily cap, quotas
│   │   ├── course_access.py         # Owner-or-shared checks (get_accessible_course / _lesson)
│   │   ├── rate_limit.py            # Fixed-window Redis rate limits
│   │   ├── redis_service.py         # Cache, refresh-token revocation (jti), counters
│   │   ├── email_service.py         # SMTP: verification, reset, welcome, overdue
│   │   ├── health_service.py        # is_ready() for /api/ready
│   │   └── database.py              # Engine, SessionLocal, get_db()
│   │
│   ├── middleware/
│   │   ├── auth_middleware.py       # JWT verification (get_current_user, type == "access")
│   │   ├── cron_auth.py             # X-Cron-Secret check for /api/cron/*
│   │   └── error_handler.py         # Global error handling
│   │
│   ├── tasks/                       # BackgroundTasks & cron recovery tasks
│   │   ├── import_playlist.py       # Background playlist import
│   │   ├── extract_video.py         # Fill in a lesson's metadata (description)
│   │   ├── retry_extractions.py     # Recover stalled/failed extractions via cron endpoint
│   │   ├── cleanup_imports.py       # Stuck "processing" imports
│   │   ├── cleanup_guests.py        # Delete expired guests (GUEST_TTL_HOURS)
│   │   ├── check_overdue.py         # Check overdue course deadlines
│   │   └── backfill_transcripts.py  # Manual CLI: prefetch transcripts (spends API quota)
│   │
│   ├── utils/
│   │   ├── validators.py            # YouTube playlist/video URL validators
│   │   ├── constants.py             # App constants
│   │   └── logger.py                # Logging setup (LOG_FORMAT, LOG_LEVEL)
│   │
│   └── __init__.py
│
├── tests/                           # pytest (conftest.py provides DB + client fixtures)
│
├── requirements.txt                 # Runtime dependencies
├── requirements-dev.txt             # pytest, ruff, mypy, pip-audit …
├── pyproject.toml                   # Ruff, pytest, mypy config
├── Dockerfile
├── .dockerignore
├── .env.example
├── alembic.ini                     # Database migration config
└── alembic/
    └── versions/                   # Migration files (root: 0000_baseline)
```

### Backend Request Flow
```text
Client Request
    ↓
Nginx (reverse proxy)
    ↓
FastAPI Router
    ↓
Route Handler (routes/*)
    ↓
Dependencies: get_current_user (JWT, type "access"), course access check, rate limit
    ↓
Service Layer (services/*)
    ├─ Query PostgreSQL
    ├─ Redis (recommendation / playlist cache, rate limits, refresh-token revocation)
    ├─ External APIs (Gemini, Groq, SerpApi/Supadata, YouTube) — slow work in BackgroundTasks
    └─ Save results (summary, quiz, transcript) to PostgreSQL
    ↓
Response (Pydantic model)
    ↓
Client
```

---

## 🗄️ DATABASE SCHEMA

Simplified overview. The real schema comes only from Alembic (`backend/alembic/versions/`, root `0000_baseline`); see the models for exact types and indexes.

```sql
-- Users table
CREATE TABLE users (
    id SERIAL PRIMARY KEY,
    email VARCHAR UNIQUE NOT NULL,
    password_hash VARCHAR NOT NULL,
    name VARCHAR,
    avatar_url VARCHAR,
    email_verified BOOLEAN NOT NULL DEFAULT FALSE,
    is_guest BOOLEAN,             -- guest demo account
    guest_imports_used INTEGER,   -- also guest_summaries_used, guest_recommendations_used,
                                  -- guest_quizzes_used, guest_questions_used
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
);

-- Courses table
CREATE TABLE courses (
    id SERIAL PRIMARY KEY,
    title VARCHAR NOT NULL,
    description TEXT,
    created_by INTEGER REFERENCES users(id),
    youtube_url VARCHAR,
    thumbnail_url VARCHAR,
    total_duration INTEGER,  -- in seconds
    deadline TIMESTAMP,
    import_status VARCHAR,   -- processing | ready
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
);

-- Lessons table
-- order_index is set from the video's position in the YouTube playlist
CREATE TABLE lessons (
    id SERIAL PRIMARY KEY,
    course_id INTEGER REFERENCES courses(id),
    title VARCHAR NOT NULL,
    description TEXT,
    order_index INTEGER NOT NULL,  -- playlist order, immutable
    video_url VARCHAR,
    duration INTEGER,  -- in seconds
    phase VARCHAR,     -- Groq phase grouping
    transcript TEXT,   -- fetched on demand (SerpApi, then Supadata)
    transcript_language VARCHAR,
    transcript_is_generated BOOLEAN,
    summary TEXT,      -- Gemini-generated summary of transcript
    quiz JSON,         -- saved 10-question MCQ quiz
    quiz_generated_at TIMESTAMP,
    extraction_status VARCHAR,
    extraction_attempts INTEGER,
    extraction_error TEXT,
    processing_started_at TIMESTAMP,
    created_at TIMESTAMP DEFAULT NOW()
);

-- Timed transcript lines
CREATE TABLE transcript_segments (
    id SERIAL PRIMARY KEY,
    lesson_id INTEGER REFERENCES lessons(id),
    position INTEGER,
    start_ms INTEGER,
    duration_ms INTEGER,
    text TEXT
);

-- AI tutor chats: private per user and lesson, deleted with either
CREATE TABLE tutor_messages (
    id SERIAL PRIMARY KEY,
    user_id INTEGER REFERENCES users(id) ON DELETE CASCADE,
    lesson_id INTEGER REFERENCES lessons(id) ON DELETE CASCADE,
    role VARCHAR(16),          -- 'user' or 'assistant'
    content TEXT,
    at_seconds INTEGER,        -- the moment a question is about
    grounded BOOLEAN,          -- answers: was the transcript available
    created_at TIMESTAMP
);

-- User progress table
CREATE TABLE progress (
    id SERIAL PRIMARY KEY,
    user_id INTEGER REFERENCES users(id),
    lesson_id INTEGER REFERENCES lessons(id),
    completed BOOLEAN DEFAULT FALSE,
    completion_date TIMESTAMP,
    time_spent INTEGER,          -- in seconds
    watched_percentage FLOAT,
    notes TEXT,                  -- user's notes for this lesson
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW(),
    UNIQUE(user_id, lesson_id)
);

-- Shared course invites
CREATE TABLE course_shares (
    id SERIAL PRIMARY KEY,
    token VARCHAR,
    course_id INTEGER REFERENCES courses(id),
    owner_id INTEGER REFERENCES users(id),
    friend_id INTEGER REFERENCES users(id),
    created_at TIMESTAMP DEFAULT NOW()
);

-- In-app notifications
CREATE TABLE notifications (
    id SERIAL PRIMARY KEY,
    user_id INTEGER REFERENCES users(id),
    course_id INTEGER REFERENCES courses(id),
    message TEXT,
    type VARCHAR,
    is_read BOOLEAN,
    created_at TIMESTAMP DEFAULT NOW()
);

-- User stats
CREATE TABLE user_stats (
    id SERIAL PRIMARY KEY,
    user_id INTEGER UNIQUE REFERENCES users(id),
    total_courses_completed INTEGER DEFAULT 0,
    achievements JSONB DEFAULT '[]',
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
);

-- Create indexes for performance
CREATE INDEX idx_courses_created_by ON courses(created_by);
CREATE INDEX idx_lessons_course_id ON lessons(course_id);
CREATE INDEX idx_lessons_order_index ON lessons(course_id, order_index);
CREATE INDEX idx_progress_user_id ON progress(user_id);
CREATE INDEX idx_progress_lesson_id ON progress(lesson_id);
CREATE INDEX idx_user_stats_user_id ON user_stats(user_id);
```

---

## 🔄 API Request/Response Flow

### Example: Upload YouTube Playlist → Generate Course

```text
Frontend:
POST /api/playlists/extract
{
  "youtube_url": "https://youtube.com/playlist?list=PLxxxxx"
}

Backend Route: playlists.py
    ↓
1. Cache shortcut: same URL + user in Redis → return the existing course
2. Rate limit (10/hour) + guest quota, then create a Course with
   import_status="processing" and return it at once (202)

Background (FastAPI BackgroundTasks → tasks/import_playlist.py →
playlist_import_service.import_playlist_into_course):
3. youtube_service.extract_playlist_info(url)
   → Video list in playlist order (guests: first GUEST_MAX_PLAYLIST_VIDEOS)
4. llm_service.generate_course_phases() (Groq) → lesson.phase
5. Create lessons with order_index matching playlist position
6. import_status="ready"; redis_service.cache_curriculum() (24 h)
7. extract_videos_paced(): fill in each video's metadata (description),
   VIDEO_METADATA_DELAY_SECONDS apart
   → Transcripts are NOT fetched here; they are fetched on demand (SerpApi,
     then Supadata) when a summary or quiz needs one

Response (202): CourseDetailResponse with import_status="processing"

Frontend:
Polls GET /api/courses/{id} until import_status is "ready" (404 = import failed)
```

---

## 🔐 Authentication Flow

```text
Signup (email + password):
1. POST /api/auth/signup -> always 202 "Check your email" (no tokens, no enumeration)
   - new email: create user (email_verified=false) + user_stats, email a verify link
   - unverified email: replace the password, email a new link (old links die)
   - verified email: change nothing, email "you already have an account"
2. User opens ${FRONTEND_URL}/verify-email?token=... -> POST /api/auth/verify-email
   -> email_verified=true, returns JWT + refresh token (logged in)
   -> links work once: an already verified account gets 400 {"code": "already_verified"}
      and the page sends the user to log in

Account-link tokens (email_verify 24 h, password_reset 30 min) carry their own
`type` and `pwh` = first 16 hex of sha256(password_hash). Changing the password
invalidates them, so reset links are single-use.

Login:
1. POST /api/auth/login
2. Backend:
   - Find user by email, compare password hash (one bcrypt check either way)
   - 403 {"code": "email_not_verified"} if the email isn't verified yet
   - Generate JWT token (expires in 1h) and refresh token (expires in 30d)
3. Frontend: Store tokens

Password reset:
POST /forgot-password (always 202) -> email ${FRONTEND_URL}/reset-password?token=...
-> POST /reset-password {token, password} -> new hash, email_verified=true, logged in

Google sign-in:
- New email: verified account. Existing verified account: log in.
- Existing UNVERIFIED account: mark verified and replace the password with a random
  one, so a password set by someone who pre-registered the email stops working.

Guest demo:
POST /api/auth/guest -> 201 tokens for a fresh guest (global GUEST_DAILY_CAP per
UTC day in Redis; 429 guest_cap, 503 without Redis). One playlist import (max
GUEST_MAX_PLAYLIST_VIDEOS videos), one AI summary, one generated AI quiz and one
uncached recommendation, then 403 {"code": "guest_limit", "feature": ...}. Failed work is refunded. Guests
are deleted with all their data after GUEST_TTL_HOURS by /api/cron/retry-extractions.

Protected Routes:
- get_current_user checks the JWT and requires type "access"
- If expired: services/api.ts calls /api/auth/refresh and retries once
- If refresh fails: Redirect to login

Refresh tokens carry `pwh` (same fingerprint as link tokens), so a password reset
ends every older session: /refresh returns 401 for a mismatched `pwh`. Tokens issued
before this binding have no `pwh`; they rotate into bound tokens unless the user has
reset their password since (Redis `pw_reset:{user_id}`, 30-day TTL). Access tokens
are not checked, so they stay valid for up to 1 h after a reset.

Logout:
- Frontend: sends its refresh token to POST /api/auth/logout, clears localStorage + Zustand
- Backend: revokes the refresh token's jti in Redis (refresh also consumes jtis atomically)

WebSockets:
- POST /api/ws/ticket → short-lived ws_ticket token
- WS /api/ws/courses/{id}/ws?ticket=… (in-process ConnectionManager, single worker)
```

---

## 💾 Data Persistence

```text
PostgreSQL (Primary Database):
├─ User accounts (emails, hashed passwords)
├─ Courses (metadata)
├─ Lessons (video info, transcripts + segments, summaries, quizzes — in playlist order)
├─ Progress tracking (including per-lesson notes)
├─ Course shares, notifications
└─ User stats

Redis (Cache Layer):
├─ Revoked / consumed refresh-token jtis
├─ Cached Discover recommendations and playlist curricula (24 h)
├─ Guest daily-cap counter
└─ Rate limiting buckets

Local Storage (Frontend):
├─ JWT tokens
├─ User preferences
└─ Temporary form data

AWS EC2 EBS Storage (20GB gp3, ap-southeast-2):
├─ PostgreSQL data files
├─ Redis snapshot (RDB)
├─ Application logs
└─ Daily pg_dump backups (scripts/backup_postgres.sh, see docs/deployment/BACKUPS.md)
```
