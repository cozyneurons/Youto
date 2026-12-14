#!/usr/bin/env bash
set -euo pipefail

# Scheduled PostgreSQL backup script for EC2 production Docker Compose.
# Usage: ./scripts/backup_postgres.sh [backup_dir]

REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
COMPOSE_FILE="${COMPOSE_FILE:-${REPO_DIR}/docker-compose.prod.yml}"
BACKUP_DIR="${1:-${REPO_DIR}/backups}"
RETENTION_DAYS="${RETENTION_DAYS:-7}"

if [[ -f "${REPO_DIR}/.env" ]]; then
  set -a
  # shellcheck disable=SC1091
  source "${REPO_DIR}/.env"
  set +a
fi

PG_USER="${POSTGRES_USER:-postgres}"
PG_DB="${POSTGRES_DB:-youto}"

mkdir -p "${BACKUP_DIR}"
TIMESTAMP="$(date -u +%Y%m%d_%H%M%S)"
BACKUP_FILE="${BACKUP_DIR}/${PG_DB}_${TIMESTAMP}.sql.gz"

echo "Creating backup: ${BACKUP_FILE}"
docker compose -f "${COMPOSE_FILE}" exec -T postgres \
  pg_dump -U "${PG_USER}" "${PG_DB}" | gzip > "${BACKUP_FILE}"

if [[ ! -s "${BACKUP_FILE}" ]]; then
  rm -f "${BACKUP_FILE}"
  echo "Backup failed: output file is empty" >&2
  exit 1
fi

find "${BACKUP_DIR}" -name "${PG_DB}_*.sql.gz" -type f -mtime "+${RETENTION_DAYS}" -delete
echo "Backup complete: ${BACKUP_FILE}"
