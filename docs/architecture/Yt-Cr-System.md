# YouTube Course Converter - System & DevOps Architecture

## 📁 Project Root Structure

```text
Youto/
├── frontend/                          # React Vite application (Vercel / Netlify)
├── backend/                           # FastAPI application (AWS EC2 Docker)
├── docs/
│   ├── architecture/                  # System, Backend, Frontend, and v2 specs
│   ├── deployment/                    # Production deployment guide
│   ├── Progress.md                    # Engineering changelog
│   └── SDLC_SETUP.md                  # Step-by-step SDLC cleanup & setup checklist
├── .github/
│   ├── PULL_REQUEST_TEMPLATE.md
│   ├── ISSUE_TEMPLATE/
│   └── workflows/
│       ├── build-and-deploy.yml       # Test + GHCR build + Trivy scan + EC2 deploy
│       └── test.yml                   # Run backend tests & frontend typecheck
├── docker-compose.yml                 # Local development setup
├── docker-compose.prod.yml            # Production EC2 stack
├── CONTRIBUTING.md
├── SECURITY.md
├── README.md
└── .gitignore
```

---

## 🚀 Deployment Pipeline

```text
Developer:
1. git add .
2. git commit -m "feature: add path graph"
3. git push origin main

GitHub Actions Workflow (.github/workflows/build-and-deploy.yml):
1. Checkout code
2. Run backend tests (pytest) & frontend typecheck (tsc --noEmit)
3. Build backend & frontend Docker images
4. Tag images: :latest and :<commit-sha>
5. Push to GitHub Container Registry (ghcr.io/cozyneurons/youto)
6. Scan images with Trivy (CRITICAL, HIGH)
7. SSH into AWS EC2 (ap-southeast-2)
8. Execute deploy script (`set -e` — aborts on error, no auto-rollback):
   - docker compose pull
   - docker compose up -d --remove-orphans
   - Run Alembic migrations (alembic upgrade head)
   - Prune dangling images; separate smoke test checks https://api.youto.app/api/health

AWS EC2 (t3.small, ap-southeast-2):
- Docker container pulls backend image
- Recreates/restarts FastAPI service behind Nginx + Certbot HTTPS
- Database migrations applied
- API ready at https://api.youto.app

Frontend (Vercel / Netlify):
- Detects git push on main
- Runs: npm run build
- Deploys to CDN at https://youto.app

Result:
✅ Both frontend + backend live within 5 minutes
⚠️ Brief backend restart during `docker compose up -d` container recreate
⚠️ No automatic rollback on migration or health-check failure (workflow exits 1; manual rollback to a previous `:<commit-sha>` tag / `alembic downgrade` is required)
```

---

## 🔗 Service Interactions

```text
Frontend ←→ Backend Communication:

1. Video Player
   Frontend → GET /api/lessons/{id}
   Backend → Fetch from PostgreSQL (by order_index)
   Backend → Check Redis cache first
   Response → Video URL, summary, duration

2. Notes
   Frontend → PUT /api/notes/{lesson_id} {notes: "..."}
   Backend → Update progress.notes in PostgreSQL
   Response → { saved: true }

3. Course Progress
   Frontend → GET /api/progress/user/{id}/course/{courseId}
   Backend → Count completed lessons / total lessons
   Response → { completed: 5, total: 10, percentage: 50.0 }

4. Mark Lesson Complete
   Frontend → POST /api/progress/lesson/{lesson_id}/complete
   Backend → Update progress table
   Response → { completed: true }
```

---

## 🎯 Key Architecture Decisions

| Decision | Why |
|----------|-----|
| **Zustand vs Redux** | Simpler, less boilerplate, perfect for this scale |
| **FastAPI vs Django** | 2x faster, async by default, auto API docs |
| **PostgreSQL vs MongoDB** | Relational structure needed, better for joining data |
| **Redis caching** | Speeds up Gemini responses (cache for 24h) |
| **Separate frontend/backend** | Easier deployment, better separation of concerns |
| **FastAPI BackgroundTasks + Recovery Endpoint** | Replaces Celery to eliminate dedicated worker overhead using in-process `BackgroundTasks` and PostgreSQL extraction status leases; `POST /api/cron/retry-extractions` (header `X-Cron-Secret`) is implemented for recovery, though no scheduled caller is configured in repo/deployment yet (so retries are not automatically durable across process restarts until a cron caller is scheduled) |
| **JWT + Refresh tokens** | Stateless auth, scales better |
| **Docker containerization** | Consistent environment, easy CI/CD |
| **Playlist order = lesson order** | AI does not decide course structure; order_index is set from YouTube playlist position and never changed |
| **Gemini API (with Groq phasing)** | Gemini generates per-video summaries (with metadata/title fallback); Groq groups playlists into phases |
| **Minimal UI first** | No gamification, animations, or decorative elements until core functionality is working |
