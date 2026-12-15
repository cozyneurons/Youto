# YouTube Course Converter (Youto)

Convert any YouTube playlist into a structured course with a curvy path UI, video player, and per-lesson notes.

## Features

- **Rich Text Note-Taking**: A fully-featured WYSIWYG editor (powered by TipTap) for taking complex notes with formatting, lists, highlights, and inline code.
- **Interactive Timestamps**: Type a timestamp (e.g. `01:23`) in your notes, and it automatically becomes a clickable button that jumps the video to that exact moment—even if it's styled or highlighted!
- **AI Video Summaries & Course Phasing**: Uses Google Gemini (`gemini-3.5-flash-lite` with automatic fallback models) to summarize lessons from transcripts (or video metadata/title when transcripts are unavailable), plus Groq (`llama-3.1-8b-instant`) for grouping playlists into logical modules.
- **Google OAuth Authentication**: Seamless, one-click sign-in and auto-signup using Google OAuth, integrated directly into the frontend and verified securely on the backend via Google's `userinfo` endpoint.
- **Robust Transcript & Metadata Fetching**: Uses `youtube-transcript-api` and `yt-dlp` (with optional `YOUTUBE_COOKIES_PATH` support), backed by YouTube Data API v3 metadata fallback.
- **Curvy Path UI**: Visualize your course progress along a beautifully animated, winding SVG path. The dotted line dynamically turns green up to your currently active video!
- **Course Discovery**: Find new courses with sentiment analysis backed by historical Reddit data (Arctic Shift / PullPush).

## Stack

| Layer | Tech |
|-------|------|
| Frontend | React 19 + Vite + TypeScript + Tailwind CSS + TipTap |
| State | Zustand |
| Backend | FastAPI (Python 3.11) + `BackgroundTasks` + Cron Recovery |
| Database | PostgreSQL 16 (SQLAlchemy + Alembic) |
| Cache | Redis 7 |
| AI | Google Gemini (lesson summaries) + Groq (playlist phase grouping) |
| Video | yt-dlp, youtube-transcript-api, & YouTube Data API v3 |
| Sentiment | Arctic Shift (PullPush) for historical Reddit data |
| Auth | JWT + bcrypt + Google OAuth (`@react-oauth/google`) |
| Deploy | AWS EC2 (`ap-southeast-2`) + Docker + GitHub Actions (GHCR + Trivy) + Vercel / Netlify |

## System Architecture

```mermaid
flowchart TD
    subgraph Client ["Client Layer"]
        Browser["User Browser"]
        SPA["React 19 + Vite SPA<br/>Tailwind CSS, TipTap Editor, Zustand"]
        Browser -->|"HTTPS / WSS"| SPA
    end

    subgraph AppServer ["Application Server (AWS EC2)"]
        FastAPI["FastAPI Backend (Python 3.11)<br/>REST API, WebSockets, JWT & Google Auth"]
        Tasks["FastAPI BackgroundTasks<br/>& Cron Recovery Endpoints"]
        SPA -->|"REST Requests & WebSockets"| FastAPI
        FastAPI -->|"Async Extraction"| Tasks
    end

    subgraph DataPlane ["Data & Caching"]
        Postgres[("PostgreSQL 16<br/>Courses, Lessons, Notes, Progress")]
        Redis[("Redis 7<br/>Response Cache")]

        FastAPI -->|"SQLAlchemy ORM"| Postgres
        FastAPI -->|"Cache"| Redis
        Tasks -->|"Write Status, Transcripts & Summaries"| Postgres
    end

    subgraph External ["External Integrations"]
        GoogleAuth["Google Identity (OAuth 2.0)"]
        YT["YouTube Data API v3, yt-dlp & Captions"]
        Gemini["Google Gemini API (Summaries)"]
        Groq["Groq API (Course Phasing)"]
        Reddit["Arctic Shift / PullPush API"]

        FastAPI -->|"Verify Auth"| GoogleAuth
        FastAPI -->|"Community Sentiment"| Reddit
        FastAPI -->|"Phase Grouping"| Groq
        Tasks -->|"Fetch Transcripts / Metadata"| YT
        FastAPI -->|"AI Summarization"| Gemini
    end
```

## Local Development

