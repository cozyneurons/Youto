# CLAUDE.md

Youto turns YouTube playlists into structured courses: curvy path UI, video player, rich-text notes, AI summaries.
Monorepo: `backend/` (FastAPI, Python 3.11) + `frontend/` (React 19 + Vite + TS). See `README.md` for full setup.

## Stack
- **Frontend:** React 19, Vite, TypeScript (strict), Tailwind 3, Zustand, React Router 7, TipTap, GSAP, react-aria-components, axios.
- **Backend:** FastAPI, SQLAlchemy 2 + Alembic, PostgreSQL 16, Redis 7, Pydantic v2 (`pydantic-settings`), JWT + bcrypt + Google OAuth.
- **AI/data:** Gemini (lesson summaries), Groq (playlist phase grouping), yt-dlp + youtube-transcript-api + YouTube Data API v3, Arctic Shift/PullPush (Reddit sentiment).
- **Deploy:** Docker, GitHub Actions (GHCR + Trivy) → AWS EC2; frontend on Vercel/Netlify.

## Layout
- `backend/app/`: `routes/` (HTTP + `ws.py`), `services/` (business logic, external APIs), `models/` (SQLAlchemy), `schemas/` (Pydantic), `tasks/` (BackgroundTasks + cron recovery), `middleware/`, `utils/`, `config.py` (settings).
- `backend/alembic/versions/`: migrations. `backend/tests/`: pytest.
- `frontend/src/`: `pages/`, `components/<feature>/`, `hooks/`, `services/` (API calls via `services/api.ts`), `store/` (Zustand), `types/`, `__tests__/`.
- `docs/`: architecture, deployment guide, `Progress.md` (changelog).

## Commands (run from repo root)
- `make up` / `make down`: Docker Compose stack (postgres :5433, redis :6379, backend :8000, frontend :5173).
- `make lint`: ruff + oxlint + `tsc --noEmit`.
- `make format` / `make format-check`: ruff format + prettier.
- `make test`: pytest (defaults to SQLite) + vitest.
- `make build`: frontend production build.
- `make migrate`: `alembic upgrade head`.
- Single test: `cd backend && pytest tests/test_courses.py -k name` · `cd frontend && npx vitest run path/to/file`.

## Definition of done
Before saying a change is finished, run what CI runs (`.github/workflows/test.yml`) for the side you touched:
- Backend: `ruff check app tests`, `ruff format --check tests`, `pytest tests/`.
- Frontend: `npm run lint`, `npm run format:check`, `npx tsc --noEmit`, `npm test`, `npm run build`.
Add or update tests for any behaviour change.

## Conventions
- **Commits:** Conventional Commits, e.g. `feat(lessons): ...`, `fix(ci): ...`.
- **Backend:** keep routes thin and put logic in `services/`. Request/response shapes go in `schemas/`. Read config only through `app/config.py` settings. Ruff (line length 100, double quotes).
- **Models:** any change to `backend/app/models/` needs an Alembic migration (`alembic revision --autogenerate -m "..."`). Review both `upgrade()` and `downgrade()`, and keep a single head.
- **Frontend:** functional components + hooks. API calls go only in `src/services/`, shared types in `src/types/`, global state in Zustand stores. Style with Tailwind, not inline styles. Prettier formatting.
- **User HTML** (notes, rich text) must be sanitized with DOMPurify before rendering.
- Match existing patterns in neighbouring files before introducing new ones. Ask before adding dependencies.

## Security
- Never commit secrets: `.env`, `.pem`, `.key`, `cookies.txt`. Pre-commit runs gitleaks.
- New env vars: add a placeholder to the matching `.env.example` (root, `backend/`, or `frontend/`) and document it in `README.md`.
- Never weaken auth, CORS (`ALLOWED_ORIGINS`) or token checks to make something work.

## Docs
When behaviour, APIs or env vars change, update `README.md` / `docs/` and add an entry to `docs/Progress.md`.
