# CLAUDE.md

Youto turns YouTube playlists into structured courses: curvy path UI, video player, TipTap notes, AI summaries.
Monorepo: `backend/` (FastAPI, Python 3.11) + `frontend/` (React 19 + Vite + TS). Open work is tracked in `PLAN.md`.

## Architecture map
```
Browser ── React SPA (Vercel) ──REST /api/*──▶ FastAPI (Docker on AWS EC2, ap-southeast-2)
   │                         └─WS /api/ws/courses/{id}/ws?ticket=…  (in-process ConnectionManager)
   │
FastAPI ─▶ PostgreSQL 16 (SQLAlchemy 2; schema via Alembic only)
        ─▶ Redis 7 (curriculum/recommendation cache, refresh-token revocation by jti, rate limits)
        ─▶ BackgroundTasks (in-process): playlist import, video metadata, emails
           (transcripts are fetched on demand when a quiz/summary needs one)
        ─▶ External: YouTube Data API v3, yt-dlp, SerpApi + Supadata (transcripts),
                     Gemini + Groq free tiers (per-feature model chains,
                     docs/architecture/AI_MODELS.md),
                     Google OAuth (tokeninfo + userinfo), Arctic Shift (Reddit), SMTP
Cron (.github/workflows/scheduled-jobs.yml) ─▶ POST /api/cron/check-overdue | /api/cron/retry-extractions
                                             + daily Postgres backup over SSH
```

### Backend (`backend/app/`)
- `main.py`: app factory, CORS, router mounting, `/api/health`, `/api/ready`, cron endpoints.
- `config.py`: the only place settings are read (`pydantic-settings`, `.env`).
- `routes/`: HTTP layer, one file per prefix (`/api/auth`, `playlists`, `courses`, `lessons`, `progress`, `notes`, `users`, `recommendations`, `notifications`, `ws`).
- `services/`: business logic and external clients (`youtube_service`, `llm_service`, `redis_service`, `auth_service`, `database`, …).
- `models/` (SQLAlchemy) · `schemas/` (Pydantic) · `tasks/` (background jobs) · `middleware/` (auth dependency, error handlers) · `utils/` (logger, validators).
- `alembic/versions/`: migrations · `tests/`: pytest (`conftest.py` provides the DB and client fixtures).

### Frontend (`frontend/src/`)
- `pages/` (routes) → `components/<feature>/` → `hooks/` → `services/` (axios via `services/api.ts`, with auto-refresh on 401) → backend.
- `store/`: Zustand (`authStore`, `courseStore`, `progressStore`, …) · `types/`: shared TS types · `__tests__/`: Vitest + RTL.
- Rich-text/notes HTML is rendered only after `DOMPurify.sanitize` (`utils/timestampParser.tsx`).

## Commands (repo root)
| Task | Command |
|---|---|
| Full stack (pg :5433, redis :6379, api :8000, web :5173) | `make up` / `make down` / `make logs` |
| Lint (ruff + oxlint + tsc) | `make lint` |
| Format / check | `make format` / `make format-check` |
| All tests (pytest on SQLite by default + vitest) | `make test` |
| Frontend build | `make build` |
| Migrations | `make migrate` |
| Pre-commit hooks | `make hooks` |

Targeted runs:
```bash
cd backend && pytest tests/test_auth.py -k refresh -q
cd frontend && npx vitest run src/__tests__/<file>
cd backend && alembic revision --autogenerate -m "<desc>"
```
Without Docker: backend `uvicorn app.main:app --reload --port 8000` (venv in `backend/.venv`), frontend `npm run dev`.

## Definition of done
Run what CI (`.github/workflows/test.yml`) runs for every side you touched:
- Backend: `ruff check app tests` · `ruff format --check app tests` · `pytest tests/`
- Frontend: `npm run lint` · `npm run format:check` · `npx tsc --noEmit` · `npm test` · `npm run build`
- Behaviour change ⇒ new or updated test. Bug fix ⇒ a regression test that fails before the fix.

