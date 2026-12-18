# YouTube Course Converter (Youto)

Convert any YouTube playlist into a structured course with a curvy path UI, video player, and per-lesson notes.

## Features

- **Rich Text Note-Taking**: A fully-featured WYSIWYG editor (powered by TipTap) for taking complex notes with formatting, lists, highlights, and inline code.
- **Interactive Timestamps**: Type a timestamp (e.g. `01:23`) in your notes, and it automatically becomes a clickable button that jumps the video to that exact moment—even if it's styled or highlighted!
- **AI Video Summaries & Course Phasing**: Each AI feature has its own chain of free models (Gemini Flash-Lite, Gemma 4, Gemini 4 Hydrogen, Groq gpt-oss) with automatic fallback, see [AI_MODELS.md](docs/architecture/AI_MODELS.md). Summaries come from transcripts (or video metadata/title when transcripts are unavailable), and Groq groups playlists into logical modules.
- **AI Quizzes**: Each lesson can generate a 10-question multiple-choice quiz from its transcript with Gemini (JSON output against a fixed schema). Questions appear one at a time with right/wrong feedback and an explanation, then a score. Quizzes are saved per lesson, so Gemini runs once per video; generation is limited to 10 per user per hour.
- **Google OAuth Authentication**: Seamless, one-click sign-in and auto-signup using Google OAuth, integrated directly into the frontend and verified securely on the backend via Google's `userinfo` endpoint.
- **Email & Password Accounts**: Sign up with email and password; the account works once the email is verified, with password reset by email. A Google sign-in for an unverified email takes the account over and discards its password.
- **AI Tutor ("Ask about this video")**: Click the mascot on a lesson and ask a doubt, optionally about the moment the video is at (or a time you type, like 4:32). The AI answers from the transcript around that moment plus its own knowledge, and every time it cites is a button that plays the video from there. Chats are saved per user and video; 30 questions per user per hour. See [docs/product/AI_TUTOR.md](docs/product/AI_TUTOR.md).
- **Guest Demo**: Visitors can try everything without signing up: one playlist import, one AI summary, one AI quiz, three AI tutor questions and one course recommendation per guest (imports keep the first 15 videos). Guest accounts are deleted after 24 hours.
- **Guided Tour**: A first-time, signed-out visitor is asked once whether they want a 6-step tour of the home page; the navbar's Tour button replays it.
- **AI Mascot**: A little purple sphere in the corner whose eyes follow your cursor. Drag it anywhere; click it for the page's AI actions. It flies to whichever AI feature is working (summary, quiz, Discover) and leads the guided tour.
- **Transcripts on Demand**: Transcripts (with timestamps) come from SerpApi, with Supadata as the backup, both on free tiers. They are fetched only when a quiz, summary or tutor question needs one and then saved. Video metadata comes from yt-dlp and the YouTube Data API v3.
- **Curvy Path UI**: Visualize your course progress along a beautifully animated, winding SVG path. The dotted line dynamically turns green up to your currently active video!
- **Course Discovery**: Find new courses: YouTube playlist search plus sentiment from historical Reddit data (Arctic Shift / PullPush), with Gemini picking the best playlist and saying why.

## Stack

| Layer | Tech |
|-------|------|
| Frontend | React 19 + Vite + TypeScript + Tailwind CSS + TipTap |
| State | Zustand |
| Backend | FastAPI (Python 3.11) + `BackgroundTasks` + Cron Recovery |
| Database | PostgreSQL 16 (SQLAlchemy + Alembic) |
| Cache | Redis 7 |
| AI | Google Gemini and Gemma (summaries, quizzes, tutor answers, recommendations) + Groq (playlist phase grouping, recommendations) |
| Video | yt-dlp, YouTube Data API v3, SerpApi & Supadata (transcripts) |
| Sentiment | Arctic Shift (PullPush) for historical Reddit data |
| Auth | JWT + bcrypt + Google OAuth (`@react-oauth/google`) |
| Deploy | AWS EC2 (`ap-southeast-2`) + Docker + GitHub Actions (GHCR + Trivy) + Vercel |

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
        Redis[("Redis 7<br/>Cache, Rate Limits, Token Revocation")]

        FastAPI -->|"SQLAlchemy ORM"| Postgres
        FastAPI -->|"Cache"| Redis
        Tasks -->|"Write Import Status & Metadata"| Postgres
    end

    subgraph External ["External Integrations"]
        GoogleAuth["Google Identity (OAuth 2.0)"]
        YT["YouTube Data API v3 & yt-dlp"]
        Transcripts["SerpApi, then Supadata (Transcripts)"]
        Gemini["Google Gemini API (Summaries, Quizzes)"]
        Groq["Groq API (Course Phasing)"]
        Reddit["Arctic Shift / PullPush API"]

        FastAPI -->|"Verify Auth"| GoogleAuth
        FastAPI -->|"Community Sentiment"| Reddit
        FastAPI -->|"Phase Grouping"| Groq
        Tasks -->|"Fetch Playlist / Metadata"| YT
        FastAPI -->|"On-Demand Transcripts"| Transcripts
        FastAPI -->|"AI Summaries & Quizzes"| Gemini
    end
