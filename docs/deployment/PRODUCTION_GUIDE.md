# 🚀 Youto — Production Deployment Guide

> **Last updated:** December 2026
> **Active Production Stack:** Frontend on **Vercel** (`https://youto.app`) · Backend (`FastAPI` + `BackgroundTasks` + PostgreSQL 16 + Redis 7) on **AWS EC2 (`ap-southeast-2`)** behind Nginx + Certbot (`https://api.youto.app`) · CI/CD via GitHub Actions (`ghcr.io/cozyneurons/youto`) + Trivy + SSH deploy.
> For change history, see [`docker-compose.prod.yml`](../../docker-compose.prod.yml), [`.github/workflows/build-and-deploy.yml`](../../.github/workflows/build-and-deploy.yml), [`docs/Progress.md`](../Progress.md), and [`docs/SDLC_SETUP.md`](../SDLC_SETUP.md).

---

## Table of Contents

1. [Architecture Overview](#1-architecture-overview)
2. [API Keys & External Services](#2-api-keys--external-services)
3. [Environment Variables Reference](#3-environment-variables-reference)
4. [Infrastructure Setup — AWS EC2](#4-infrastructure-setup--aws-ec2)
5. [Nginx Reverse Proxy & SSL](#5-nginx-reverse-proxy--ssl)
6. [Frontend Deployment — Vercel](#6-frontend-deployment--vercel)
7. [DNS](#7-dns)
8. [CI/CD Pipeline (GitHub Actions)](#8-cicd-pipeline-github-actions)
9. [Database Migrations](#9-database-migrations)
10. [WebSockets in Production](#10-websockets-in-production)
11. [Production Compose File](#11-production-compose-file)
12. [Pre-Launch Checklist](#12-pre-launch-checklist)
13. [Monitoring & Maintenance](#13-monitoring--maintenance)
14. [Rollback Procedure](#14-rollback-procedure)
15. [YouTube Cookies & Transcripts](#15-youtube-cookies--transcripts)

---

## 1. Architecture Overview (Current)

```
                         Internet
                             │
            ┌────────────────┴────────────────┐
            │                                 │
        youto.app                       api.youto.app
            │                                 │
     Vercel                         AWS EC2 (ap-southeast-2)
   (React 19 static build)             (Ubuntu / Docker)
                                              │
                                     ┌────────┴────────┐
                                     │     Nginx        │
                                     │  (Port 80/443)   │
                                     └────────┬─────────┘
                                              │
                                          FastAPI
                                   (Port 8000 + BackgroundTasks
                                    + /api/cron/* recovery)
                                              │
                                    ┌─────────┴──────────┐
                                    │                    │
                                PostgreSQL 16         Redis 7
                                 (Internal)          (Internal)
```

**Why this split?**
- Vercel serves the React build as static files — fast, CDN-backed.
- AWS EC2 runs FastAPI, PostgreSQL 16, and Redis 7 in Docker (`docker-compose.prod.yml`), with async tasks handled by FastAPI `BackgroundTasks` and external cron recovery endpoints (`/api/cron/check-overdue`, `/api/cron/retry-extractions`).
- PostgreSQL and Redis are **never exposed publicly** — internal Docker network (`youto-net`) only.

---

## 2. API Keys & External Services

### 2.1 Services Used

| Service | Purpose | Where to get it |
|---|---|---|
| **YouTube Data API v3** | Fetching playlist/video metadata | [Google Cloud Console](https://console.cloud.google.com/) |
| **Google Gemini API** | AI-generated lesson summaries | [Google AI Studio](https://aistudio.google.com/) |
| **Groq API** | Fast LLM inference (fallback to Gemini) | [console.groq.com](https://console.groq.com/) |
| **Google OAuth 2.0** | "Sign in with Google" authentication | [Google Cloud Console → Credentials](https://console.cloud.google.com/apis/credentials) |

### 2.2 How to Set Up Each Key

#### YouTube Data API v3
1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Enable the **YouTube Data API v3**
3. Go to **Credentials → Create Credentials → API Key**
4. Restrict the key to **YouTube Data API v3** only
5. Copy → `YOUTUBE_API_KEY`

> ⚠️ Free quota: 10,000 units/day. Each playlist fetch costs ~3 units.

#### Google Gemini API
1. Go to [Google AI Studio](https://aistudio.google.com/)
2. Click **Get API Key → Create API Key**
3. Copy → `GEMINI_API_KEY`

#### Groq API
1. Go to [console.groq.com](https://console.groq.com/)
2. Go to **API Keys → Create API Key**
3. Copy → `GROQ_API_KEY`

> Used as a fallback when Gemini is unavailable or rate-limited.

#### Google OAuth 2.0
1. Go to [Google Cloud Console → Credentials](https://console.cloud.google.com/apis/credentials)
2. **Create Credentials → OAuth 2.0 Client IDs → Web application**
3. Add **Authorized JavaScript origins**:
   - `http://localhost:5173` (local dev)
   - `https://youto.app` and `https://www.youto.app` (production)
4. Copy the **Client ID** → used in both `VITE_GOOGLE_CLIENT_ID` and `GOOGLE_CLIENT_ID`

> ⚠️ You MUST add your production domain to Google OAuth before going live or you'll get an `origin_mismatch` error.

---

## 3. Environment Variables Reference

### 3.1 Backend variables

In production these go in the server's `.env` (§3.3). `docker-compose.prod.yml` builds `DATABASE_URL` from `POSTGRES_*` and sets `REDIS_URL` itself. The root [`.env.example`](../../.env.example) lists every variable.

```env
# ── Database (Compose builds DATABASE_URL from these) ───────────────────────
POSTGRES_USER=youto
POSTGRES_PASSWORD=STRONG_PASSWORD
POSTGRES_DB=youto

# ── Auth ─────────────────────────────────────────────────────────────────────
# Generate with: python -c "import secrets; print(secrets.token_hex(32))"
SECRET_KEY=GENERATE_A_RANDOM_64_CHAR_HEX_STRING
# Separate secret for /api/cron/* (X-Cron-Secret header). Generate it the same way.
CRON_SECRET=GENERATE_ANOTHER_RANDOM_64_CHAR_HEX_STRING
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=60
REFRESH_TOKEN_EXPIRE_DAYS=30

# ── Google OAuth ─────────────────────────────────────────────────────────────
GOOGLE_CLIENT_ID=YOUR_GOOGLE_CLIENT_ID.apps.googleusercontent.com

# ── CORS ─────────────────────────────────────────────────────────────────────
ALLOWED_ORIGINS=["https://youto.app","https://www.youto.app"]

# ── Email links & guest demo ─────────────────────────────────────────────────
# Links in verification / password reset emails point here.
FRONTEND_URL=https://youto.app
# Optional (defaults shown): guest accounts per UTC day, lifetime, playlist cap.
# GUEST_DAILY_CAP=50
# GUEST_TTL_HOURS=24
# GUEST_MAX_PLAYLIST_VIDEOS=15

# ── External APIs ────────────────────────────────────────────────────────────
YOUTUBE_API_KEY=YOUR_YOUTUBE_API_KEY
GEMINI_API_KEY=YOUR_GEMINI_API_KEY
GROQ_API_KEY=YOUR_GROQ_API_KEY
```

> 🔐 NEVER commit `.env` to Git. The `.gitignore` already excludes it.

### 3.2 Frontend — Vercel Environment Variables

Set these in **Vercel → Project → Settings → Environment Variables** (Production and Preview):

| Key | Value |
|---|---|
| `VITE_API_URL` | `https://api.youto.app` |
| `VITE_GOOGLE_CLIENT_ID` | `YOUR_GOOGLE_CLIENT_ID.apps.googleusercontent.com` |

### 3.3 Server — `/home/ubuntu/youto/.env`

The production compose file reads this one file for both Compose interpolation (`POSTGRES_*`, `BACKEND_TAG`) and the backend's environment. Start from the root [`.env.example`](../../.env.example). Notes:

- `APP_ENV=production` (the default) refuses to start with a placeholder or <32-character `SECRET_KEY`, or with `CRON_SECRET` equal to `SECRET_KEY`.
- `CRON_SECRET` must match the `CRON_SECRET` GitHub Actions secret used by `scheduled-jobs.yml`.
- `YOUTUBE_COOKIES_PATH` is set by `docker-compose.prod.yml`; put the cookies file in `~/youto/secrets/` (§15), not in `.env`.
- `BACKEND_TAG` is written by the deploy job (the deployed commit SHA). Don't edit it by hand except for a manual rollback (§14).

---

## 4. Infrastructure Setup — AWS EC2

### 4.1 Instance

- Ubuntu LTS on a small instance in `ap-southeast-2`, 20 GB gp3 disk.
- Attach an **Elastic IP** so the address survives stop/start. `api.youto.app` DNS and the `AWS_HOST` GitHub secret both point at it.
- **Security group inbound:** 80 and 443 from anywhere (Nginx); 22 from wherever you and GitHub Actions connect. Port 8000 stays closed: Nginx reaches the backend on `localhost:8000`.

### 4.2 Docker

```bash
sudo apt-get update && sudo apt-get upgrade -y
curl -fsSL https://get.docker.com | sh
sudo usermod -aG docker ubuntu   # log out and back in
docker compose version
```

### 4.3 App directory

The server needs no git checkout. CI ships everything it needs.

```bash
mkdir -p /home/ubuntu/youto && cd /home/ubuntu/youto
nano .env    # fill in from the root .env.example (see §3.3)
```

On each deploy, CI copies `docker-compose.prod.yml` into this directory. The scheduled backup job also copies `scripts/backup_postgres.sh` here. The first deploy creates the containers and named volumes (`youto_postgres_data`, `youto_redis_data`).

### 4.4 Log rotation

`/etc/docker/daemon.json`:

```json
{ "log-driver": "json-file", "log-opts": { "max-size": "10m", "max-file": "3" } }
```

Then run `sudo systemctl restart docker`.

---

## 5. Nginx Reverse Proxy & SSL

### 5.1 Install

```bash
sudo apt-get install nginx certbot python3-certbot-nginx -y
```

### 5.2 Site config

`/etc/nginx/sites-available/youto-api`:

```nginx
server {
    listen 80;
    server_name api.youto.app;
    return 301 https://$host$request_uri;
}

server {
    listen 443 ssl;
    server_name api.youto.app;

    ssl_certificate /etc/letsencrypt/live/api.youto.app/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/api.youto.app/privkey.pem;

    add_header X-Frame-Options DENY;
    add_header X-Content-Type-Options nosniff;

    location / {
        proxy_pass http://localhost:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;

        # WebSocket support
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
        proxy_read_timeout 86400;
    }
}
```

```bash
sudo ln -s /etc/nginx/sites-available/youto-api /etc/nginx/sites-enabled/
sudo nginx -t && sudo systemctl reload nginx
```

### 5.3 Certificate

```bash
sudo certbot --nginx -d api.youto.app   # DNS must already point at the Elastic IP
```

Certbot installs a systemd timer that renews automatically.

---

## 6. Frontend Deployment — Vercel

- Import the GitHub repo in Vercel with **Root Directory** `frontend`. The framework preset is Vite (`npm run build`, output `dist`).
- Set the environment variables from §3.2.
- SPA routing: `frontend/vercel.json` rewrites unknown paths to `index.html`.
- Every PR gets a preview URL (`youto-…-cozyneurons-projects.vercel.app`). The backend's `CORS_ORIGIN_REGEX` allows exactly that pattern.
- Custom domains `youto.app` and `www.youto.app` are configured in Vercel → Domains.

---

## 7. DNS

| Record | Name | Value |
|---|---|---|
| A | `api` | EC2 Elastic IP |
| A / CNAME | `@`, `www` | as shown in Vercel → Domains |

---

## 8. CI/CD Pipeline (GitHub Actions)

| Workflow | Trigger | What it does |
|---|---|---|
| `test.yml` | PRs (and called by deploy) | Backend: ruff, Alembic single-head/upgrade/check, pytest (Postgres 16 + Redis 7, coverage ≥ 65%). Frontend: oxlint (no warnings), prettier, tsc, vitest, build. |
| `build-and-deploy.yml` | push to `main`, manual | Tests → build backend image → Trivy (fails on fixable CRITICAL, SARIF to code scanning) → push `backend:<sha>` + `:latest` → deploy over SSH: ship compose file, set `BACKEND_TAG`, pull, migrate, swap, health check with auto-rollback → public smoke test. One deploy at a time. |
| `codeql.yml` | PRs, `main`, weekly | CodeQL for Python and JS/TS. |
| `scheduled-jobs.yml` | cron, manual | `retry-extractions` every 6 h, `check-overdue` daily 01:00 UTC, Postgres backup daily 02:30 UTC. |

### 8.1 Required GitHub secrets

| Secret | Value |
|---|---|
| `AWS_HOST` | EC2 Elastic IP or `api.youto.app` (no secret = deploy is skipped) |
| `AWS_USER` | `ubuntu` |
| `AWS_SSH_KEY` | private key whose public half is in `~/.ssh/authorized_keys` on the server |
| `CRON_SECRET` | same value as `CRON_SECRET` in the server's `.env` |
| `AWS_HOST_FINGERPRINT` | optional but recommended: SSH host key fingerprint, from `ssh-keygen -lf /etc/ssh/ssh_host_ed25519_key.pub` on the server; store only the `SHA256:…` part. Until it is set, the deploy does not verify the host key. |

### 8.2 CI SSH key

```bash
ssh-keygen -t ed25519 -C "youto-ci" -f ~/.ssh/youto_ci -N ""
ssh-copy-id -i ~/.ssh/youto_ci.pub ubuntu@<elastic-ip>
cat ~/.ssh/youto_ci   # paste into the AWS_SSH_KEY secret
```

---

## 9. Database Migrations

The schema comes only from Alembic (root revision `0000_baseline`). The deploy runs `alembic upgrade head` with the new image before swapping containers, so routine releases need nothing by hand.

```bash
# Local dev — after changing a model
cd backend && alembic revision --autogenerate -m "describe your change" && alembic upgrade head

# On the server
cd ~/youto
docker compose -f docker-compose.prod.yml exec backend alembic current
docker compose -f docker-compose.prod.yml exec backend alembic downgrade -1
```

Migrations must be backward compatible with the previous image (expand, then contract): auto-rollback and manual `image_tag` rollbacks run the older code against the already-migrated schema. Add columns as nullable or with a server default, and drop or rename them only in a later release.

### 9.1 Unstamped database (one-time fix, Dec 2026)

Until Dec 2026, `backend/.dockerignore` excluded `alembic/versions/`, so the image had no migrations and every deploy's `alembic upgrade head` did nothing. Production's schema came from the old startup `create_all`, and `alembic_version` was never written. The `0000_baseline` migration now refuses to run on a database that has tables but no stamp ("Tables exist but the database has no Alembic stamp"), so the deploy stops before swapping containers instead of failing half-way.

Fix it once, **before** deploying an image that contains migrations:

```bash
cd ~/youto
C="docker compose -f docker-compose.prod.yml"

# 1. Inspect (read-only)
$C exec -T postgres sh -c 'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -c "select * from alembic_version" -c "\d courses" -c "\d lessons" -c "\dt"'

# 2. Back up first
$C exec -T postgres sh -c 'pg_dump -U "$POSTGRES_USER" -d "$POSTGRES_DB" -Fc' > ~/youto-pre-stamp-$(date -u +%Y%m%dT%H%M%SZ).dump
ls -l ~/youto-pre-stamp-*.dump
```

| What step 1 shows | What to do |
|---|---|
| `alembic_version` has a row | Nothing. The next deploy applies what is missing. |
| No row; `lessons` has `phase`, `extraction_status`, `extraction_attempts`, `extraction_error`, `processing_started_at`; `courses.deadline` is `date`; `notifications` exists; `courses.import_status` is missing | Expected case. Run the SQL below: it does exactly what revision `b7e2c4a91f30` does and stamps it. |
| No row and some of those columns are missing | Stamp the last revision whose change is present (`7c363ff52dd4` lessons.phase → `5b8d93512530` courses.deadline → `a1008ed2744f` deadline as date → `e029c30e124e` notifications → `d6bef82b2171` extraction columns → `b7e2c4a91f30` import_status) with `INSERT INTO alembic_version VALUES ('<rev>')`, and let the deploy apply the rest. |

```bash
$C exec -T postgres sh -c 'psql -v ON_ERROR_STOP=1 -U "$POSTGRES_USER" -d "$POSTGRES_DB"' <<'SQL'
BEGIN;
ALTER TABLE courses ADD COLUMN IF NOT EXISTS import_status VARCHAR NOT NULL DEFAULT 'ready';
CREATE TABLE IF NOT EXISTS alembic_version (version_num VARCHAR(32) NOT NULL,
  CONSTRAINT alembic_version_pkc PRIMARY KEY (version_num));
INSERT INTO alembic_version (version_num) SELECT 'b7e2c4a91f30'
  WHERE NOT EXISTS (SELECT 1 FROM alembic_version);
COMMIT;
SQL
```

Adding a column with a constant default is instant on Postgres 11+. Afterwards `select * from alembic_version` shows `b7e2c4a91f30`, playlist import works again, and once an image with migrations is deployed, `$C run --rm backend alembic current` shows `b7e2c4a91f30 (head)`.

---

## 10. WebSockets in Production

The connection manager is in-process, so run a single uvicorn worker in a single backend container (the default). Nginx (§5.2) already forwards the `Upgrade`/`Connection` headers. Scaling out would need a shared pub/sub (e.g. Redis) for broadcasts.

---

## 11. Production Compose File

[`docker-compose.prod.yml`](../../docker-compose.prod.yml) is the only compose file production uses. It runs `postgres:16-alpine`, `redis:7-alpine`, and `ghcr.io/cozyneurons/youto/backend:${BACKEND_TAG:-latest}` on port 8000. Change it in the repo, not on the server: the next deploy overwrites the server copy.

---

## 12. Pre-Launch Checklist

- [ ] `.env` on the server has a real `SECRET_KEY` (≥ 32 chars), `CRON_SECRET`, and strong `POSTGRES_PASSWORD`.
- [ ] Security group: 80/443 open, 22 restricted, 8000 closed.
- [ ] Elastic IP attached; `api.youto.app` resolves to it; certbot certificate issued.
- [ ] GitHub secrets from §8.1 are set; branch ruleset on `main` requires `backend-checks` and `frontend-checks`.
- [ ] `ALLOWED_ORIGINS` includes the production frontend origins.
- [ ] Vercel env vars set; Google OAuth client lists the production and preview origins.
- [ ] A manual run of each `scheduled-jobs.yml` job succeeds.

---

## 13. Monitoring & Maintenance

```bash
cd ~/youto
C="docker compose -f docker-compose.prod.yml"

$C ps                              # status
$C logs -f --tail 100 backend      # live backend logs
docker stats --no-stream           # CPU / memory
df -h /                            # disk (backups live in ~/youto/backups)
ls -lh backups | tail              # last backups (7-day retention)

```

Backups (verified custom-format dumps, optional encrypted off-site copy) and restore steps: see [BACKUPS.md](BACKUPS.md).

Health: `https://api.youto.app/api/health` (process is up) and `/api/ready` (database reachable and migrations stamped; the deploy checks this one). A failed deploy or a failed scheduled job sends GitHub's usual workflow-failure email.

---

## 14. Rollback Procedure

```bash
# Option 1 (preferred) — redeploy an earlier image from GHCR, no rebuild:
# GitHub → Actions → Build & Deploy → Run workflow → image_tag = <full commit SHA>
# Migrations are skipped on this path. If the rollback crosses a migration,
# downgrade first (Option 2) while the newer image is still running.

# Option 1b — same thing by hand on the server
sed -i '/^BACKEND_TAG=/d' .env && echo "BACKEND_TAG=<full commit SHA>" >> .env
docker compose -f docker-compose.prod.yml pull backend && docker compose -f docker-compose.prod.yml up -d backend

# Option 2 — roll back the last DB migration
docker compose -f docker-compose.prod.yml exec backend alembic downgrade -1

# Option 3 — restore from a backup (see §13)
```

A deploy whose health check fails rolls the backend back to the previous image automatically. The job still fails, so you'll see it.

---

## 15. YouTube Cookies & Transcripts

YouTube answers requests from cloud servers with "Sign in to confirm you're not a bot", so without cookies most lessons get no transcript. The fix costs nothing: cookies from a **throwaway** Google account (never your main one; YouTube can flag accounts used this way).

**Export** (on your computer): sign in to the throwaway account in a private window, open youtube.com, export the cookies in Netscape format with an extension such as "Get cookies.txt LOCALLY", and close the window **without signing out** (signing out invalidates them). The file works like a password: never commit, upload or share it.

**Install** (once, and again whenever they expire). A step-by-step version for non-developers, which copies the file by clipboard instead of `scp`, is in [YOUTUBE_COOKIES.md](YOUTUBE_COOKIES.md):

```bash
# From your computer:
scp -i <key.pem> youtube_cookies.txt ubuntu@<server-ip>:~/youtube_cookies.txt

# On the server: owned by the container's user (10001), readable by no one else.
cd ~/youto
sudo install -o 10001 -g 10001 -m 600 ~/youtube_cookies.txt secrets/youtube_cookies.txt
rm ~/youtube_cookies.txt
docker compose -f docker-compose.prod.yml up -d --force-recreate backend
```

The deploy job creates `~/youto/secrets` (mode 711) if it is missing. The directory is mounted read-only at `/run/youto-secrets`, and `YOUTUBE_COOKIES_PATH` points there. The backend copies the file to a private temp file because yt-dlp rewrites cookies as YouTube rotates them; a newly uploaded file replaces that copy on the next request.

**Check one video, then backfill** (one video at a time, 20 s apart, stops after 3 blocked videos in a row; safe to stop and rerun):

```bash
C="docker compose -f docker-compose.prod.yml"
$C exec -T backend python -m app.tasks.backfill_transcripts --limit 1
nohup $C exec -T backend python -m app.tasks.backfill_transcripts --limit 500 > ~/backfill.log 2>&1 &
tail -f ~/backfill.log
```

**Status of each lesson** (`lessons.extraction_status`): `completed` (transcript and timestamped `transcript_segments` saved), `no_transcript` (the video has no captions or is unavailable; not retried), `pending_retry` → `failed` after 3 attempts (YouTube blocked the request; `extraction_error` starts with `blocked:`). Coverage:

```bash
$C exec -T postgres sh -c 'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -c "SELECT extraction_status, count(*), count(transcript) AS with_transcript FROM lessons GROUP BY 1;"'
```

**Knowing when they expire:** cookies usually last weeks to a couple of months, and die early if you sign out of the account or change its password. The 6-hourly `retry-extractions` job (`scheduled-jobs.yml`) reads `transcripts` from the endpoint's answer and **fails with "YouTube cookies need replacing"** when at least 3 lessons were blocked in the last 24 hours and blocked outnumbers completed. GitHub emails you about the failed run. Then export and install new cookies as above, and run the backfill once: the cron gives up on a lesson after 3 blocked attempts, and the backfill picks those up again.

---

## Quick Reference

| Resource | URL / Command |
|---|---|
| Frontend (prod) | `https://youto.app` |
| Backend API (prod) | `https://api.youto.app` |
| API Docs (Swagger) | `https://api.youto.app/docs` |
| Health Check | `https://api.youto.app/api/health` |
| Frontend (local) | `http://localhost:5173` |
| Backend (local) | `http://localhost:8000` |
| View all logs (server) | `docker compose -f docker-compose.prod.yml logs -f` |
| Restart everything | `docker compose -f docker-compose.prod.yml up -d` |
| Run DB migrations | `docker compose -f docker-compose.prod.yml exec backend alembic upgrade head` |

---

*Stack: FastAPI · PostgreSQL 16 · Redis 7 · BackgroundTasks & Cron Recovery · React 19 · Vite · Docker · Nginx · Certbot*
