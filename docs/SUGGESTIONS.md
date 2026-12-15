# Engineering & SDLC Suggestions

This document captures prioritized improvements identified during the SDLC audit and setup of **Youto**. None of these block current functionality, and each can be picked up incrementally.

---

## High Priority — Production Reliability & Security

1. **Schedule a production caller for cron recovery endpoints**
   - `POST /api/cron/retry-extractions` and `POST /api/cron/check-overdue` (header `X-Cron-Secret: <CRON_SECRET>`) are implemented in [`backend/app/main.py`](../backend/app/main.py), but no active cron job or external scheduler is configured in the repository/deployment yet.
   - Until scheduled (via EC2 `crontab` or an external service like `cron-job.org`, see `devops.md`), failed/interrupted `BackgroundTasks` extractions are not retried automatically across container restarts.
   - Example caller: `curl -fsS -X POST -H "X-Cron-Secret: $CRON_SECRET" https://api.youto.app/api/cron/retry-extractions`.

2. **Enable GitHub Branch Protection on `main`**
   - In **GitHub → Settings → Branches**, add a branch protection rule for `main`:
     - Require a pull request before merging.
     - Require status checks to pass (`backend-checks`, `frontend-checks`).
     - Disallow direct force pushes.

3. **Schedule the PostgreSQL backup script on EC2**
   - [`scripts/backup_postgres.sh`](../scripts/backup_postgres.sh) is ready in the repo (compressed `pg_dump` with 7-day retention); schedule it in EC2 `crontab` (e.g., daily at `02:00 UTC`) and optionally sync backups off-host to S3.

4. **Remove temporary EC2 `./app` bind mount & verify GitHub AWS Secrets**
   - Ensure `AWS_HOST`, `AWS_USER`, and `AWS_SSH_KEY` are configured in **GitHub → Settings → Secrets → Actions** so the `deploy` job in [`.github/workflows/build-and-deploy.yml`](../.github/workflows/build-and-deploy.yml) executes instead of skipping.
   - Since Dec 2026 the deploy job copies `docker-compose.prod.yml` to `/home/ubuntu/youto/` on every deploy and runs only that file, so the server's old hand-edited `docker-compose.yml` (with the `./app:/app/app` bind mount) is no longer used. Once a deploy has gone green, delete the leftover `docker-compose.yml`, `app/`, `config.py` and `main.py` in `/home/ubuntu/youto/`.

6. **Optional: Enable YouTube cookie-based caption extraction**
   - AWS datacenter IPs are blocked from unauthenticated YouTube caption scraping; the app currently falls back to YouTube Data API v3 descriptions and lesson titles for AI summaries.
   - If full transcripts are desired, export a burner-account Netscape `cookies.txt`, mount it into `youto-backend`, and set `YOUTUBE_COOKIES_PATH`.

---

## Medium Priority — Code Quality, Tooling & Testing

5. **~~Replace `passlib` with `bcrypt` directly~~ (Completed)**
   - Migrated `hash_password` and `verify_password` in `backend/app/services/auth_service.py` to use `bcrypt` directly and removed unmaintained `passlib==1.7.4` from `backend/requirements.txt`.

6. **~~Enforce `ruff format --check` across all of `backend/app/`~~ (Completed Dec 2026)**
   - `app/` was formatted once; CI and `make format-check` now run `ruff format --check app tests`.

7. **Tighten CI security & coverage gates after triaging baselines**
   - **Trivy**: done for CRITICAL (Dec 2026): the backend image is scanned before push and fixable CRITICALs fail the build; all findings go to code scanning. Next: fix the fixable HIGHs (`python-multipart` 0.0.9→0.0.18, `protobuf`, `jaraco.context`, glibc/zstd base packages) and add HIGH to the gate.
   - **Dependency audits**: Remove `continue-on-error: true` on `pip-audit` and `npm audit` in [`.github/workflows/test.yml`](../.github/workflows/test.yml) after resolving existing advisories (`npm audit fix` in `frontend/`).
   - **Coverage gate**: done (Dec 2026). CI runs pytest with `--cov-fail-under=65` (baseline was 68%). Raise it as coverage grows.
   - **Dependabot PR triage**: Initial Dependabot PRs opened on `0193397` (including `passlib-1.9.6`, `jsdom-31.2.0`, `oxlint-1.97.0`, etc.) failed `backend-checks` because they branched before `test_youtube_service.py` was formatted (`83fd8e4`), before `passlib` was removed (`e9b2f94`), and before `build-and-deploy.yml` `secrets` guard was fixed (`e9b2f94`). Close `passlib` PRs and rebase/recreate remaining Dependabot PRs on `main` (`@dependabot rebase`).
   - **Alembic baseline migration**: done (Dec 2026). `0000_baseline` creates the original schema, so `alembic upgrade head` works on an empty DB; CI runs `alembic upgrade head` + `alembic check`.

8. **Expand test coverage (Backend WebSockets + Frontend E2E)**
   - Add WebSocket room tests (`backend/app/routes/ws.py`), unit tests for `llm_service.py`'s Gemini model fallback chain, and Playwright E2E smoke tests covering login, playlist import, and summary generation.

9. **~~Resolve existing frontend `oxlint` warnings~~ (Completed Dec 2026)**
   - The 12 warnings are fixed and `npm run lint` is now `oxlint --deny-warnings`, so CI and the pre-commit hook fail on any new warning.

11. **~~Modernize FastAPI & Pydantic v2 patterns~~ (Completed)**
    - Replaced deprecated `@app.on_event("startup")` in [`backend/app/main.py`](../backend/app/main.py) with an async `lifespan` context manager.
    - Replaced Pydantic v1 `class Config` in [`backend/app/config.py`](../backend/app/config.py) with `SettingsConfigDict` and `@field_validator`s.

---

## Low Priority — Governance, Release & DX

11. **~~Add a root `Makefile` (Phase 6)~~ (Completed)**
    - Added [`Makefile`](../Makefile) (`up`, `down`, `logs`, `lint`, `format`, `format-check`, `test`, `build`, `migrate`, `hooks`).

12. **Prune stale git branches**
    - Already merged into `main` (safe to delete): `backup`, `feature/course-sharing` (and their `origin/*` remotes).
    - Unmerged (review before deleting): `chore/remove-click-effect`, `origin/feature/doco`, `origin/copilot/fix-backend-tests-job`.

13. **Add `LICENSE`, `CHANGELOG.md`, and semantic version tags**
    - Add a root `LICENSE` file (e.g., MIT) if keeping the repository public, and tag releases (`v1.0.0`, `v1.1.0`) with a `CHANGELOG.md`.

14. **Clean up remaining legacy sections in [`PRODUCTION_GUIDE.md`](./deployment/PRODUCTION_GUIDE.md)**
    - Sections 4–14 still contain July 2026 Oracle Cloud VM and Celery examples below the updated overview; replace them with the current AWS EC2 + Nginx + Vercel instructions when revising the ops runbook.