```

## Local Development

### Prerequisites
- Docker + Docker Compose
- Node 20+
- Python 3.11+

### 1. Clone & configure env

```bash
git clone https://github.com/cozyneurons/Youto.git
cd Youto

# Dev compose reads API keys from backend/.env only
cp backend/.env.example backend/.env
# Edit backend/.env — fill in YOUTUBE_API_KEY, GEMINI_API_KEY, GROQ_API_KEY
```

The dev stack (`docker-compose.yml`) is local-only. It hardcodes throwaway Postgres credentials (`postgres`/`postgres`) and sets `DATABASE_URL`, `REDIS_URL` and `APP_ENV=development` itself, so you don't need a root `.env`. The root `.env` (from the root `.env.example`) is only for `docker-compose.prod.yml` on the server.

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
make logs          # Follow Docker Compose logs
make lint          # Run backend (ruff) + frontend (oxlint, tsc)
make format        # Auto-format backend (ruff) + frontend (prettier)
make format-check  # Verify code formatting
make test          # Run backend (pytest) + frontend (vitest)
make build         # Build the frontend production bundle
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
# Edit .env — the defaults point at Postgres on localhost:5432 and Redis on localhost:6379.
# If Postgres comes from `make up`, use port 5433 instead:
#   DATABASE_URL=postgresql://postgres:postgres@localhost:5433/youto
alembic upgrade head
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

Backend settings are read in `backend/app/config.py` (plus `LOG_*` in `app/utils/logger.py`). Put them in `backend/.env` for local development, or in the server's root `.env` for production. Both `.env.example` files list every variable.

| Variable | Description | Default |
|----------|-------------|---------|
| `DATABASE_URL` | PostgreSQL URL. Dev compose sets `…@postgres:5432/youto` (container network). Running the backend on your host against `make up`'s Postgres means `localhost:5433`. Prod compose builds it from `POSTGRES_*` | `postgresql://postgres:postgres@localhost:5432/youto` |
| `POSTGRES_USER` / `POSTGRES_PASSWORD` / `POSTGRES_DB` | Prod compose only (root `.env`) | *(required in production)* |
| `REDIS_URL` | Redis URL (compose sets `redis://redis:6379`) | `redis://localhost:6379` |
| `APP_ENV` | `production` enforces secret checks at startup; `development` / `test` relax them | `production` |
| `SECRET_KEY` | JWT signing secret. Outside development/test, startup fails if it is a placeholder or shorter than 32 characters | *(required)* |
| `ALGORITHM` / `ACCESS_TOKEN_EXPIRE_MINUTES` / `REFRESH_TOKEN_EXPIRE_DAYS` | JWT settings | `HS256` / `60` / `30` |
| `CRON_SECRET` | Secret for `/api/cron/*`, sent as the `X-Cron-Secret` header. Must differ from `SECRET_KEY` | *(empty: cron endpoints return 503)* |
| `YOUTUBE_API_KEY` | YouTube Data API v3 key | *(required for Discover page)* |
| `SERPAPI_API_KEY` | SerpApi key for transcripts (free: 250 a month, 50 an hour). Tried first | *(empty)* |
| `SUPADATA_API_KEY` | Supadata key, the transcript backup (free: 100 a month) | *(empty)* |
| `GEMINI_API_KEY` | Google Gemini API key | *(required for summaries and AI recommendations)* |
| `GROQ_API_KEY` | Groq API key (free). Used first for phase grouping and recommendations | *(empty: those features use Gemini, and phases fall back to equal chunks if neither key is set)* |
| `AI_SUMMARY_MODELS` / `AI_QUIZ_MODELS` | Models for AI summaries / quizzes, tried in order. Entries are `gemini:<model>` or `groq:<model>` (comma-separated or JSON list). See [AI_MODELS.md](docs/architecture/AI_MODELS.md) | `gemini:gemini-3.5-flash-lite,gemini:gemini-3.8-flash,gemini:gemini-4-hydrogen` |
| `AI_RECOMMENDATION_MODELS` | Models for Discover recommendations | `groq:openai/gpt-oss-120b,gemini:gemma-4-31b-it,gemini:gemini-3.5-flash-lite` |
| `AI_PHASES_MODELS` | Models for playlist phase grouping | `groq:openai/gpt-oss-20b,groq:openai/gpt-oss-120b,gemini:gemini-3.5-flash-lite` |
| `AI_TUTOR_MODELS` | Models for the AI tutor ("Ask about this video") | `gemini:gemma-4-31b-it,gemini:gemini-3.5-flash-lite,gemini:gemini-4-hydrogen` |
| `GEMINI_MODELS` | Gemini-only fallback list for code that doesn't name a feature | `gemini-3.5-flash-lite,gemini-3.8-flash,gemini-4-hydrogen` |
| `GOOGLE_CLIENT_ID` | Client ID for Google OAuth login verification | *(required for Google OAuth)* |
| `ALLOWED_ORIGINS` | CORS origins, as a JSON array or comma-separated list | `https://youto.app`, `https://www.youto.app`, `http://localhost:5173`, `http://localhost:3000` |
| `CORS_ORIGIN_REGEX` | Extra origins by regex (empty disables) | this project's Vercel previews: `^https://youto-[a-z0-9-]+-cozyneurons-projects\.vercel\.app$` |
| `SMTP_HOST` / `SMTP_PORT` / `SMTP_USERNAME` / `SMTP_PASSWORD` / `SMTP_FROM_EMAIL` | Outgoing email (email verification, password reset, welcome, overdue). Empty host disables sending. With `APP_ENV` `development` or `test`, verify/reset links are also logged at INFO so you can test without SMTP | *(empty)* / `587` / … / `noreply@youto.app` |
| `FRONTEND_URL` | Public web app URL used for links in emails (`/verify-email`, `/reset-password`, `/login`). Production: `https://youto.app` | `http://localhost:5173` |
| `GUEST_DAILY_CAP` | Max guest demo accounts created per UTC day (all visitors). Counted in Redis; without Redis, guest creation answers 503 | `50` |
| `GUEST_TTL_HOURS` | Guests and all their data are deleted this many hours after creation (by the `retry-extractions` cron, every 6 h) | `24` |
| `VIDEO_METADATA_DELAY_SECONDS` | Seconds between videos when imports and the retry cron fetch video metadata | `2` |
| `GUEST_MAX_PLAYLIST_VIDEOS` | Videos kept from a guest's playlist import (each video may cost a Gemini call) | `15` |
| `LOG_FORMAT` | `json` for structured logs, anything else for text | `text` |
| `LOG_LEVEL` | Python log level | `INFO` |

