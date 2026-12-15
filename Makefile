.PHONY: help up down logs lint format format-check test build migrate hooks

RUFF := $(shell if [ -x backend/.venv/bin/ruff ]; then echo ../backend/.venv/bin/ruff; else echo ruff; fi)
PYTEST := $(shell if [ -x backend/.venv/bin/pytest ]; then echo ../backend/.venv/bin/pytest; else echo pytest; fi)
ALEMBIC := $(shell if [ -x backend/.venv/bin/alembic ]; then echo ../backend/.venv/bin/alembic; else echo alembic; fi)

help: ## Show available Make targets
	@awk 'BEGIN {FS = ":.*##"; printf "Usage:\n  make <target>\n\nTargets:\n"} /^[a-zA-Z_-]+:.*?##/ { printf "  %-14s %s\n", $$1, $$2 }' $(MAKEFILE_LIST)

up: ## Start local Docker Compose stack
	docker compose up -d

down: ## Stop local Docker Compose stack
	docker compose down

logs: ## Follow Docker Compose logs
	docker compose logs -f

lint: ## Run backend (ruff) and frontend (oxlint + tsc) checks
	cd backend && $(RUFF) check app tests
	cd frontend && npm run lint && npx tsc --noEmit

format: ## Auto-format backend (ruff) and frontend (prettier)
	cd backend && $(RUFF) format app tests
	cd frontend && npm run format

format-check: ## Check formatting without modifying files
	cd backend && $(RUFF) format --check app tests
	cd frontend && npm run format:check

test: ## Run backend pytest and frontend vitest suites
	cd backend && DATABASE_URL=$${DATABASE_URL:-sqlite:///./test.db} SECRET_KEY=$${SECRET_KEY:-test-secret-local} REDIS_URL=$${REDIS_URL:-redis://localhost:6379} $(PYTEST) tests/ -v --tb=short
	cd frontend && npm test

build: ## Build frontend production bundle
	cd frontend && npm run build

migrate: ## Apply Alembic database migrations
	cd backend && $(ALEMBIC) upgrade head

hooks: ## Install local pre-commit git hooks
	pre-commit install
