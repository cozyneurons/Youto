# PLAN.md: audit follow-ups (Dec 2026)

Priorities: **P0** security or data exposure · **P1** correctness or broken flows · **P2** pipeline/SDLC · **P3** docs and hygiene.
Each item = one small PR with a regression test where applicable.

## P0: Security
- [x] **Token type confusion:** (PR #23) `get_current_user` (`middleware/auth_middleware.py`) accepts any valid JWT, so a 30-day refresh token or a `ws_ticket` works as an access token. Require `type == "access"`. Also handle a non-numeric `sub` (currently `int()` → 500).
- [x] **IDOR on courses/lessons:** `GET /api/playlists/{id}`, `GET /api/lessons/course/{id}`, `GET /api/lessons/{id}`, `/summary` and `POST /{id}/generate-summary` don't check ownership or sharing, so any logged-in user can read any course. Add a shared `require_course_access()` dependency. Check `routes/courses.py` too. Also `POST /api/courses/{id}/share` let any user mint invite links for someone else's course, then join it from a second account. Fixed with `services/course_access.py` (owner or joined friend, else 404; only the creator can share, else 403).
- [x] **Cron secret = JWT signing key in the query string:** `/api/cron/*?token=<SECRET_KEY>` leaks the signing key into proxy and access logs, and anyone holding it can forge tokens. Add a separate `CRON_SECRET` sent in an `X-Cron-Secret` header, compared with `hmac.compare_digest`.
- [x] **Google OAuth audience bypass:** if `tokeninfo` returns 5xx, the `aud` check is skipped and the token is still accepted via `userinfo`, so a token issued to another Google client logs in. Fail closed on any non-200.
- [x] **Insecure default `SECRET_KEY`:** `config.py` falls back to a known string. Refuse to start when it's the default or shorter than 32 characters (outside tests).
- [x] **Unmetered LLM spend:** any user can call `generate-summary` on any lesson repeatedly. Add the access check plus per-user rate limiting (Redis).
- [x] **No rate limit on login or recommendations:** (rate limits done in `services/rate_limit.py`; `level` is an enum since the Dec 2026 hardening PR) `/api/auth/login` allows unlimited password guesses, and `/api/recommendations` calls the LLM for any free-text `topic` (and an unvalidated `level`, so the cache can be bypassed). Rate-limit both per user/IP and restrict `level` to an enum.
- [x] **Logout does nothing:** revoke the refresh token's `jti` on `/api/auth/logout` (the client sends its refresh token).

## P1: Correctness
- [x] `PUT /api/notes/{lesson_id}` with an unknown lesson raises an FK error → 500. Return 404.
- [x] `POST /api/playlists/extract` runs yt-dlp + Groq synchronously in the request and can block for minutes. Return a pending course quickly and move the work to a background task.
- [x] Playlist extract errors return `detail=f"Could not extract playlist: {exc}"`, which leaks internals. Log the full error and return a generic message.
- [x] `signup` / `google_oauth` send SMTP email inline. Move it to `BackgroundTasks`.
- [x] `google_oauth` uses `print`/`traceback`. Switch to `logger`.
- [x] `/api/progress/user/{user_id}/course/{course_id}` ignores `user_id`. Remove the param, or authorize it as a sharing view.
- [x] Startup `create_all` + Alembic both manage schema. Add a baseline migration and drop `create_tables()` from the lifespan.
- [x] Gemini model drift: `recommendation_service.py` hardcodes `gemini-3.1-flash-lite` while `llm_service.py` uses a fallback list. Centralize model names in `config.py`.

- [x] WebSocket endpoint takes its session from `Depends(get_db)` and queries it, so each open socket pins a pooled DB connection for its whole life. The pool is 3+5, so ~8 open course pages hang the API. Open a short-lived session for the user check and close it before `manager.connect`.
- [x] `POST /api/progress/lesson/{id}/complete` is `async def` but runs sync SQLAlchemy queries, blocking the event loop. Make it `def` (and broadcast via `anyio.from_thread`) or move DB work to a threadpool.
- [x] `POST /api/progress/watch-time` with an unknown `lesson_id` → FK error → 500, and `time_spent`/`watched_percentage` accept negatives and >100. Return 404 and add `Field` bounds.
- [x] `/api/auth/refresh` checks then revokes the `jti` in two steps, so two concurrent requests with one refresh token both succeed. Use an atomic Redis `SET NX`.
- [x] Follow-up: a playlist import that dies with the process leaves its course stuck in `import_status="processing"`. Have `/api/cron/retry-extractions` delete or retry courses stuck for >30 min.

## P2: Pipeline / SDLC
- [x] CI formats only `tests/`: `ruff format --check tests` in `test.yml` and the Makefile. Run `ruff format app` once, then check `app tests`.
- [x] `test.yml` runs on both `push` (non-main) and `pull_request`, so every PR runs twice. Use `pull_request` + `push: main` only, and add `concurrency` with cancel-in-progress.
- [x] CI never applies migrations: tests use `create_all`, and the `alembic heads` step only prints (never fails on multiple heads). Run `alembic upgrade head` + `alembic check` against the CI Postgres before pytest.
- [x] Deploy job has no `concurrency` group or `environment`, so two quick merges can deploy at once or out of order.
- [x] Add a Redis service to the CI job (`REDIS_URL` is set but no Redis runs).
- [ ] Branch protection on `main`: required checks `backend-checks` and `frontend-checks`, 1 review, linear history.
- [x] Deploy: run `alembic upgrade head` **before** swapping containers (`docker compose run --rm backend alembic upgrade head`), and use `-f docker-compose.prod.yml` explicitly. Today the server relies on whichever compose file is in its directory.
- [x] Deploy pins `:latest`. Deploy `:${{ github.sha }}` and keep the previous SHA so rollback works.
- [x] Stop building and pushing the unused frontend image (frontend ships via Vercel), or document why it's needed.
- [x] Make Trivy blocking for CRITICAL (`exit-code: 1`) and upload SARIF to code scanning. Scan before pushing: today `:latest` is pushed first, then scanned.
- [x] Add a coverage floor (`--cov-fail-under`) and `oxlint --deny-warnings` once the 12 warnings are fixed.
- [x] Add a CodeQL workflow (Python + JS).
- [x] Schedule the cron endpoints (GitHub Actions `schedule` or EC2 crontab) and the `scripts/backup_postgres.sh` backups.

## P3: Docs & hygiene
- [x] README: `cd youtube-course-converter` → `cd Youto`.
- [x] README env table: `DATABASE_URL` default/port differs between local (5433 host) and the compose network. Document both, and add the missing `GROQ_API_KEY`, `YOUTUBE_COOKIES_PATH`, `SMTP_*`, `LOG_FORMAT`, `LOG_LEVEL`.
- [x] README tells you to fill root `.env` for Docker Compose, but dev compose ignores `POSTGRES_*` and hardcodes the password, which contradicts the CONTRIBUTING "no hardcoded passwords" rule. Pick one approach.
- [x] `backend/.env.example` lacks `LOG_FORMAT`/`LOG_LEVEL`. `ALLOWED_ORIGINS` in docs says "JSON array" but comma-separated also works.
- [x] `docs/SUGGESTIONS.md` links a non-existent `devops.md`. `docs/Progress.md` still describes the Render deployment as current.
- [x] `docs/deployment/PRODUCTION_GUIDE.md` sections 4–14 still describe Oracle Cloud + Celery (already noted in SUGGESTIONS). Rewrite them for EC2 + Nginx + Vercel.
- [x] Add `LICENSE` (pending choice of license).
- [x] Remove the empty `middleware/cors_middleware.py`.
- [x] `tasks/generate_summaries.py` is never called. `tasks/send_notifications.py` is unused too, but can be reused for the "SMTP to BackgroundTasks" P1 item.
- [x] CORS `allow_origin_regex` accepts any `*.vercel.app` origin. Not exploitable today (bearer tokens, no cookies) but narrow it to this project's preview domain.

## Follow-ups from the Dec 2026 hardening review
Deferred on purpose (needs a decision, a server change, or a later release):
- [x] **Password auth is dead UI but live API** (`/api/auth/signup`, `/login`). Pre-registering a victim's email then lets the attacker into the account the victim later opens with Google. (Done 2026-12-16: password accounts must verify their email before login, and Google sign-in into an unverified account discards its password. See Progress §22.)
- [ ] Per-IP rate limits for login/signup: needs uvicorn `--proxy-headers` with a trusted proxy (uvicorn ≥ 0.31 for CIDR) first.
- [ ] Refresh-token reuse detection (revoke the token family); only after the new frontend refresh flow has been live a while.
- [ ] WebSocket ticket: single use and bound to a course (claim optional at first, since Vercel and the API deploy separately).
- [ ] `retry-extractions` re-queues lessons without claiming them (duplicate extractions); first-write progress rows can race (`uq_user_lesson`).
- [ ] `ON DELETE CASCADE` for `notifications.course_id` (migration); the route deletes them by hand for now.
- [ ] Bind the API to `127.0.0.1:8000` in `docker-compose.prod.yml` once Nginx is confirmed to proxy to `127.0.0.1` (Docker bypasses ufw).
- [ ] Phase 2 dependency upgrades (latest FastAPI etc.); frontend dead code cleanup and moving direct `api` calls into `services/`; HomePage inline `<style>` to Tailwind.


## Questions and follow-ups from the Dec 18 security/cleanup pass (PR 65)
Open questions for the owner (the items above already cover per-IP login limits, single-use WebSocket tickets and the `127.0.0.1` port binding):
- [ ] **Port 8000 binding (decide):** do it now? Server step first: switch Nginx `proxy_pass` from `http://localhost:8000` to `http://127.0.0.1:8000`, then change `docker-compose.prod.yml` to `127.0.0.1:8000:8000`. The EC2 security group already blocks 8000, so this is defence in depth.
- [ ] **Per-IP login limit (decide):** worth doing? The login limit is per email only (10 per 15 min), so one IP can try a few passwords on many accounts.
- [ ] **Access tokens after a password reset (decide):** they stay valid for up to 1 hour after a reset. Accept that, or check `pwh` in `get_current_user` (no extra DB query)?
- [ ] **Remove the legacy refresh-token branch after 2027-01-20:** `account_service.refresh_token_allowed` has a `pwh is None` branch backed by the Redis `pw_reset:{user_id}` marker. Drop it once every pre-binding refresh token has expired (30 days after the PR 65 deploy).

Doubts and smaller follow-ups:
- [ ] Try the email links on prod after the PR 65 deploy: a verify link clicked twice should show "Already verified", and a password reset should log other devices out.
- [ ] Close any Dependabot PR that still bumps the removed `gsap`, `@gsap/react` or `@types/dompurify`.
- [ ] Strict Content-Security-Policy on Vercel (`script-src 'self'`) to limit the damage an XSS could do with tokens in localStorage. Start in report-only mode.
- [ ] Production config: drop localhost from the `ALLOWED_ORIGINS` defaults in the prod `.env`; consider `docs_url=None` outside development.
- [ ] Rate-limit `POST /api/courses/` and share-link creation (DB spam; low impact).
- [ ] Key the password fingerprint (`pwh`) with HMAC. This invalidates outstanding reset and verify links, so ship it in a quiet window.
- [ ] Validate avatar URLs already stored (the new http(s) check only covers new writes).
- [ ] `utils/logger.py` reads `LOG_FORMAT`/`LOG_LEVEL` with `os.getenv`; move them into `Settings` (behaviour change: values in `.env` would then apply).
- [ ] About 100 inline styles remain (mostly `LeetcodeHeatmap.tsx`, `Navbar.tsx`); move them to Tailwind with a visual check.
- [ ] `CoursePage.tsx` opens its WebSocket directly; move that into a service or hook.
- [ ] `requests`, `python-dotenv` and `google-auth` aren't imported directly; check with pip-audit/Trivy before removing any of them.
- [ ] Tests share one SQLite `test.db`, so parallel runs collide; use a per-process DB file.
