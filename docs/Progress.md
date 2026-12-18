# Project Progress & Changes

> A dated change log, oldest first. Early entries (1–5) describe the original Render/Celery setup and are kept as history. Production now runs on AWS EC2 + Nginx (backend) and Vercel (frontend). See [`deployment/PRODUCTION_GUIDE.md`](deployment/PRODUCTION_GUIDE.md).

## 1. YouTube Extraction Fix
- **Issue**: `yt-dlp` was failing to extract playlist metadata due to outdated parsing logic breaking against new YouTube layouts.
- **Fix**: Updated `yt-dlp` version to `2026.8.19` in `requirements.txt`.

## 2. Render Database Configuration Fixes
- **Issue**: `OperationalError` and connection drops when idle, plus connection limit errors from exceeding free-tier max connections (50).
- **Fix**: Updated `backend/app/services/database.py` to include `pool_recycle=280` (preventing Render's 5-minute idle timeout kill), and decreased `pool_size` and `max_overflow` to stay within Render's free tier connection limits.
- **Issue**: App failing to start due to `postgres://` protocol rejection by SQLAlchemy.
- **Fix**: Added dynamic replacement logic in `backend/app/config.py` to automatically convert Render's `postgres://` URLs to `postgresql://`.

## 3. Celery Removal & BackgroundTasks Migration
- **Issue**: Render charges for a dedicated Background Worker process required by Celery, which isn't free.
- **Fix**:
  - Completely removed the `celery` dependency from `requirements.txt`.
  - Stripped out Celery configurations from `config.py` and deleted `celery_config.py`.
  - Converted `@celery_app.task` decorators in `extract_video.py`, `send_notifications.py`, and `check_overdue.py` into native Python functions.
  - Migrated async task triggering in `playlists.py` to use FastAPI's built-in `BackgroundTasks` instead of Celery's `.delay()`.

## 4. Persistent Failure Handling & Scheduled Recovery
- **Issue**: FastAPI's `BackgroundTasks` are tied to the web process and are lost on restart, requiring a durable retry solution for failed/interrupted video extractions.
- **Fix**:
  - Added `extraction_status`, `extraction_attempts`, `extraction_error`, and `processing_started_at` columns to the `Lesson` model.
  - Generated an Alembic migration script (`d6bef82b2171`) to apply these schema changes.
  - Updated `extract_video.py` to set a processing timestamp lease when starting, track task attempts, log errors directly into the database, and mark extractions as `failed` after 3 attempts (or `pending_retry`).
  - Added a new scheduled recovery module `backend/app/tasks/retry_extractions.py` to find and re-queue incomplete extractions (including `processing` leases that have expired after 1 hour).
  - Created two new secure API endpoints in `main.py` (`/api/cron/check-overdue` and `/api/cron/retry-extractions`) meant to be pinged by an external free cron service (like UptimeRobot) to replace Celery Beat.


## 5. AWS EC2 Deployment, Resilient Summarization & Security Hardening
- **Production Hosting**: Migrated backend deployment to AWS EC2 (`ap-southeast-2`) behind Nginx + Certbot HTTPS (`api.youto.app`), with GitHub Actions building/pushing commit-SHA + `:latest` Docker images to GHCR, scanning via Trivy, and deploying via SSH + smoke test.
- **CORS & Frontend Bundling**: Added explicit `https://youto.app`, `https://www.youto.app`, and Vercel preview origin regex support in `backend/app/main.py`, plus `frontend/.env.production`.
- **Resilient Summarization**: Updated `backend/app/services/llm_service.py` with a Gemini model fallback chain (`gemini-3.5-flash-lite` → `gemini-3.8-flash` → `gemini-flash-latest` → `gemini-3.5-flash`), safety-block/empty-response guards, and metadata/title fallback summarization when AWS datacenter IPs are blocked from scraping YouTube transcripts (`YOUTUBE_COOKIES_PATH` support also added in `youtube_service.py`).
- **Secret Hygiene**: Removed hardcoded `:-postgres` fallback defaults from `docker-compose.prod.yml` and rotated production database credentials.

## 6. SDLC Repository Cleanup & Documentation Standardization
- Reorganized root markdown specifications into `docs/architecture/`, `docs/deployment/`, and `docs/Progress.md`.
- Removed stale local artifacts (`backend/celerybeat-schedule`, `backend/test.db`, `.qodo/`, cache directories).
- Added [`docs/SDLC_SETUP.md`](./SDLC_SETUP.md), [`CONTRIBUTING.md`](../CONTRIBUTING.md), [`SECURITY.md`](../SECURITY.md), and GitHub PR/Issue templates.


## 7. SDLC Standardization, CI/CD Repair & Runtime Modernization (Dec 2026)
- **Linting, Formatting & Pre-Commit Gates**:
  - Added [`backend/pyproject.toml`](../backend/pyproject.toml) (Ruff, pytest, coverage, mypy), split dev tools into [`backend/requirements-dev.txt`](../backend/requirements-dev.txt), and removed unused imports/extraneous f-strings across `backend/`.
  - Added Prettier (`.prettierrc`, `.prettierignore`, `format` / `format:check`) and [`.pre-commit-config.yaml`](../.pre-commit-config.yaml) (`pre-commit-hooks`, `gitleaks`, `ruff`, `ruff-format`, `oxlint`, `prettier`; `check-json` excludes `frontend/tsconfig*.json`).
- **Testing & PostgreSQL CI**:
  - Added shared [`backend/tests/conftest.py`](../backend/tests/conftest.py), expanded CRUD/sharing/progress/notes/playlist/cron/logger/config tests (`28` backend tests total), and added Vitest + React Testing Library (`frontend/vitest.config.ts`, `frontend/src/__tests__/`, `12` frontend tests).
  - Updated [`.github/workflows/test.yml`](../.github/workflows/test.yml) to run `alembic upgrade head` + `pytest --cov=app` against an ephemeral PostgreSQL 16 service using passwordless `POSTGRES_HOST_AUTH_METHOD: trust` (eliminating CI generic-password false positives in GitGuardian).
- **CI/CD Consolidation, Dependabot & Deploy Fix**:
  - Consolidated `Build & Deploy` to call `uses: ./.github/workflows/test.yml`, pinned `aquasecurity/trivy-action@v0.36.0`, and added [`.github/dependabot.yml`](../.github/dependabot.yml).
  - Fixed a silent workflow-parser failure present in [`.github/workflows/build-and-deploy.yml`](../.github/workflows/build-and-deploy.yml) since `a829207` (`secrets.AWS_HOST` in job-level `deploy.if` is invalid in GitHub Actions) by replacing it with a `check_secrets` step output guard.
- **Auth & Framework Modernization**:
  - Migrated password hashing in [`backend/app/services/auth_service.py`](../backend/app/services/auth_service.py) from unmaintained `passlib` to `bcrypt` directly (with explicit 72-byte UTF-8 slicing) and removed `passlib` from `backend/requirements.txt`.
  - Replaced deprecated `@app.on_event("startup")` in [`backend/app/main.py`](../backend/app/main.py) with an async `lifespan` context manager, and migrated [`backend/app/config.py`](../backend/app/config.py) to Pydantic v2 `SettingsConfigDict` + `@field_validator`s.
- **Developer Experience & Operations**:
  - Added root [`Makefile`](../Makefile), [`scripts/backup_postgres.sh`](../scripts/backup_postgres.sh), and optional `LOG_FORMAT=json` / `LOG_LEVEL` support in [`backend/app/utils/logger.py`](../backend/app/utils/logger.py).
  - Removed the temporary `./app:/app/app` bind mount from [`docker-compose.prod.yml`](../docker-compose.prod.yml).

## 8. Auth: Enforce Access-Token Type on Protected Routes (Dec 2026)
- **Issue**: `get_current_user` accepted any JWT signed with `SECRET_KEY`, so 30-day refresh tokens and WebSocket tickets worked as access tokens. A non-numeric `sub` raised a 500.
- **Fix**: `backend/app/middleware/auth_middleware.py` now requires `type == "access"` and a numeric `sub`, returning 401 otherwise. Regression tests added in `backend/tests/test_auth.py`.

## 9. Auth: Course and Lesson Access Control (Dec 2026)
- **Issue**: Course and lesson read routes (`/api/courses/{id}`, `/api/playlists/{id}`, `/api/lessons/...`, including `generate-summary`) only checked that the caller was logged in, so any user could read any course and spend LLM quota on it. `POST /api/courses/{id}/share` also let non-owners mint invite links.
- **Fix**: New `backend/app/services/course_access.py` allows the course creator or a friend who joined via a share link, and returns 404 otherwise. Only the creator can create share links (403 for joined friends). Regression tests in `backend/tests/test_course_access.py`.

## 10. Cron Endpoints: Dedicated Secret in a Header (Dec 2026)
- **Issue**: `/api/cron/*` authenticated with `?token=<SECRET_KEY>`, which put the JWT signing key into proxy/access logs and let anyone holding it forge tokens.
- **Fix**: New `CRON_SECRET` setting, sent as the `X-Cron-Secret` header and checked with `hmac.compare_digest` (`backend/app/middleware/cron_auth.py`). The `?token=` query and `SECRET_KEY` no longer work. When `CRON_SECRET` is unset the endpoints return 503. Tests in `backend/tests/test_playlists_and_cron.py`.
- **Ops**: Set `CRON_SECRET` in the root `.env` on the EC2 host (read by `docker-compose.prod.yml`) before scheduling a cron caller.

## 11. Google OAuth: Fail Closed on Token Verification (Dec 2026)
- **Issue**: If Google's `tokeninfo` endpoint returned a 5xx, `/api/auth/google-oauth` skipped the audience (`aud`) check and still logged the user in via `userinfo`, so an access token issued to another Google client could sign in.
- **Fix**: Verification moved to `backend/app/services/google_oauth_service.py`. Login now requires `tokeninfo` 200 with our `GOOGLE_CLIENT_ID` as `aud`, a verified email, and a `userinfo` email that matches. Google 4xx returns 401, and Google 5xx or network errors return 503. HTTP calls have a 10s timeout, and `print`/`traceback` were replaced with the app logger. A missing `GOOGLE_CLIENT_ID` now returns 503 without echoing config names. Tests in `backend/tests/test_google_oauth.py`.

## 12. Config: Refuse Insecure SECRET_KEY Outside Development (Dec 2026)
- **Issue**: `config.py` fell back to a well-known `SECRET_KEY`, so a deployment that forgot to set it would sign JWTs with a public key.
- **Fix**: New `APP_ENV` setting (default `production`). Outside `development`/`test`, startup now fails if `SECRET_KEY` is the old default or an `.env.example` placeholder, is shorter than 32 characters, or equals `CRON_SECRET`. Dev compose and `backend/.env.example` set `APP_ENV=development`, and CI/pytest set `APP_ENV=test`. Tests in `backend/tests/test_config.py`.
- **Ops**: Before deploying, confirm the EC2 root `.env` has a random `SECRET_KEY` of at least 32 characters, or the backend container will not start.

## 13. Auth: Logout Revokes the Refresh Token (Dec 2026)
- **Issue**: `POST /api/auth/logout` did nothing server-side, so a stolen 30-day refresh token kept working after the user logged out. `revoke_refresh_token` also failed silently when Redis was down.
- **Fix**: `/api/auth/logout` now takes an optional `{"refresh_token": ...}` body and revokes its `jti` in Redis. It is authorized by the refresh token itself, so it works after the access token has expired, and an empty body is still accepted for older clients. If Redis is down it returns 503 instead of pretending, and `/refresh` returns 503 in the same case. The frontend (`authService.logout`, `authStore.logout`) sends the stored refresh token before clearing local storage. Access tokens remain valid until they expire (`ACCESS_TOKEN_EXPIRE_MINUTES`). Tests in `backend/tests/test_auth.py` and `frontend/src/__tests__/authStore.test.ts`.

## 14. Security: Rate Limits on Login and Costly Endpoints (Dec 2026)
- **Issue**: `/api/auth/login` allowed unlimited password guesses, and any user could call the LLM/yt-dlp routes (`generate-summary`, `recommendations`, `playlists/extract`) without limit.
- **Fix**: New `backend/app/services/rate_limit.py` adds fixed-window counters on the existing Redis client, with no new dependency. Limits: login 10 per 15 min per email (client IPs aren't reliable behind the Nginx/Docker proxy); generate-summary 20/h per user; recommendations 10/h and playlist extract 10/h per user, counting only cache misses. Over the limit returns 429 with `Retry-After`. If Redis is down the limiter fails open and logs a warning. Tests in `backend/tests/test_rate_limit.py`.

## 15. P1 Correctness Sweep (Dec 2026)
- **WebSocket**: `/api/ws/courses/{id}/ws` no longer holds a request-scoped DB session for the life of the socket. That session pinned one of only 8 pooled connections per open course page. It now checks the user and course access with a short-lived session, and rejects users who can't read the course.
- **Event loop**: `POST /api/progress/lesson/{id}/complete` is now a sync route, so its DB work runs in a worker thread. The WebSocket broadcast is handed back to the loop with `anyio.from_thread`.
- **404s instead of 500s**: notes (GET/PUT), watch-time and complete now return 404 for unknown lessons or lessons the user can't access. `time_spent` must be ≥ 0 and `watched_percentage` must be 0–100.
- **Refresh tokens**: `/api/auth/refresh` consumes the `jti` with one atomic Redis `SET NX`, so concurrent refreshes with the same token can't both succeed. A non-numeric `sub` now returns 401.
- **Progress**: `/api/progress/user/{user_id}/course/{course_id}` returns 404 unless `user_id` is the caller's own id and the course is accessible.
- **Playlist import**: `POST /api/playlists/extract` returns **202** at once with a placeholder course (`import_status: "processing"`). yt-dlp, Groq phase grouping and transcript extraction run as a background task (`tasks/import_playlist.py` → `services/playlist_import_service.py`). On failure the placeholder is deleted and the error is only logged. The frontend `uploadService.extractPlaylist` polls `GET /api/courses/{id}` until the course is ready. New column `courses.import_status` (migration `b7e2c4a91f30`).
- **Email**: welcome emails on signup and Google sign-up are sent via `BackgroundTasks`.
- **Models**: Gemini model list (`GEMINI_MODELS`) and Groq model (`GROQ_MODEL`) live in `config.py`. Recommendations use the same fallback list as summaries.
- **Schema**: new root migration `0000_baseline` creates the original schema, so `alembic upgrade head` works on an empty DB. The app no longer runs `create_all` at startup, and dev compose runs `alembic upgrade head` before uvicorn. CI now runs `alembic upgrade head` and `alembic check`, and fails on multiple heads. Existing databases at `d6bef82b2171` only get the new `import_status` column.

## 16. Ops: Deploy Ships the Compose File (Dec 2026)
- **Issue**: The deploy job ran `docker compose` against a hand-edited `docker-compose.yml` on EC2 that nothing kept in sync with the repo. It drifted twice: a stale `./app:/app/app` bind mount ran old code (backend crash loop on `passlib`), and the backend's `8000:8000` port stopped being published, so Nginx got 502s.
- **Fix**: `build-and-deploy.yml` now copies the repo's `docker-compose.prod.yml` to `/home/ubuntu/youto/` on every deploy, validates it with `docker compose config` before replacing the old copy, and runs every command with `-f docker-compose.prod.yml`. After migrations it waits up to 60s for `http://localhost:8000/api/health` on the host (a shell loop, since `curl --retry` does not retry the empty reply docker-proxy gives while uvicorn starts) and prints `ps` and backend logs if it never answers.
- **Ops**: For manual commands on the server, use `docker compose -f docker-compose.prod.yml …`. The old `docker-compose.yml`, `app/`, `config.py` and `main.py` in `/home/ubuntu/youto/` can be deleted after the first green deploy.

## 17. CI: Stricter, Cheaper Test Workflow (Dec 2026)
- **Formatting**: `backend/app/` was formatted with Ruff once (no logic changes); CI and `make format-check` now check `app tests`, not just `tests`.
- **Triggers**: `test.yml` runs on `pull_request` and via `workflow_call` from `build-and-deploy.yml`; the extra `push` trigger is gone, so a PR no longer runs every check twice. A `concurrency` group cancels superseded PR runs but never a run that gates a deploy.
- **Redis**: the backend CI job now runs a `redis:7-alpine` service, matching the `REDIS_URL` it already set.
- **Gates**: pytest fails under 65% coverage (baseline 68%). The 12 frontend `oxlint` warnings are fixed and `npm run lint` is `oxlint --deny-warnings`. The hook fixes add missing Zustand action dependencies to `useEffect` (actions are stable, so no extra fetches).

## 18. Ops: Safer Build & Deploy (Dec 2026)
- **Scan before push**: the backend image is built locally, scanned by Trivy, and pushed only if it has no fixable CRITICAL CVEs. Full results (all severities) upload to GitHub code scanning. `python-jose` is bumped 3.3.0 → 3.4.0 to clear CVE-2024-33663 (CRITICAL), the only CRITICAL found.
- **No frontend image**: the frontend ships via Vercel, so CI no longer builds, scans or pushes `frontend:*`. `frontend/Dockerfile` stays for dev compose.
- **Pinned images**: `docker-compose.prod.yml` uses `backend:${BACKEND_TAG:-latest}`. The deploy writes `BACKEND_TAG=<commit sha>` into the server's `.env`, so manual compose commands use the deployed image.
- **Order and safety**: deploys run one at a time (`deploy-production` concurrency, `production` environment). Migrations run with the new image before containers are swapped. If `localhost:8000/api/health` doesn't answer within 60s, the backend rolls back to the previously running image and the job fails.
- **Rollback**: run Build & Deploy manually with `image_tag` set to an earlier commit SHA. It skips tests, build and migrations and deploys that image.

## 19. Ops: CodeQL and Scheduled Jobs (Dec 2026)
- **CodeQL**: `.github/workflows/codeql.yml` scans Python and JavaScript/TypeScript (`security-extended` queries) on PRs, on pushes to `main`, and weekly. Results appear under Security → Code scanning.
- **Scheduled jobs**: `.github/workflows/scheduled-jobs.yml` calls `POST /api/cron/retry-extractions` every 6 hours and `POST /api/cron/check-overdue` daily at 01:00 UTC, with the `X-Cron-Secret` header. At 02:30 UTC it copies `scripts/backup_postgres.sh` to the server over SSH and runs it (7-day retention in `/home/ubuntu/youto/backups`). Each job can also be run by hand from the Actions tab.
- **Ops**: add a `CRON_SECRET` repository secret with the same value as `CRON_SECRET` in the server's `.env`. The cron job fails with a clear error until it exists. Backups are still on the same host; copying them off-host (S3) is a follow-up.

## 20. Docs & Hygiene Sweep (Dec 2026)
- **README**: clone into `Youto`; dev compose needs only `backend/.env`; full env table (local vs compose `DATABASE_URL` ports, `POSTGRES_*`, `GROQ_API_KEY`, `YOUTUBE_COOKIES_PATH`, `SMTP_*`, `LOG_FORMAT`, `LOG_LEVEL`, `CORS_ORIGIN_REGEX`); `ALLOWED_ORIGINS` accepts JSON or comma-separated.
- **Compose**: dev compose no longer copies `YOUTUBE_API_KEY`/`GEMINI_API_KEY`/`GROQ_API_KEY` from a root `.env`. Without one, those `${…}` values were blank and overrode `backend/.env`. Its hardcoded `postgres`/`postgres` is documented as local-only, and CONTRIBUTING says so.
- **Production guide**: §3–14 rewritten for AWS EC2 + Nginx + Vercel (Oracle Cloud, Netlify and Celery content removed).
- **CORS**: `allow_origin_regex` now comes from `CORS_ORIGIN_REGEX`, defaulting to this project's Vercel previews (`youto-…-cozyneurons-projects.vercel.app`) instead of any `*.vercel.app`. Tests in `backend/tests/test_cors.py`.
- **Dead code removed**: `middleware/cors_middleware.py` (empty), `tasks/generate_summaries.py` and `tasks/send_notifications.py` (never called; summaries run in the route and `extract_video`, and emails go through `BackgroundTasks`).
- **License**: `LICENSE` is "all rights reserved". The repository is public to read but grants no license.

## 21. Hardening Sweep (2026-12-15)
- **Production bug, "A database error occurred" on playlist import**: `backend/.dockerignore` excluded `alembic/versions/`, so images had no migrations and every deploy's `alembic upgrade head` was a silent no-op. Production was never stamped and never got `courses.import_status` (PR 31). The ignore line is gone, a CI job checks that the image's migrations match the repo, and `0000_baseline` refuses to run on an unstamped database with tables. One-time server fix: PRODUCTION_GUIDE §9.1.
- **Backend**: playlist import accepts only YouTube URLs, rebuilt canonically before yt-dlp, capped at 500 videos; pooled DB connections are released before slow yt-dlp/Gemini/Groq calls; imports stuck in `processing` for 30+ min are deleted by `retry-extractions`; deleting a course with notifications no longer 500s; overdue reminders are sent once per deadline and skip completed courses; SMTP has a 10 s timeout; recommendation `level` is an enum and upstream errors are neither cached nor shown; course progress returns `completed_lesson_ids`; Redis has 2 s timeouts and reconnects after starting down; new `GET /api/ready`; signup passwords 8–128 chars; constant-time login.
- **Dependencies**: fastapi 0.133.1 / starlette 1.3.1, python-multipart 0.0.31, python-jose replaced by PyJWT 2.15.1 (existing tokens stay valid), google-generativeai 0.8.6, requests 2.33.0. A missing bearer header now returns 401 instead of 403. Frontend: `npm audit` clean, TipTap 3.35.2.
- **Frontend**: tokens saved after email signup; refresh only logs out when the refresh token is really rejected, one shared refresh for concurrent 401s; completed lessons load from the server; no stale course under a new URL; import progress shown and polling stops on unmount; notes never autosave before loading and failed saves are visible; 422 errors render as text; Vercel security headers.
- **Ops**: image runs as uid 10001 with a healthcheck and no compiler; deploy pulls only the backend, migrates before recording the new tag, checks `/api/ready` (falls back to `/api/health` for older images), runs one at a time and only from `main`; least-privilege workflow tokens, SHA-pinned actions, optional SSH host-key check (`AWS_HOST_FINGERPRINT` secret); container log rotation; backups are verified custom-format dumps with an optional encrypted off-site copy to a free S3-compatible tier ([BACKUPS.md](deployment/BACKUPS.md)); Dependabot config.

## 22. Email/Password Auth with Verification + Guest Demo (2026-12-16)
- **Email verification**: `POST /api/auth/signup` now answers 202 with no tokens and emails a verification link (`${FRONTEND_URL}/verify-email?token=…`). The answer is the same for new, unverified and already registered emails. Password login answers 403 `{"code": "email_not_verified"}` until `POST /api/auth/verify-email` succeeds, which also logs the user in. New `resend-verification` and `forgot-password` (always 202, 3/hour per email) and `reset-password` (logs in, marks the email verified). Link tokens have their own `type` (`email_verify` 24 h, `password_reset` 30 min) and are bound to the password hash, so reset links are single-use. Existing users are backfilled as verified (migration `c3f8a2d5e914`).
- **Pre-account takeover closed**: Google sign-in into an existing unverified account verifies it and replaces its password with a random one, so a password set by whoever pre-registered the email stops working.
- **Guest demo**: `POST /api/auth/guest` creates a guest account (global `GUEST_DAILY_CAP` per UTC day, counted in Redis; fails closed with 503 without Redis). Guests get all features, but only one playlist import (capped at `GUEST_MAX_PLAYLIST_VIDEOS` videos), one AI summary and one uncached recommendation; then 403 `{"code": "guest_limit", "feature": …}`. Failed work refunds the quota. `UserResponse` has `is_guest`. Guests and all their data are deleted after `GUEST_TTL_HOURS` by `/api/cron/retry-extractions` (response field `removed_guests`).
- **Emails**: branded verification, password reset and "you already have an account" emails. With `APP_ENV` `development` or `test` the links are also logged at INFO, so they can be tested without SMTP (never in production).
- **Frontend**: login and signup pages show "Continue with Google", an "or" divider and an email + password form, plus a "Try the demo" card; new `/verify-email`, `/forgot-password` and `/reset-password` pages. "Try the demo" also sits in the home hero. Guests see a banner with their free allowance on every page, and a `guest_limit` error opens a sign-up prompt (react-aria modal). Leaving the demo signs the guest out on arrival at /signup or /login. Space Grotesk and DM Mono (already named in `variables.css`) now load on every page, not only the home page. A 401 on a request sent without a token no longer redirects a signed-out visitor to /login.
- **Ops**: set `FRONTEND_URL=https://youto.app` in the server's `.env` (otherwise email links point at `http://localhost:5173`), and make sure SMTP is configured, or new password users can't verify. `GUEST_*` defaults are fine.

## 23. Transcripts That Work in Production, With Timestamps (2026-12-16)
- **Production bug**: only 3 of 386 lessons had a transcript. YouTube answers the server's requests with "Sign in to confirm you're not a bot", and the extraction task still marked those lessons `completed`, hiding the failure.
- **Cookies**: an optional Netscape `cookies.txt` from a throwaway YouTube account gets past the bot check. Production mounts `~/youto/secrets` read-only at `/run/youto-secrets` and sets `YOUTUBE_COOKIES_PATH` in `docker-compose.prod.yml`; the deploy job creates the directory. yt-dlp gets a private, writable copy (it rewrites rotated cookies), and one lock serialises cookie use. `YOUTUBE_COOKIES_PATH` is now read only through `settings`, with no guessed fallback paths. Setup: PRODUCTION_GUIDE §15.
- **Timestamps**: new `transcript_segments` table (lesson, position, `start_ms`, `duration_ms`, text) and `lessons.transcript_language` / `transcript_is_generated` (migration `e4a7c1b9d2f6`). `lessons.transcript` still holds the joined text for summaries. This is the groundwork for features that cite the moment in a video.
- **Fetching**: `youtube_service.get_transcript` tries yt-dlp with cookies first when they are set up (youtube-transcript-api has cookie support switched off), then the other library. The yt-dlp caption file is downloaded through yt-dlp itself, so it carries the cookies. English written by a person is preferred, then YouTube's automatic English, then the video's own language.
- **Honest status**: `completed` only when a transcript was saved; `no_transcript` when the video has no captions or is unavailable (not retried); blocked or broken attempts go to `pending_retry`, then `failed` after 3. `extraction_error` starts with the reason (`blocked:`, `no_captions:`, …). The retry cron now parses video IDs from playlist URLs correctly.
- **Backfill**: `python -m app.tasks.backfill_transcripts --limit N --delay 20` refetches lessons without segments one at a time and stops after 3 blocked videos in a row.
- **Dependencies**: youtube-transcript-api 0.6.2 → 1.2.6 (new API; adds `defusedxml`), yt-dlp 2026.8.19 → 2026.12.12.
- **Expiry alert**: `/api/cron/retry-extractions` returns `transcripts` (`blocked_24h`, `completed_24h`, `cookies_need_replacing`). The scheduled job fails when `cookies_need_replacing` is true (3+ blocked in 24 h and more blocked than completed), so GitHub emails the owner to renew the cookies.
- **Signed-out answers aren't final** (2026-12-16): signed out, YouTube may answer through a client that offers no captions, so yt-dlp's "no captions" only counts when it sees a signed-in session (`LOGIN_INFO` + `SAPISID` cookies). With a cookies file that isn't signed in, the attempt counts as `blocked` (retried, and it feeds the expiry alert) and a warning says to export the cookies again; without cookies it is a retryable error.

## 24. AI Quizzes per Video (2026-12-17)
- **Feature**: every lesson page has a Quiz card. "Generate quiz" sends the lesson's transcript (first 60,000 characters) and title to Gemini, which answers in JSON mode against a fixed schema: 10 questions, 4 options each, the 0-based `answer_index` and a one-line explanation. The backend validates the answer (exactly 10 questions, 4 distinct non-blank options, index in range) and retries once if it's malformed. The UI shows one question at a time, marks the pick right (green) or wrong (pink) with the explanation, and ends with a score, "Try again" and "New quiz".
- **API**: `GET /api/lessons/{id}/quiz` returns `{quiz | null, has_transcript}`; `POST /api/lessons/{id}/quiz` with optional `{"regenerate": true}` returns the saved quiz or generates one. Both check course access like the other lesson routes.
- **Cost control**: the quiz is saved on the lesson (`lessons.quiz` JSON + `quiz_generated_at`, migration `f2b9d4e6a813`), so Gemini runs once per lesson and reopening it is free. Generating or regenerating is limited to 10 per user per hour (`rate_limit.GENERATE_QUIZ`, 429 + `Retry-After`). `call_gemini` already moves to the next model on errors; when every model answers 429 it now raises `GeminiQuotaError`, which the quiz route turns into a 503 "busy, try again in a minute" with `Retry-After: 60`.
- **No transcript**: the button is hidden and the card says a transcript is needed (POST returns 400 without calling Gemini).
- **Guests**: one generated quiz each (`users.guest_quizzes_used`, same migration), refunded if generation fails; opening an already saved quiz doesn't count.
- **Ops**: none. The deploy's migration step adds the columns; it uses the existing `GEMINI_API_KEY`.

## 25. Transcripts from Free APIs, Fetched on Demand; Cookies Removed (2026-12-17)
- **Issue**: the YouTube cookies from a throwaway account kept dying (the second set lasted under a day), and every import then had all its videos blocked. Imports also fetched every transcript back to back, a burst from one IP and account.
- **Transcripts**: new `services/transcript_providers.py` fetches from **SerpApi** (`engine=youtube_video_transcript`; free 250 a month, 50 an hour) and falls back to **Supadata** (`mode=native`; free 100 a month). Both return timestamps, saved as `transcript_segments` as before. SerpApi asks for English, then the best other listed track (a second call). A definite "no captions" from either stops at once and is remembered on the lesson (`no_transcript` with an `SerpApi:`/`Supadata:` error), so it never spends quota again; older `no_transcript` marks from the direct-from-YouTube era are retried. 429s are reported as `quota`.
- **On demand**: `transcript_service.ensure_transcript` fetches a transcript only when a quiz or summary needs one, releasing the DB connection during the call. The quiz card offers "Generate quiz" whenever a transcript exists or can still be fetched; when quotas are used up it says so (503, `Retry-After: 3600`), and summaries fall back to the description. Imports and the retry cron now only fetch metadata (description), one video every `VIDEO_METADATA_DELAY_SECONDS` (default 2), as one paced background run.
- **Backfill**: `python -m app.tasks.backfill_transcripts --limit 20` (default delay 75 s, under SerpApi's hourly cap) stops when the quota runs out.
- **Removed**: the cookies file support (`youtube_cookies.py`, `YOUTUBE_COOKIES_PATH`, the `secrets` mount and deploy step, the cookie-expiry alert in `scheduled-jobs.yml`, `docs/deployment/YOUTUBE_COOKIES.md`), the direct yt-dlp / youtube-transcript-api caption fetchers, and the `youtube-transcript-api` dependency.
- **Ops**: add `SERPAPI_API_KEY` and `SUPADATA_API_KEY` to the server `.env` (PRODUCTION_GUIDE §15). Optional cleanup afterwards: `rm -rf ~/youto/secrets`.

## 26. Quiz and Summaries Always in English (2026-12-17)
- The quiz prompt used to ask Gemini to write in the transcript's language, and the summary prompts didn't say. Both now tell Gemini to write in English, translating ideas from non-English videos. Quizzes and summaries saved before this keep their language; "New quiz" rewrites a quiz.

## 27. First-Visit Guided Tour, Guest Rules in Step, AI Agent Plan (2026-12-17)
- **Guided tour**: a 7-step walkthrough of the home page starts on a visitor's first visit. The page dims and blurs except one element, which gets a dotted outline and a pointer; a card shows "Step N/7" with Skip, Back and Next. It's remembered per browser in `localStorage` (`youto_tour_v1_done`) and replayed from the new **Tour** button in the navbar. Works on mobile (card pinned to the bottom), in both Doomscroll looks, with the keyboard and with reduced motion. No new dependency. Details: `docs/product/GUIDED_TOUR.md`.
- **Guest rules**: the guest banner now lists all four allowances (it left out the AI quiz) plus the 15-video import cap, English output and 24-hour deletion; the home hero line names the quiz too. Fixed: a guest who used their quiz got the generic "You've reached the demo limit" modal instead of "That was your free AI quiz", because the UI store didn't know the `quiz` feature. No backend change. Details: `docs/product/GUEST_DEMO.md`.
- **Docs**: `docs/product/AI_AGENT.md` plans the single AI agent icon (not built) and five free AI features: Ask this video, study coach, auto learning path, flashcards from mistakes, weekly digest.
- **Ops**: none.

## 28. Tour Offered Once to Newcomers; Doomscroll Toggle Removed (2026-12-17)
- **Tour offer**: the tour no longer starts by itself. A first-time visitor who isn't signed in gets one popup, "Want a quick tour of Youto?" (Show me around / Not now). It's remembered in `localStorage` as soon as it shows, so a refresh doesn't ask again, and signed-in members and demo guests are never asked. The navbar Tour button still replays it.
- **Doomscroll mode removed**: the home page's ON/OFF toggle and its alternate copy are gone; the page keeps its default look ("Down the Rabbit Hole"). The tour drops that step and is now 6 steps.

## 29. The AI Mascot (2026-12-17)
- **What**: Youto's AI now has a face: a small red robot (Youto red `#d75d35`, a cream face screen, a play-button antenna), drawn as inline SVG. It rests bottom right on every page except the sign-in and account-email pages, its eyes follow the cursor and it blinks. It can be dragged anywhere (or moved with the arrow keys) and remembers the spot in `localStorage` (`youto_agent_spot_v1`).
- **AI features**: Generate AI Summary, Generate quiz / New quiz and Discover's Find Best Course now send the mascot to that button. It thinks while the AI works, with a short line in a speech bubble, then cheers or looks sorry and flies back. Clicking it opens a bubble with the page's AI actions (on a lesson: summarise, quiz).
- **Tour**: the mascot replaces the yellow pointer. It waves beside the first-visit offer, flies to each step, and cheers after Finish.
- **Fix on the way**: pressing Generate twice quickly (or Generate plus the mascot) could start two AI requests; a synchronous guard now allows one.
- **Code and docs**: `components/agent/`, `store/agentStore.ts` (`withAgent()` for new AI features), `docs/product/AI_MASCOT.md`. No new dependency, no backend change.
- **Ops**: none.

## 30. AI Mascot Restyled as a Sphere (2026-12-17)
- The mascot is now a simple glossy sphere in the site's purple (`#b99cff`, picked from five palette colours) with two white pill-shaped eyes (in the style of the Grok bot logo, as asked), instead of the robot with a face screen and antenna. The eyes roam the whole sphere to follow the cursor. Moods stay: a wiggle to say hello, looking around while the AI works, `^ ^` when done, slanted eyes and a sweat drop on failure. Behaviour, placement and code paths are unchanged. Details: `docs/product/AI_MASCOT.md`.
- **Ops**: none.

## 31. Code Graph with Graphify (2026-12-17)
- **What**: `graphify-out/graph.json` (~2 MB) and `GRAPH_REPORT.md` map the codebase as a knowledge graph (2,120 nodes, 4,999 edges, 131 subsystems), built with Graphify 0.9.130 in code-only mode: local tree-sitter parsing, no LLM, no API key, free. Agents query it (`graphify explain/path/query/callers`) instead of reading many files.
- **How to rebuild and use**: `docs/architecture/GRAPHIFY.md`; agent rules in `CLAUDE.md`. Pre-commit's large-file and whitespace hooks skip `graphify-out/`; `graph.html` and caches are gitignored.
- **Spotted on the way**: an import cycle between `services/transcript_providers.py` and `services/youtube_service.py`.
- **Ops**: none. No app code changed.

## 32. Public Code Map (2026-12-17)
- The interactive code graph is now served by the frontend at `https://youto.app/code-graph.html` (file `frontend/public/code-graph.html`, ~2 MB, not part of the app bundle) and linked from the README, so anyone viewing the repo can open it in one click. Graph data refreshed from the latest `main`. Rebuild steps: `docs/architecture/GRAPHIFY.md`.
- **Ops**: none.

## 33. Security Hardening: Sessions, One-Time Links, Input Bounds (2026-12-18)
- **Password reset ends old sessions**: refresh tokens now carry `pwh` (a fingerprint of the password hash, as reset links already do). `/api/auth/refresh` rejects a token whose `pwh` no longer matches, so a stolen refresh token stops working once the owner resets the password. Tokens issued before this change have no `pwh`: they rotate into bound tokens as usual, but a password reset also writes a Redis marker `pw_reset:{user_id}` (30-day TTL) and `/refresh` rejects unbound tokens for that user while it exists. If Redis is down, the reset returns 503 instead of half-working. Access tokens aren't checked, so they stay valid for up to 1 hour after a reset. The legacy branch can go after 2027-01-20, when every pre-binding token has expired.
- **Email verification links are single use**: `/api/auth/verify-email` used to be idempotent, so a leaked or forwarded link logged its holder in for 24 hours. A link for an already verified account now returns 400 `{code: "already_verified"}`; the verify page shows an "Already verified" card with a Log in button.
- **Input bounds**: `PUT /api/users/profile` accepts only `http(s)` `avatar_url` values up to 2048 characters (it is rendered as an `<img src>` for course friends). `POST /api/progress/watch-time` caps `time_spent` at the 32-bit column maximum (was a 500 on Postgres); the unused `ProgressUpdate` schema gets the same bounds.
- **Tests**: `backend/tests/test_security_regressions.py`, plus the verify page case in `frontend/src/__tests__/authPages.test.tsx`.
- **Ops**: none. Users keep their sessions. Guest demo accounts (no usable password) are unaffected.

## 35. Cleanup: Dead Code and Unused Dependencies (2026-12-18)
- **Backend**: removed the unused `s3_service.py` stub, `utils/helpers.py` (duplicated `youtube_service.extract_video_id_from_url`; its tests now cover the live function), unused Redis progress-cache helpers, `send_course_completed`, `get_thumbnail`, two unused validators and unused constants.
- **Frontend**: removed the unused `useAuth`, `useLessons` and `useMediaQuery` hooks, the `store/index.ts` barrel, `types/api.ts`, unused constants and helpers, and the unused `gsap`, `@gsap/react` and `@types/dompurify` dependencies.
- **Ops**: none. No behaviour change.

## 34. Docs Refresh Against the Current Code (2026-12-18)
- **Architecture docs**: `Yt-Cr-Frontend.md` file tree, component hierarchy, UI notes and Zustand stores now match `frontend/src` (agent mascot, guided tour, quiz panel, TipTap editor, Discover/Join/auth pages, `quizService`, `notificationStore`, `agentStore`). `Yt-Cr-Backend.md` lists every current route (share/join/friends, quiz, summary generation, notifications, recommendations, WebSocket ticket, `/api/ready`), service, task and model column, describes the background playlist import (202 + polling, transcripts on demand from SerpApi then Supadata), and real Redis use and logout (refresh-token `jti` revocation). `Yt-Cr-System.md` has the current repo tree, the real deploy pipeline (Trivy before push, migrate before swap, `/api/ready` check with auto-rollback, manual `image_tag` rollback) and scheduled cron callers. `Yt-Cr-v2.md` is marked as the historical plan, with its deploy claims corrected.
- **README**: Vercel only (Netlify dropped), Gemini also writes quizzes and recommendations, the diagram shows on-demand transcripts instead of task-fetched captions, all Makefile targets, links to BACKUPS.md and PLAN.md.
- **Production guide**: services table lists SerpApi, Supadata and SMTP; Groq is phase grouping (not a Gemini fallback); the env example includes transcript and SMTP keys; `/api/ready` in the quick reference.
- **CLAUDE.md / CONTRIBUTING.md**: cron comes from `scheduled-jobs.yml`; BackgroundTasks do playlist import, metadata and emails (not transcripts); `ruff format --check` added to the local checks.
- **SUGGESTIONS / SDLC_SETUP**: the cookies suggestion is marked replaced; LICENSE, scheduling and coverage items brought up to date; Netlify and the old `test.yml` triggers removed; a broken table row in `GRAPHIFY.md` fixed.
- **Ops**: none. Docs only.

## 36. Per-Feature AI Models and the Retired Groq Model (2026-12-18)
- **Bug**: the Groq model for phase grouping, `llama-3.1-8b-instant`, was shut down for free accounts on 2026-08-16. Every playlist import since then quietly fell back to equal-sized "Phase 1/2/3" chunks.
- **Change**: each AI feature now has its own model chain (`AI_SUMMARY_MODELS`, `AI_QUIZ_MODELS`, `AI_RECOMMENDATION_MODELS`, `AI_PHASES_MODELS`), tried in order through `llm_service.call_llm(task, prompt)`. Entries can be Gemini or Groq models, so a rate-limited Groq model falls back to Gemini and the other way round. Phase grouping now starts on Groq `openai/gpt-oss-20b`, recommendations on Groq `openai/gpt-oss-120b`, summaries and quizzes stay on Gemini Flash-Lite with Gemini 4 Hydrogen as the last resort. Free limits and the reasoning are in [`architecture/AI_MODELS.md`](architecture/AI_MODELS.md).
- **Removed**: `GROQ_MODEL` (ignored if still set). `GEMINI_MODELS` stays as the Gemini-only list for code that doesn't name a feature; `gemini-flash-latest` and `gemini-3.5-flash` left its default.
- **Ops**: no new keys. Uses the existing `GEMINI_API_KEY` and `GROQ_API_KEY`. If `~/youto/.env` sets `GROQ_MODEL` or `GEMINI_MODELS`, it can be deleted.

## 37. AI Tutor: "Ask About This Video" (2026-12-18)
- **What**: on a lesson page, the mascot's bubble now offers **Ask about this video**. It opens a chat panel beside the video. Learners ask a doubt, attach the moment the video is at ("Ask about 4:32") or type a time, and Gemini answers from the transcript plus its own knowledge. Cited times are buttons that play the video from there (on phones the panel minimises so the video shows). Videos without captions are answered from the title and description, marked as such. Full write-up: [`product/AI_TUTOR.md`](product/AI_TUTOR.md).
- **Prompt size**: transcripts up to ~40,000 characters go in whole; longer ones send the passages around the moment, those sharing the question's rarest words, and the opening. No embeddings, no extra API.
- **Data**: new table `tutor_messages` (chat per user and lesson, deleted with either) and column `users.guest_questions_used`; migration `a7d3c9e1f5b2`. Guest cleanup deletes guests' chats and chats on guests' lessons.
- **API**: `GET/POST/DELETE /api/lessons/{id}/tutor`. 30 questions per user per hour; guests get 3.
- **Models**: new chain `AI_TUTOR_MODELS` (task `tutor` in `llm_service.call_llm`), default Gemma 4 31B, then Gemini 3.5 Flash-Lite, then Gemini 4 Hydrogen. Gemma first because it has the biggest free daily pool, so busy tutor use doesn't eat the quota summaries and quizzes run on; Groq is left out because a tutor prompt (up to ~10k tokens) is over its free 8K tokens a minute.
- **Tests**: `backend/tests/test_tutor.py` (37), `frontend/src/__tests__/TutorPanel.test.tsx`, `tutorText.test.ts`, `videoControl.test.ts`.
- **Ops**: the deploy's migrate step creates the table; nothing to set by hand. Uses the existing `GEMINI_API_KEY` and transcript keys.

## 38. AI Tutor: Hide the Model's Thinking (2026-12-18)
- **Bug**: the first live tutor answer showed Gemma 4's private thinking above the reply, a bullet list such as "User Role: Youto's AI tutor. Base on video? Yes. Language: English." The pinned `google-generativeai` SDK doesn't know the API's `thought` flag, so `response.text` joined the thinking onto the answer.
- **Fix**: `llm_service` now drops response parts the API flags as thinking, for every AI feature (recommendations also fall back to Gemma 4). The tutor prompt also asks for the reply between `<answer>` and `</answer>`, and `tutor_service.extract_answer` keeps only that, so thinking written as plain text is dropped too.
- **Tests**: regression tests with the exact reply seen in production (`test_tutor.py`) and with Gemini responses built from wire bytes, thinking parts included (`test_llm_models.py`).
- **Ops**: nothing to set. Answers already saved with the thinking stay until the learner clears that chat.


## 39. AI Study Coach: Full Plan (2026-12-18)
- **Docs only**: [docs/product/STUDY_COACH.md](product/STUDY_COACH.md) plans the study coach end to end: storing quiz attempts (answers are graded only in the browser today), flashcards from wrong answers with Leitner spaced review, coach plans from quiz mistakes and tutor questions (Gemini 4 Hydrogen first with a site-wide daily budget, then Gemma 4, then Groq gpt-oss-120b), timestamps taken only from stored transcript segments, endpoints, authorization, rate limits, guest rules, mascot UI, reminders and opt-in email, privacy, cost and a five-phase rollout with open questions.
- **Ops**: nothing to set. No code changed.
