# PLAN.md: audit follow-ups (Dec 2026)

Priorities: **P0** security or data exposure · **P1** correctness or broken flows · **P2** pipeline/SDLC · **P3** docs and hygiene.
Each item = one small PR with a regression test where applicable.

## P0: Security
- [x] **Token type confusion:** `get_current_user` (`middleware/auth_middleware.py`) accepts any valid JWT, so a 30-day refresh token or a `ws_ticket` works as an access token. Require `type == "access"`. Also handle a non-numeric `sub` (currently `int()` → 500).
- [ ] **IDOR on courses/lessons:** `GET /api/playlists/{id}`, `GET /api/lessons/course/{id}`, `GET /api/lessons/{id}`, `/summary` and `POST /{id}/generate-summary` don't check ownership or sharing, so any logged-in user can read any course. Add a shared `require_course_access()` dependency. Check `routes/courses.py` too.
- [ ] **Cron secret = JWT signing key in the query string:** `/api/cron/*?token=<SECRET_KEY>` leaks the signing key into proxy and access logs, and anyone holding it can forge tokens. Add a separate `CRON_SECRET` sent in an `X-Cron-Secret` header, compared with `hmac.compare_digest`.
- [ ] **Google OAuth audience bypass:** if `tokeninfo` returns 5xx, the `aud` check is skipped and the token is still accepted via `userinfo`, so a token issued to another Google client logs in. Fail closed on any non-200.
- [ ] **Insecure default `SECRET_KEY`:** `config.py` falls back to a known string. Refuse to start when it's the default or shorter than 32 characters (outside tests).
- [ ] **Unmetered LLM spend:** any user can call `generate-summary` on any lesson repeatedly. Add the access check plus per-user rate limiting (Redis).
- [ ] **Logout does nothing:** revoke the refresh token's `jti` on `/api/auth/logout` (the client sends its refresh token).

## P1: Correctness
- [ ] `PUT /api/notes/{lesson_id}` with an unknown lesson raises an FK error → 500. Return 404.
- [ ] `POST /api/playlists/extract` runs yt-dlp + Groq synchronously in the request and can block for minutes. Return a pending course quickly and move the work to a background task.
- [ ] Playlist extract errors return `detail=f"Could not extract playlist: {exc}"`, which leaks internals. Log the full error and return a generic message.
- [ ] `signup` / `google_oauth` send SMTP email inline. Move it to `BackgroundTasks`.
- [ ] `google_oauth` uses `print`/`traceback`. Switch to `logger`.
- [ ] `/api/progress/user/{user_id}/course/{course_id}` ignores `user_id`. Remove the param, or authorize it as a sharing view.
- [ ] Startup `create_all` + Alembic both manage schema. Add a baseline migration and drop `create_tables()` from the lifespan.
- [ ] Gemini model drift: `recommendation_service.py` hardcodes `gemini-3.1-flash-lite` while `llm_service.py` uses a fallback list. Centralize model names in `config.py`.

## P2: Pipeline / SDLC
- [ ] CI formats only `tests/`: `ruff format --check tests` in `test.yml` and the Makefile. Run `ruff format app` once, then check `app tests`.
- [ ] `test.yml` runs on both `push` (non-main) and `pull_request`, so every PR runs twice. Use `pull_request` + `push: main` only, and add `concurrency` with cancel-in-progress.
- [ ] Add a Redis service to the CI job (`REDIS_URL` is set but no Redis runs).
- [ ] Branch protection on `main`: required checks `backend-checks` and `frontend-checks`, 1 review, linear history.
- [ ] Deploy: run `alembic upgrade head` **before** swapping containers (`docker compose run --rm backend alembic upgrade head`), and use `-f docker-compose.prod.yml` explicitly. Today the server relies on whichever compose file is in its directory.
- [ ] Deploy pins `:latest`. Deploy `:${{ github.sha }}` and keep the previous SHA so rollback works.
- [ ] Stop building and pushing the unused frontend image (frontend ships via Vercel), or document why it's needed.
- [ ] Make Trivy blocking for CRITICAL (`exit-code: 1`) and upload SARIF to code scanning.
- [ ] Add a coverage floor (`--cov-fail-under`) and `oxlint --deny-warnings` once the 12 warnings are fixed.
- [ ] Add a CodeQL workflow (Python + JS).
- [ ] Schedule the cron endpoints (GitHub Actions `schedule` or EC2 crontab) and the `scripts/backup_postgres.sh` backups.

## P3: Docs & hygiene
- [ ] README: `cd youtube-course-converter` → `cd Youto`.
- [ ] README env table: `DATABASE_URL` default/port differs between local (5433 host) and the compose network. Document both, and add the missing `GROQ_API_KEY`, `YOUTUBE_COOKIES_PATH`, `SMTP_*`, `LOG_FORMAT`, `LOG_LEVEL`.
- [ ] README tells you to fill root `.env` for Docker Compose, but dev compose ignores `POSTGRES_*` and hardcodes the password, which contradicts the CONTRIBUTING "no hardcoded passwords" rule. Pick one approach.
- [ ] `backend/.env.example` lacks `LOG_FORMAT`/`LOG_LEVEL`. `ALLOWED_ORIGINS` in docs says "JSON array" but comma-separated also works.
- [ ] `docs/SUGGESTIONS.md` links a non-existent `devops.md`. `docs/Progress.md` still describes the Render deployment as current.
- [ ] `docs/deployment/PRODUCTION_GUIDE.md` sections 4–14 still describe Oracle Cloud + Celery (already noted in SUGGESTIONS). Rewrite them for EC2 + Nginx + Vercel.
- [ ] Add `LICENSE` (pending choice of license).
- [ ] Remove the empty `middleware/cors_middleware.py`.
