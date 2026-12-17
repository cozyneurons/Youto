# YouTube Course Converter - Backend Architecture

## ⚙️ BACKEND ARCHITECTURE

```text
backend/
├── app/
│   ├── main.py                      # FastAPI app initialization
│   ├── config.py                    # Configuration & environment
│   │
│   ├── models/                      # SQLAlchemy ORM models
│   │   ├── base.py                  # Base model class
│   │   ├── user.py                  # User model
│   │   │   ├── id, email, password_hash
│   │   │   ├── name, avatar_url
│   │   │   ├── created_at, updated_at
│   │   │   └── relationships: courses, progress
│   │   │
│   │   ├── course.py                # Course model
│   │   │   ├── id, title, description
│   │   │   ├── created_by (user_id)
│   │   │   ├── youtube_url, thumbnail
│   │   │   ├── total_duration
│   │   │   └── relationships: lessons, progress
│   │   │
│   │   ├── lesson.py                # Lesson model
│   │   │   ├── id, title, description
│   │   │   ├── course_id, order_index  # order_index = playlist video position
│   │   │   ├── video_url, duration
│   │   │   ├── transcript, summary
│   │   │   └── relationships: progress
│   │   │
│   │   ├── progress.py              # User progress tracking
│   │   │   ├── id, user_id, lesson_id
│   │   │   ├── completed, completion_date
│   │   │   ├── time_spent
│   │   │   ├── watched_percentage
│   │   │   └── notes (TEXT)         # User's notes for this lesson
│   │   │
│   │   └── user_stats.py            # Basic stats
│   │       ├── id, user_id
│   │       ├── total_courses_completed
│   │       └── achievements (JSON)
│   │
│   ├── schemas/                     # Pydantic request/response models
│   │   ├── base.py
│   │   ├── user.py
│   │   │   ├── UserCreate
│   │   │   ├── UserLogin
│   │   │   └── UserResponse
│   │   ├── course.py
│   │   │   ├── CourseCreate
│   │   │   ├── CourseResponse
│   │   │   └── CourseDetailResponse
│   │   ├── lesson.py
│   │   ├── progress.py
│   │   └── playlist.py
│   │       └── PlaylistExtractRequest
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
│   │   │   ├── POST /extract        # Extract playlist → create course + lessons
│   │   │   ├── GET /{id}
│   │   │   └── GET /user/my-uploads
│   │   │
│   │   ├── courses.py               # /api/courses/*
│   │   │   ├── GET / (list all)
│   │   │   ├── GET /{id} (details)
│   │   │   ├── POST / (create)
│   │   │   ├── PUT /{id}
│   │   │   └── DELETE /{id}
│   │   │
│   │   ├── lessons.py               # /api/lessons/*
│   │   │   ├── GET /course/{course_id}   # Returns lessons in order_index order
│   │   │   ├── GET /{id}
│   │   │   └── GET /{id}/summary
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
│   │   └── users.py                 # /api/users/*
│   │       ├── GET /profile
│   │       ├── PUT /profile
│   │       └── GET /stats
│   │
│   ├── services/                    # Business logic layer
│   │   ├── __init__.py
│   │   ├── youtube_service.py       # YouTube extraction
│   │   │   ├── extract_playlist_info(url)    # Returns videos in playlist order
│   │   │   ├── extract_video_metadata(url)
│   │   │   ├── get_captions(video_id)
│   │   │   └── get_thumbnail(video_id)
│   │   │
│   │   ├── llm_service.py           # Gemini API integration
│   │   │   ├── generate_summary(transcript)  # Per-video summary only
│   │   │   └── _call_gemini(prompt)          # Internal Gemini API wrapper
│   │   │
│   │   ├── database.py              # Database operations
│   │   │   ├── get_user_by_email()
│   │   │   ├── create_course()
│   │   │   ├── create_lesson()
│   │   │   ├── update_progress()
│   │   │   ├── get_user_stats()
│   │   │   ├── get_notes(user_id, lesson_id)
│   │   │   └── save_notes(user_id, lesson_id, notes)
│   │   │
│   │   ├── redis_service.py         # Redis caching
│   │   │   ├── cache_curriculum(key, data)
│   │   │   ├── get_cached_curriculum(key)
│   │   │   ├── cache_progress(user_id, data)
│   │   │   └── invalidate_cache(key)
│   │   │
│   │   ├── auth_service.py          # Authentication
│   │   │   ├── hash_password()
│   │   │   ├── verify_password()
│   │   │   ├── create_access_token()
│   │   │   └── verify_token()
│   │   │
│   │   ├── email_service.py         # Email notifications
│   │   │   ├── send_welcome_email()
│   │   │   └── send_course_completed()
│   │   │
│   │   └── s3_service.py            # (Optional) AWS S3
│   │       ├── upload_file()
│   │       ├── get_file_url()
│   │       └── delete_file()
│   │
│   ├── middleware/
│   │   ├── auth_middleware.py       # JWT verification
│   │   ├── cors_middleware.py       # CORS headers
│   │   └── error_handler.py         # Global error handling
│   │
│   ├── tasks/                       # BackgroundTasks & cron recovery tasks
│   │   ├── check_overdue.py         # Check overdue course deadlines
│   │   ├── extract_video.py         # Extract video captions & metadata (async)
│   │   ├── generate_summaries.py    # Generate per-video summaries via Gemini (legacy helper)
│   │   ├── retry_extractions.py     # Recover stalled/failed extractions via cron endpoint
│   │   └── send_notifications.py    # Send notification emails (async)
│   │
│   ├── utils/
│   │   ├── validators.py            # Form/data validators
│   │   ├── constants.py             # App constants
│   │   ├── logger.py                # Logging setup
│   │   └── helpers.py               # Helper functions
│   │
│   └── __init__.py
│
├── tests/                           # Unit & integration tests
│   ├── test_auth.py
│   ├── test_courses.py
│   ├── test_progress.py
│   └── test_youtube_service.py
│
├── requirements.txt                 # Python dependencies
├── Dockerfile
├── docker-compose.yml              # Local dev database setup
├── .dockerignore
├── .env.example
├── alembic.ini                     # Database migration config
├── alembic/
│   └── versions/                   # Migration files
└── README.md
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
Service Layer (services/*)
    ├─ Check Redis cache
    ├─ Query PostgreSQL
    ├─ Call Gemini API (if needed — summaries only)
    └─ Update Redis cache
    ↓
Response (Pydantic model)
    ↓
Client
```