Frontend (`frontend/.env`, or Vercel env vars): `VITE_API_URL` (backend base URL) and `VITE_GOOGLE_CLIENT_ID` (Google OAuth button).

## Architecture & Documentation

- **Architecture**: [Frontend](./docs/architecture/Yt-Cr-Frontend.md), [Backend](./docs/architecture/Yt-Cr-Backend.md), [System](./docs/architecture/Yt-Cr-System.md), and [v2 Plan](./docs/architecture/Yt-Cr-v2.md)
- **Code map**: [Open the interactive code graph](https://youto.app/code-graph.html) (every file and function, and how they connect; built with [Graphify](./docs/architecture/GRAPHIFY.md))
- **Deployment**: [Production Guide](./docs/deployment/PRODUCTION_GUIDE.md), [Backups](./docs/deployment/BACKUPS.md)
- **SDLC Roadmap & Checklist**: [SDLC Setup](./docs/SDLC_SETUP.md)
- **Engineering Suggestions**: [Suggestions](./docs/SUGGESTIONS.md) · open audit follow-ups in [PLAN.md](./PLAN.md)
- **Product**: [Guest demo rules](./docs/product/GUEST_DEMO.md), [Guided tour](./docs/product/GUIDED_TOUR.md), [AI agent plan](./docs/product/AI_AGENT.md), [AI mascot](./docs/product/AI_MASCOT.md)
- **Contributing & Security**: [Contributing](./CONTRIBUTING.md) · [Security Policy](./SECURITY.md)
- **Changelog / Progress**: [Progress](./docs/Progress.md)

## License

Copyright (c) 2026 cozyneurons. All rights reserved. See [LICENSE](./LICENSE). The code is public to read, but no reuse is permitted without permission.
