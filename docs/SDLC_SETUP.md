# SDLC Setup & Cleanup Roadmap

This document tracks all step-by-step changes required to standardize **Youto** as a clean, production-grade SDLC repository.

---

## Phase 1: Repository & Folder Cleanup

- [x] **Move planning & architecture docs into `docs/`**
  - `docs/architecture/` (`Yt-Cr-Frontend.md`, `Yt-Cr-Backend.md`, `Yt-Cr-System.md`, `Yt-Cr-v2.md`)
  - `docs/deployment/` (`PRODUCTION_GUIDE.md`)
  - `docs/Progress.md`
- [x] **Remove leftover local/untracked junk** (`backend/celerybeat-schedule`, `backend/test.db`, `.qodo/`, `.pytest_cache/`, `.DS_Store`)
- [x] **Standardize environment templates**
  - Updated `backend/.env.example` and `frontend/.env.example` to include current variables (`GROQ_API_KEY`, `GOOGLE_CLIENT_ID`, `ALLOWED_ORIGINS`; `YOUTUBE_COOKIES_PATH` at the time, removed in Dec 2026) and remove dead Celery vars.
  - Added root `.env.example` for `docker-compose.prod.yml` (dev compose needs only `backend/.env`).
- [ ] **Prune stale git branches**
  - Merged into `main` (safe to delete): `backup`, `feature/course-sharing` (and `origin/backup`, `origin/feature/course-sharing`).
  - **Not yet merged into `main` (review before deleting)**: `chore/remove-click-effect`, `origin/feature/doco`, `origin/copilot/fix-backend-tests-job`.

---

## Phase 2: Documentation & Config Alignment

- [x] **Add governance & contribution files**
  - `CONTRIBUTING.md`, `SECURITY.md`, `.github/PULL_REQUEST_TEMPLATE.md`, `.github/ISSUE_TEMPLATE/`
- [x] **Update [`README.md`](../README.md), [`docs/Progress.md`](./Progress.md), [`docs/architecture/`](./architecture/), and [`docs/deployment/PRODUCTION_GUIDE.md`](./deployment/PRODUCTION_GUIDE.md)**
  - Align stack and architecture descriptions with the live setup: React 19 + Vite, FastAPI `BackgroundTasks` + cron recovery (replacing Celery), PostgreSQL 16, Redis 7, AWS EC2 (`ap-southeast-2`) + Vercel.
- [x] **Clean up [`docker-compose.yml`](../docker-compose.yml) (local dev)**
  - Removed obsolete `celery-worker` and `celery-beat` services and `CELERY_BROKER_URL` / `CELERY_RESULT_BACKEND` env vars.
- [x] **Clean up dead Celery references in `backend/app/tasks/`**
  - Refactored `backend/app/tasks/generate_summaries.py` to remove the broken `celery_app` import/decorator and match the plain-Python background task pattern. (The file was later deleted as dead code, Dec 2026.)
- [x] **Add `LICENSE`** at the repository root (all rights reserved, Dec 2026).

---

## Phase 3: Code Quality, Linting & Pre-Commit Gates

- [x] **Backend linting & formatting (`backend/pyproject.toml`)**
  - Added `backend/pyproject.toml` with Ruff (`E`, `F`, formatting), `pytest`, and `mypy` configuration.
  - Split `backend/requirements.txt` (runtime only) and `backend/requirements-dev.txt` (`pytest`, `pytest-cov`, `ruff`, `mypy`, `pip-audit`), and updated CI workflows to install `requirements-dev.txt`.
- [x] **Frontend formatting (`frontend/`)**
  - Kept `oxlint` (`npm run lint`) and `tsc -b` (`npm run build`), and added Prettier (`.prettierrc`, `.prettierignore`, `"format"` & `"format:check"` scripts in `frontend/package.json`).
- [x] **Pre-commit hooks (`.pre-commit-config.yaml`)**
  - Added `.pre-commit-config.yaml` with whitespace/YAML/JSON/large-file checks, `ruff` + `ruff-format`, `frontend-oxlint` + `frontend-prettier`, and `gitleaks` secret scanning.

---

## Phase 4: Testing & Coverage