## Coding rules
### Backend
- Keep routes thin: validate, authorize, call a service, return a schema. No business logic or external HTTP in routes.
- **Authorization on every resource route:** check that `current_user` owns the course or has it shared (`CourseShare`) before reading or mutating course/lesson/progress data. Never trust IDs from the path alone.
- Tokens carry `type` (`access` | `refresh` | `ws_ticket`). Every verifier must check the expected type.
- Read settings via `from app.config import settings`, never `os.getenv`. Add new vars to `Settings` and to the `.env.example` files.
- Log with `app.utils.logger.logger`, never `print`. Don't put exception text in client-facing `detail`.
- Slow work (yt-dlp, LLM, SMTP) belongs in `BackgroundTasks`/`tasks/`, not on the request path.
- Model change ⇒ Alembic migration. Review `upgrade()` and `downgrade()`, and keep a single head (`alembic heads`).
- Ruff: line length 100, double quotes.

### Frontend
- Function components + hooks. Network calls only in `src/services/`, global state only in `src/store/`, types in `src/types/`.
- Tailwind for styling (no inline styles). Accessible primitives from `react-aria-components` where available.
- Sanitize any HTML from users or the API with DOMPurify before rendering.
- Env vars must start with `VITE_` and be listed in `frontend/.env.example`.

### General
- Match patterns in neighbouring files. Ask before adding a dependency.
- Never commit secrets (`.env`, `*.pem`, `*.key`, `cookies.txt`); gitleaks runs in pre-commit.
- Never weaken auth, CORS (`ALLOWED_ORIGINS`) or token checks to make something work.

## Git & PR rules
- Branch from `main`: `feat/…`, `fix/…`, `docs/…`, `chore/…`, `refactor/…`. Never push to `main`.
- Conventional Commits: `type(scope): imperative summary`, e.g. `fix(auth): reject refresh tokens on access routes`.
- Small, focused PRs. Fill in `.github/PULL_REQUEST_TEMPLATE.md` honestly, leaving unchecked anything you didn't run.
- When behaviour, APIs, env vars or ops change, update `README.md` / `docs/` and add a dated entry to `docs/Progress.md`.
- Merging to `main` triggers `build-and-deploy.yml` (tests → build → Trivy gate → GHCR push → migrate → EC2 deploy → health check with auto-rollback), so treat merges as releases. Roll back by running that workflow manually with an earlier commit SHA as `image_tag`.

## Code graph (Graphify)
`graphify-out/graph.json` is a committed knowledge graph of the code (see `docs/architecture/GRAPHIFY.md`).
- For "where is X / who calls X / how do A and B connect", query the graph before grepping or reading files: `graphify explain "X"`, `graphify callers X`, `graphify path "A" "B"`, `graphify query "<question>"`. Then read only the lines it points to. If `graphify` isn't installed, prefix with `uvx --from 'graphifyy==0.9.130'`.
- `graphify-out/GRAPH_REPORT.md` is the architecture overview (hubs, subsystems, import cycles).
- Rebuild after code changes with `GRAPHIFY_BACKEND=none graphify update .` (local, no LLM, no API cost), then `cp graphify-out/graph.html frontend/public/code-graph.html` (public map at `youto.app/code-graph.html`), and commit the result. A large `graph.json` diff is expected.

## Gotchas
- Dev compose hardcodes Postgres `postgres/postgres`. Root `.env` `POSTGRES_*` values only apply to `docker-compose.prod.yml`.
- `make test` defaults to SQLite while CI uses Postgres 16, so Postgres-only SQL can pass locally and fail in CI.
- The schema comes only from Alembic (root revision `0000_baseline`); the app no longer runs `create_all` at startup. Run `make migrate` (dev compose does it on start). Tests still use `create_all`.
- The WebSocket manager is in-process, so broadcasts don't cross multiple uvicorn workers or containers.
- `BackgroundTasks` die with the process. `/api/cron/retry-extractions` is the recovery path.
