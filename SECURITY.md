# Security Policy

## Reporting a Vulnerability

If you discover a security vulnerability in **Youto**, please **do not** open a public GitHub issue.

Instead, report it privately via:
- GitHub Security Advisories (**Security → Advisories → Report a vulnerability** on the repository), or
- Direct contact with the repository maintainer (`cozyneurons`).

Please include:
1. A clear description of the vulnerability and potential impact.
2. Steps to reproduce or a minimal proof of concept.
3. Affected file paths, endpoints, or deployment components (if known).

---

## Security & Secret Hygiene Rules

- **No hardcoded credentials**: Never commit `.env` files, API keys (`GEMINI_API_KEY`, `YOUTUBE_API_KEY`, `GROQ_API_KEY`), JWT `SECRET_KEY`, SSH keys (`.pem`), YouTube `cookies.txt`, or default database passwords in code or `docker-compose*.yml`.
- **Credential rotation**: If a secret is ever exposed in git history or logs, revoke/rotate it immediately on the provider, update the server `.env`, and recreate **only** the affected Compose service(s) (`docker compose -f docker-compose.prod.yml up -d --force-recreate <service>` — e.g., `backend` for API/`SECRET_KEY` secrets, or `postgres backend` after updating the DB password) so Compose injects the new environment variables before resolving the alert. Because FastAPI `BackgroundTasks` are in-process and retries are not automatically scheduled, trigger recovery after restarting `backend` to re-queue any interrupted extractions: `curl -X POST "https://api.youto.app/api/cron/retry-extractions?token=<SECRET_KEY>"`.
- **Database & Redis isolation**: PostgreSQL and Redis must remain bound to the internal Docker network in production and never exposed publicly.
- **CI Security Scanning**: Container images built on `main` are scanned with Trivy (`CRITICAL,HIGH`) in `.github/workflows/build-and-deploy.yml`.