- [x] **Expand Backend Tests (`backend/tests/`)**
  - Added shared `backend/tests/conftest.py` fixtures (order-independent `dependency_overrides` cleanup, real `User` DB rows for Postgres FKs, and `DATABASE_URL` env switching).
  - Replaced placeholder tests in `backend/tests/test_courses.py` and `backend/tests/test_progress.py` with CRUD, course sharing/joining, friend progress, completion broadcast, watch-time, and notes integration tests.
  - Added `backend/tests/test_playlists_and_cron.py` covering `/api/health`, `/api/playlists/extract`, `/api/cron/*`, and `generate_summary_task`.
  - Configured both CI workflows (`test.yml`, `build-and-deploy.yml`) to run `alembic heads` and `pytest --cov=app --cov-report=term-missing` against PostgreSQL.
- [ ] **Expand Coverage Threshold & WebSocket Tests (Optional Follow-up)**
  - Coverage floor done: CI enforces `--cov-fail-under=65`. Still open: WebSocket room connection tests and raising the floor.
- [x] **Add Frontend Unit/Component Tests (`frontend/`)**
  - Installed `vitest`, `@testing-library/react`, `@testing-library/jest-dom`, and `jsdom`, configured `frontend/vitest.config.ts`, and added `"test"` / `"test:watch"` scripts.
  - Added `frontend/src/__tests__/` specs for `validators`, `formatters`, `timestampParser`, and `useAuthStore`, and wired `npm test` into CI.
- [ ] **Add Playwright E2E Tests (Optional Follow-up)**
  - Add Playwright smoke/E2E tests for live browser journeys (login, import playlist, view lesson, generate summary).

---

## Phase 5: CI/CD Consolidation & GitHub Governance

- [x] **Deduplicate GitHub Actions workflows (`.github/workflows/`)**
  - Converted `.github/workflows/test.yml` into a reusable workflow (`workflow_call` + `pull_request`) so `build-and-deploy.yml` calls `uses: ./.github/workflows/test.yml` instead of duplicating test steps.
  - Added `ruff check app tests`, `ruff format --check app tests`, `npm run lint`, `npm run format:check`, `npm run build`, and advisory `pip-audit` / `npm audit` steps to CI.
  - Pinned `aquasecurity/trivy-action@v0.36.0` (replacing `@master`) in `.github/workflows/build-and-deploy.yml`.
- [x] **Add Dependabot (`.github/dependabot.yml`)**
  - Enabled weekly automated PRs for `pip` (`/backend`), `npm` (`/frontend`), `docker` (`/backend`, `/frontend`), and `github-actions` (`/`).
- [ ] **Configure GitHub Branch Protection on `main`** *(GitHub repo settings UI)*
  - Require pull requests before merging.
  - Require status checks (`backend-checks`, `frontend-checks`) to pass.
  - Block direct force pushes to `main`.
- [ ] **Environment & Release Strategy**
  - Use `feat/<name>`, `fix/<name>`, `chore/<name>`, `docs/<name>` branches + Conventional Commits.
  - Add semantic version git tags (`v1.0.0`, `v1.1.0`) and `CHANGELOG.md` for releases; optionally add a `staging` environment before production promotion.

---

## Phase 6: Developer Experience (DX)

- [x] **Add a root `Makefile`** with standard commands:
  - `make up` / `make down` / `make logs` — manage local Docker Compose stack
  - `make lint` / `make format` / `make format-check` — run backend (`ruff`) + frontend (`oxlint`, `prettier`, `tsc`)
  - `make test` / `make build` — run `pytest` + `vitest` and build production bundle
  - `make migrate` / `make hooks` — apply `alembic upgrade head` and install `pre-commit`
- [x] **Add structured JSON logging & PostgreSQL backup script**
  - Added optional `LOG_FORMAT=json` and `LOG_LEVEL` support in `backend/app/utils/logger.py`.
  - Added `scripts/backup_postgres.sh` for compressed, retention-pruned `pg_dump` backups on EC2.
- [ ] **Production Scheduling & Monitoring** *(Server / External Service Setup)*
  - Done (Dec 2026): `.github/workflows/scheduled-jobs.yml` runs `scripts/backup_postgres.sh` daily and calls `/api/cron/check-overdue` & `/api/cron/retry-extractions` (see [`docs/deployment/BACKUPS.md`](./deployment/BACKUPS.md)).
  - Still open: uptime alerting on `/api/health` / `/api/ready`.