### Prerequisites
- Docker + Docker Compose
- Node 20+
- Python 3.11+

### 1. Clone & configure env

```bash
git clone <repo>
cd youtube-course-converter

# Set up root and backend environment variables for Docker Compose
cp .env.example .env
cp backend/.env.example backend/.env
# Edit .env and backend/.env — fill in YOUTUBE_API_KEY, GEMINI_API_KEY, and SECRET_KEY
```

### 2. Start all services with Docker Compose

```bash
docker compose up -d
```

This starts:
- **postgres** on port 5433 (mapped to container 5432)
- **redis** on port 6379
- **backend** (FastAPI) on port 8000
- **frontend** (Vite) on port 5173

### 3. Access

| Service | URL |
|---------|-----|
| Frontend | http://localhost:5173 |
| Backend API | http://localhost:8000 |
| API Docs | http://localhost:8000/docs |

### 4. Common Developer Commands (`Makefile`)

```bash
make up            # Start Docker Compose stack
make down          # Stop Docker Compose stack
make lint          # Run backend (ruff) + frontend (oxlint, tsc)
make format-check  # Verify code formatting
make test          # Run backend (pytest) + frontend (vitest)
make migrate       # Apply Alembic database migrations
make hooks         # Install local pre-commit hooks
```

## Development without Docker

### Backend

```bash
cd backend
python -m venv .venv
source .venv/bin/activate  # or .venv\Scripts\activate on Windows
pip install -r requirements.txt
cp .env.example .env
# Edit .env — set DATABASE_URL, REDIS_URL, etc.
uvicorn app.main:app --reload --port 8000
```

### Frontend

```bash
cd frontend
npm install
cp .env.example .env
# Edit .env — set VITE_API_URL=http://localhost:8000
npm run dev
```

## Environment Variables

### Project Root (`.env`) for Docker Compose

| Variable | Description | Default |
|----------|-------------|---------|
| `DATABASE_URL` | PostgreSQL connection string | `postgresql://postgres:postgres@localhost:5432/youto` |
| `REDIS_URL` | Redis connection string | `redis://localhost:6379` |
| `APP_ENV` | `production` enforces secret checks at startup; `development` / `test` relax them | `production` |
| `SECRET_KEY` | JWT signing secret. Outside development/test, startup fails if it is a placeholder or shorter than 32 characters | *(required)* |
| `CRON_SECRET` | Secret for `/api/cron/*`, sent as the `X-Cron-Secret` header. Must differ from `SECRET_KEY` | *(empty: cron endpoints return 503)* |
| `YOUTUBE_API_KEY` | YouTube Data API v3 Key | *(required for Discover page)* |
| `GEMINI_API_KEY` | Google Gemini API key | *(required for summaries and AI recommendations)* |
| `GEMINI_MODELS` | Gemini models tried in order for summaries and recommendations (comma-separated) | `gemini-3.5-flash-lite,gemini-3.8-flash,gemini-flash-latest,gemini-3.5-flash` |
| `GROQ_MODEL` | Groq model for playlist phase grouping | `llama-3.1-8b-instant` |
| `GOOGLE_CLIENT_ID` | Client ID for Google OAuth login verification | *(required for Google OAuth)* |
| `VITE_GOOGLE_CLIENT_ID` | Client ID for Google OAuth login button | *(required in frontend .env)* |
| `ALLOWED_ORIGINS` | CORS origins (JSON array) | `["http://localhost:5173"]` |

## Architecture & Documentation

- **Architecture**: [Frontend](./docs/architecture/Yt-Cr-Frontend.md), [Backend](./docs/architecture/Yt-Cr-Backend.md), [System](./docs/architecture/Yt-Cr-System.md), and [v2 Plan](./docs/architecture/Yt-Cr-v2.md)
- **Deployment**: [Production Guide](./docs/deployment/PRODUCTION_GUIDE.md)
- **SDLC Roadmap & Checklist**: [SDLC Setup](./docs/SDLC_SETUP.md)
- **Engineering Suggestions**: [Suggestions](./docs/SUGGESTIONS.md)
- **Contributing & Security**: [Contributing](./CONTRIBUTING.md) · [Security Policy](./SECURITY.md)
- **Changelog / Progress**: [Progress](./docs/Progress.md)
