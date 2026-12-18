# Contributing to Youto

Thanks for contributing to **Youto**! Please follow these guidelines to keep the codebase clean, reliable, and easy to maintain.

---

## 1. Branching & Workflow

- **Never commit directly to `main`** once branch protection is enabled; open a Pull Request instead.
- Create descriptive feature/fix branches from `main`:
  - `feat/<short-description>` — new features
  - `fix/<short-description>` — bug fixes
  - `docs/<short-description>` — documentation updates
  - `chore/<short-description>` — tooling, dependencies, CI/CD, cleanup
  - `refactor/<short-description>` — internal refactoring without behavior changes

## 2. Commit Messages

Follow [Conventional Commits](https://www.conventionalcommits.org/):

```text
<type>(<optional scope>): <short imperative summary>
```

Examples:
- `feat(lessons): add timestamp jump-to-video helper`
- `fix(cors): allow production origin in FastAPI middleware`
- `docs(sdlc): add contributing and security policies`
- `ci(security): pin trivy-action version`

## 3. Local Setup

See the **Local Development** section in [`README.md`](./README.md) to run PostgreSQL, Redis, FastAPI (`backend/`), and Vite (`frontend/`).

### Never Commit Secrets
- Never commit `.env`, `.pem`, `.key`, `cookies.txt`, or hardcoded passwords in Compose/config files. The one exception is the local-only dev stack (`docker-compose.yml`), whose throwaway `postgres`/`postgres` database is never exposed beyond your machine. Production credentials live only in the server's `.env` and are read by `docker-compose.prod.yml`.
- Always use `.env.example` templates with placeholder values when adding new environment variables.

## 4. Before Opening a Pull Request

Run checks locally before pushing:

### Backend
```bash
cd backend
pip install -r requirements-dev.txt
ruff check app tests
ruff format --check app tests
pytest tests/ -v
```

### Frontend

Run from the repository root (if continuing in the same shell after the Backend checks above, run `cd ..` first):

```bash
cd frontend
npm run lint
npm run format:check
npx tsc --noEmit
npm test
npm run build
```

### Pre-commit Hooks (Recommended)
```bash
pip install pre-commit
pre-commit install
```

## 5. Database Migrations (Alembic)

When modifying SQLAlchemy models in `backend/app/models/`:
1. Generate a migration:
   ```bash
   cd backend
   alembic revision --autogenerate -m "<short_description>"
   ```
2. Review the generated file in `backend/alembic/versions/` (verify both `upgrade()` and `downgrade()` are safe).
3. Test applying and rolling back locally before committing.

## 6. Pull Request Checklist

- Fill out [`.github/PULL_REQUEST_TEMPLATE.md`](./.github/PULL_REQUEST_TEMPLATE.md).
- Keep PRs focused and small where possible.
- Update relevant documentation in `docs/` or `README.md` when behavior, APIs, or env vars change.
