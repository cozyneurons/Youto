# YouTube Course Converter - System & DevOps Architecture

## 📁 Project Root Structure

```text
Youto/
├── frontend/                          # React Vite application (Vercel)
├── backend/                           # FastAPI application (AWS EC2 Docker)
├── docs/
│   ├── architecture/                  # System, Backend, Frontend, v2 specs, Graphify
│   ├── deployment/                    # Production guide, backups
│   ├── product/                       # Guest demo, guided tour, AI mascot, AI agent plan
│   ├── research/                      # Parked research notes
│   ├── Progress.md                    # Engineering changelog
│   ├── SDLC_SETUP.md                  # Step-by-step SDLC cleanup & setup checklist
│   └── SUGGESTIONS.md                 # Prioritized engineering suggestions
├── .github/
│   ├── PULL_REQUEST_TEMPLATE.md
│   ├── ISSUE_TEMPLATE/
│   ├── dependabot.yml
│   └── workflows/
│       ├── build-and-deploy.yml       # Tests → build → Trivy gate → GHCR push → migrate → EC2 deploy
│       ├── test.yml                   # Backend + frontend checks (PRs, pushes to main, reused by deploy)
│       ├── scheduled-jobs.yml         # Cron endpoints + daily Postgres backup
│       └── codeql.yml                 # CodeQL (Python + JS)
├── graphify-out/                      # Committed code graph (graph.json, GRAPH_REPORT.md)
├── scripts/                           # backup_postgres.sh and other ops scripts
├── docker-compose.yml                 # Local development setup
├── docker-compose.prod.yml            # Production EC2 stack
├── Makefile                           # make up / lint / test / migrate …
├── CLAUDE.md                          # Agent/contributor quick reference
├── PLAN.md                            # Open audit follow-ups
├── CONTRIBUTING.md
├── SECURITY.md
├── README.md
└── .gitignore
```

---

## 🚀 Deployment Pipeline

```text
Developer:
1. git checkout -b feat/path-graph
2. git commit -m "feat(course): add path graph"
3. Open a PR → test.yml runs backend + frontend checks
4. Merge to main (merging is a release)

GitHub Actions Workflow (.github/workflows/build-and-deploy.yml, on push to main):
1. test: reuses test.yml (ruff, pytest on Postgres + alembic upgrade/check, oxlint, prettier, tsc, vitest, build)
2. build: build the backend Docker image (frontend ships via Vercel, no image)
3. Trivy: SARIF report to code scanning; fail on fixable CRITICAL
4. Push ghcr.io/cozyneurons/youto/backend:<commit-sha> and :latest
5. deploy: SSH into AWS EC2 (ap-southeast-2), in /home/ubuntu/youto:
   - copy the repo's docker-compose.prod.yml to the server (validated first)
   - docker compose pull backend (only the backend image)
   - docker compose run --rm backend alembic upgrade head (BEFORE swapping containers)
   - record BACKEND_TAG=<sha> in .env, docker compose up -d --remove-orphans
   - poll http://127.0.0.1:8000/api/ready; if unhealthy, roll back to the previous image and fail
   - prune backend images older than a week
6. Smoke test: https://api.youto.app/api/health

Manual rollback: run the workflow by hand with image_tag = an earlier full commit SHA
(migrations are skipped; downgrade by hand first if the rollback crosses a migration).

AWS EC2 (ap-southeast-2):
- FastAPI container behind Nginx + Certbot HTTPS
- API ready at https://api.youto.app

Frontend (Vercel):
- Detects git push on main
- Runs: npm run build
- Deploys to CDN at https://youto.app

Result:
✅ Both frontend + backend live within minutes
⚠️ Brief backend restart during `docker compose up -d` container recreate
⚠️ Auto-rollback covers a failed health check only; a failed migration stops the deploy before containers swap
```

---

## 🔗 Service Interactions

```text
Frontend ←→ Backend Communication:

1. Video Player
   Frontend → GET /api/lessons/{id}
   Backend → Check course access, fetch from PostgreSQL
   Response → Video URL, summary, duration

2. Notes
   Frontend → PUT /api/notes/{lesson_id}
   Backend → Check course access, update progress.notes in PostgreSQL
   Response → { saved: true }

3. Course Progress
   Frontend → GET /api/progress/user/{id}/course/{courseId}
   Backend → Check course access (the path user_id is not trusted)
   Backend → Count completed lessons / total lessons
   Response → { completed: 5, total: 10, percentage: 50.0 }

4. Mark Lesson Complete
   Frontend → POST /api/progress/lesson/{lesson_id}/complete
   Backend → Update progress table, broadcast to the course's WebSocket room
   Response → { completed: true }

5. Summary & Quiz
   Frontend → POST /api/lessons/{id}/generate-summary · GET/POST /api/lessons/{id}/quiz
             · GET/POST/DELETE /api/lessons/{id}/tutor (AI tutor chat)
   Backend → Fetch the transcript on demand (SerpApi, then Supadata), save it, call Gemini
   Response → summary / 10 multiple-choice questions (saved per lesson)
```

---

## 🎯 Key Architecture Decisions

| Decision | Why |
|----------|-----|
| **Zustand vs Redux** | Simpler, less boilerplate, perfect for this scale |
| **FastAPI vs Django** | 2x faster, async by default, auto API docs |
| **PostgreSQL vs MongoDB** | Relational structure needed, better for joining data |
| **Redis** | Caches Discover recommendations and playlist curricula, stores revoked refresh-token `jti`s, rate-limit counters and the guest daily cap |
| **Separate frontend/backend** | Easier deployment, better separation of concerns |
| **FastAPI BackgroundTasks + Recovery Endpoint** | Replaces Celery to eliminate dedicated worker overhead using in-process `BackgroundTasks` and PostgreSQL extraction status leases; `POST /api/cron/retry-extractions` (header `X-Cron-Secret`) is implemented for recovery, called every 6 h by `.github/workflows/scheduled-jobs.yml` |
| **JWT + Refresh tokens** | Stateless auth, scales better |
| **Docker containerization** | Consistent environment, easy CI/CD |
| **Playlist order = lesson order** | AI does not decide course structure; order_index is set from YouTube playlist position and never changed |
| **Gemini API (with Groq phasing)** | Gemini generates per-video summaries (with metadata/title fallback); Groq groups playlists into phases |
| **Minimal UI first** | No gamification, animations, or decorative elements until core functionality is working |
