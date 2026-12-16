#!/usr/bin/env bash
# Daily PostgreSQL backup for the EC2 Docker Compose stack.
# Usage: scripts/backup_postgres.sh [backup_dir]
#
# Local: verified custom-format dumps (pg_dump -Fc), kept BACKUP_RETENTION_DAYS (default 7).
# Off-site (optional, off until BACKUP_REMOTE_PATH is set): each dump is gpg-encrypted and
# copied to an S3-compatible bucket (Cloudflare R2, Backblaze B2) with rclone.
# Settings are read from .env.backup next to docker-compose.prod.yml (never the app's .env,
# and the file is parsed, not executed). See docs/deployment/BACKUPS.md.
set -euo pipefail
umask 077

REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
COMPOSE_FILE="${COMPOSE_FILE:-${REPO_DIR}/docker-compose.prod.yml}"
BACKUP_DIR="${1:-${REPO_DIR}/backups}"
BACKUP_ENV_FILE="${BACKUP_ENV_FILE:-${REPO_DIR}/.env.backup}"
DOCKER="${DOCKER:-docker}" # the CI test points this at a stub

# Read BACKUP_* keys without executing the file. Variables already set in the
# environment win over the file.
if [[ -f "${BACKUP_ENV_FILE}" ]]; then
  while IFS='=' read -r key value || [[ -n "${key}" ]]; do
    [[ "${key}" =~ ^BACKUP_[A-Z0-9_]+$ ]] || continue
    value="${value%$'\r'}"
    if [[ "${value}" =~ ^\"(.*)\"$ || "${value}" =~ ^\'(.*)\'$ ]]; then
      value="${BASH_REMATCH[1]}"
    fi
    if [[ -z "${!key:-}" ]]; then
      printf -v "${key}" '%s' "${value}" # shell variable only; not exported to children
    fi
  done < "${BACKUP_ENV_FILE}"
fi

# RETENTION_DAYS is the old script's name; still honoured.
RETENTION_DAYS="${BACKUP_RETENTION_DAYS:-${RETENTION_DAYS:-7}}"
if ! [[ "${RETENTION_DAYS}" =~ ^[0-9]+$ ]]; then
  echo "BACKUP_RETENTION_DAYS must be a whole number of days" >&2
  exit 1
fi

compose() { "${DOCKER}" compose -f "${COMPOSE_FILE}" "$@"; }

mkdir -p "${BACKUP_DIR}"
exec 9> "${BACKUP_DIR}/.lock"
if ! flock -n 9; then
  echo "Another backup is already running" >&2
  exit 1
fi

TS="$(date -u +%Y%m%dT%H%M%SZ)"
NAME="youto_${TS}.dump"
FINAL="${BACKUP_DIR}/${NAME}"
PARTIAL="${FINAL}.partial"
ENCRYPTED="${FINAL}.gpg"
# Whatever happens, never leave a half-written dump or the temporary encrypted copy.
trap 'rm -f "${PARTIAL}" "${PARTIAL}.toc" "${ENCRYPTED}"' EXIT

echo "Creating backup ${FINAL}"
# Credentials come from the postgres container's own environment; .env is never sourced.
# shellcheck disable=SC2016 # expanded inside the container
compose exec -T postgres sh -c 'pg_dump -U "$POSTGRES_USER" -d "$POSTGRES_DB" -Fc -Z 6' \
  > "${PARTIAL}"

# Verify: the archive must have a readable table of contents that includes users data.
compose exec -T postgres pg_restore -l < "${PARTIAL}" > "${PARTIAL}.toc"
if ! grep -q "TABLE DATA public users " "${PARTIAL}.toc"; then
  echo "Backup verification failed: the dump has no users table data" >&2
  exit 1
fi
mv "${PARTIAL}" "${FINAL}"
(cd "${BACKUP_DIR}" && sha256sum "${NAME}" > "${NAME}.sha256")

if [[ -n "${BACKUP_REMOTE_PATH:-}" ]]; then
  for tool in rclone gpg; do
    if ! command -v "${tool}" > /dev/null; then
      echo "Off-site backup is on (BACKUP_REMOTE_PATH) but ${tool} is not installed;" \
        "the local backup ${FINAL} was kept" >&2
      exit 1
    fi
  done
  : "${BACKUP_S3_ENDPOINT:?BACKUP_S3_ENDPOINT is required for off-site backups}"
  : "${BACKUP_S3_ACCESS_KEY_ID:?BACKUP_S3_ACCESS_KEY_ID is required for off-site backups}"
  : "${BACKUP_S3_SECRET_ACCESS_KEY:?BACKUP_S3_SECRET_ACCESS_KEY is required for off-site backups}"
  : "${BACKUP_GPG_PASSPHRASE_FILE:?BACKUP_GPG_PASSPHRASE_FILE is required (dumps hold personal data)}"
  if [[ ! -r "${BACKUP_GPG_PASSPHRASE_FILE}" ]]; then
    echo "Cannot read BACKUP_GPG_PASSPHRASE_FILE (${BACKUP_GPG_PASSPHRASE_FILE})" >&2
    exit 1
  fi

  gpg --batch --yes --pinentry-mode loopback --symmetric --cipher-algo AES256 \
    --passphrase-file "${BACKUP_GPG_PASSPHRASE_FILE}" --output "${ENCRYPTED}" "${FINAL}"

  # rclone is configured from the environment only; no rclone.conf on the server.
  export RCLONE_CONFIG_OFFSITE_TYPE=s3 \
    RCLONE_CONFIG_OFFSITE_PROVIDER="${BACKUP_S3_PROVIDER:-Other}" \
    RCLONE_CONFIG_OFFSITE_ENDPOINT="${BACKUP_S3_ENDPOINT}" \
    RCLONE_CONFIG_OFFSITE_REGION="${BACKUP_S3_REGION:-auto}" \
    RCLONE_CONFIG_OFFSITE_ACCESS_KEY_ID="${BACKUP_S3_ACCESS_KEY_ID}" \
    RCLONE_CONFIG_OFFSITE_SECRET_ACCESS_KEY="${BACKUP_S3_SECRET_ACCESS_KEY}" \
    RCLONE_CONFIG_OFFSITE_NO_CHECK_BUCKET=true
  month="$(date -u +%Y/%m)"
  echo "Uploading encrypted copy as .../${month}/${NAME}.gpg"
  # --no-check-dest and --s3-no-head let a write-only key work (no read or list rights).
  rclone copyto --no-check-dest --s3-no-head --retries 3 \
    "${ENCRYPTED}" "offsite:${BACKUP_REMOTE_PATH%/}/${month}/${NAME}.gpg"
fi

# Prune only after a verified backup (and upload, when enabled) succeeded.
# *.sql.gz are dumps from the old script.
find "${BACKUP_DIR}" -maxdepth 1 -type f \
  \( -name 'youto_*.dump' -o -name 'youto_*.dump.sha256' -o -name '*.sql.gz' \) \
  -mtime "+${RETENTION_DAYS}" -delete
echo "Backup complete: ${FINAL} ($(du -h "${FINAL}" | cut -f1))"