---

## 🗄️ DATABASE SCHEMA

```sql
-- Users table
CREATE TABLE users (
    id SERIAL PRIMARY KEY,
    email VARCHAR UNIQUE NOT NULL,
    password_hash VARCHAR NOT NULL,
    name VARCHAR,
    avatar_url VARCHAR,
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
    transcript TEXT,
    summary TEXT,      -- Gemini-generated summary of transcript
    created_at TIMESTAMP DEFAULT NOW()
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
Services:
1. youtube_service.extract_playlist_info(url)
   → Get video list in playlist order
   → For each video: title, duration, thumbnail, video_url

2. For each video (async via FastAPI BackgroundTasks):
   extract_video_task(video_id, lesson_id)
   → Fetch video metadata (description); transcripts are fetched on demand via SerpApi/Supadata
   → Fallback to YouTube metadata / title if captions are unavailable
   → On-demand summary via llm_service.generate_summary() (Gemini fallback chain)

3. database.create_course() + create_lessons()
   → Lessons stored with order_index matching playlist position
   → Store in PostgreSQL

4. redis_service.cache_curriculum()
   → Cache for 24 hours

Response:
{
  "course_id": 123,
  "title": "Python Fundamentals",
  "lessons": [
    {
      "id": 1,
      "title": "Variables & Types",
      "order_index": 0,
      "duration": 1200,
      "thumbnail_url": "...",
      "summary": "This video covers..."
    },
    ...
  ]
}

Frontend:
Receives course_id → Redirect to /course/123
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
- Middleware checks JWT validity
- If expired: Use refresh token to get new JWT
- If invalid: Redirect to login

Logout:
- Frontend: Clear localStorage + Zustand
- Backend: (Optional) Blacklist token in Redis
```

---

## 💾 Data Persistence

```text
PostgreSQL (Primary Database):
├─ User accounts (emails, hashed passwords)
├─ Courses (metadata)
├─ Lessons (video info, transcripts, summaries — in playlist order)
├─ Progress tracking (including per-lesson notes)
└─ User stats

Redis (Cache Layer):
├─ User sessions
├─ Cached Gemini responses (summaries)
├─ Recent lesson data
└─ Rate limiting buckets

Local Storage (Frontend):
├─ JWT tokens
├─ User preferences
└─ Temporary form data

AWS EC2 EBS Storage (20GB gp3, ap-southeast-2):
├─ PostgreSQL data files
├─ Redis snapshot (RDB)
├─ Application logs
└─ Video metadata/thumbnails
```
