#!/usr/bin/env bash
# Tests for scripts/backup_postgres.sh, with docker (and rclone) replaced by stubs.
# Usage: scripts/tests/test_backup_postgres.sh [path/to/backup_postgres.sh]
# Each case runs the script from a scratch "repo"; BIN (first on PATH) holds the stubs.
set -uo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SCRIPT="$(cd "$(dirname "${1:-${HERE}/../backup_postgres.sh}")" && pwd)/$(basename "${1:-backup_postgres.sh}")"
WORK="$(mktemp -d)"
trap 'rm -rf "${WORK}"' EXIT

BIN="${WORK}/bin"
mkdir -p "${BIN}"
ln -s "${HERE}/fake-docker" "${BIN}/docker"

failures=0
pass() { echo "ok   - $1"; }
fail() {
  echo "FAIL - $1" >&2
  failures=$((failures + 1))
}

# new_repo NAME: scratch repo dir with the script under test at scripts/backup_postgres.sh
new_repo() {
  local repo="${WORK}/$1"
  mkdir -p "${repo}/scripts"
  cp "${SCRIPT}" "${repo}/scripts/backup_postgres.sh"
  echo "${repo}"
}

# run_backup REPO [VAR=value ...]: run the script without inherited backup settings
run_backup() {
  local repo="$1"
  shift
  local unset=()
  for var in $(compgen -e | grep -E '^(BACKUP_|RCLONE_|RETENTION_DAYS$|COMPOSE_FILE$|DOCKER$)'); do
    unset+=(-u "${var}")
  done
  env "${unset[@]}" PATH="${BIN}:${PATH}" HOME="${WORK}" BACKUP_ENV_FILE=/dev/null "$@" \
    bash "${repo}/scripts/backup_postgres.sh" "${repo}/backups" \
    > "${repo}/out.log" 2>&1
}

# backup_files REPO: everything left in the backup dir except the lock file
backup_files() { find "$1/backups" -mindepth 1 -maxdepth 1 ! -name .lock -printf '%f\n' | sort; }

# 1. Success: one verified dump plus checksum, nothing partial, private file mode.
repo="$(new_repo success)"
if run_backup "${repo}"; then
  files="$(backup_files "${repo}")"
  dump="$(echo "${files}" | grep -E '^youto_[0-9]{8}T[0-9]{6}Z\.dump$' || true)"
  if [[ -n "${dump}" && "$(echo "${files}" | wc -l)" -eq 2 ]] \
    && echo "${files}" | grep -qx "${dump}.sha256" \
    && [[ "$(stat -c %a "${repo}/backups/${dump}")" == 600 ]] \
    && (cd "${repo}/backups" && sha256sum -c --quiet "${dump}.sha256"); then
    pass "success leaves one private, checksummed dump"
  else
    fail "success: unexpected files: ${files}"
  fi
else
  fail "success: script exited non-zero: $(cat "${repo}/out.log")"
fi

# 2. pg_dump fails mid-stream: non-zero exit and no dump of any kind left behind.
#    The old script left a truncated youto_*.sql.gz here.
repo="$(new_repo dump-fails)"
if run_backup "${repo}" FAKE_DUMP_FAIL=1; then
  fail "dump failure: script exited 0"
elif [[ -n "$(backup_files "${repo}")" ]]; then
  fail "dump failure left files behind: $(backup_files "${repo}" | tr '\n' ' ')"
else
  pass "a failed pg_dump leaves nothing behind"
fi

# 3. The archive's table of contents has no users data: non-zero, no .dump kept.
repo="$(new_repo empty-toc)"
if run_backup "${repo}" FAKE_TOC_EMPTY=1; then
  fail "empty TOC: script exited 0"
elif [[ -n "$(backup_files "${repo}")" ]]; then
  fail "empty TOC left files behind: $(backup_files "${repo}" | tr '\n' ' ')"
else
  pass "an unverifiable dump is rejected"
fi

# 4. Off-site on but rclone missing: non-zero with a clear message; local dump kept.
repo="$(new_repo no-rclone)"
if type -P rclone > /dev/null; then
  echo "skip - rclone is installed on this machine, can't test it missing"
elif run_backup "${repo}" BACKUP_REMOTE_PATH=bucket/postgres; then
  fail "off-site without rclone: script exited 0"
elif ! grep -q "rclone is not installed" "${repo}/out.log"; then
  fail "off-site without rclone: unclear message: $(cat "${repo}/out.log")"
elif ! backup_files "${repo}" | grep -qE '^youto_.*\.dump$'; then
  fail "off-site without rclone: local dump was not kept"
else
  pass "off-site without rclone fails loudly and keeps the local dump"
fi

# 5. Off-site on: uploads a gpg-encrypted copy that decrypts to the local dump, and
#    leaves no encrypted file locally.
repo="$(new_repo offsite)"
ln -sf "${HERE}/fake-rclone" "${BIN}/rclone"
printf 'correct horse battery staple\n' > "${WORK}/passphrase"
mkdir -m 700 "${WORK}/gnupg"
if run_backup "${repo}" BACKUP_REMOTE_PATH=bucket/postgres/ BACKUP_S3_ENDPOINT=https://s3.example \
  BACKUP_S3_ACCESS_KEY_ID=key BACKUP_S3_SECRET_ACCESS_KEY=secret \
  BACKUP_GPG_PASSPHRASE_FILE="${WORK}/passphrase" FAKE_RCLONE_DIR="${WORK}/remote" \
  GNUPGHOME="${WORK}/gnupg"; then
  dump="$(backup_files "${repo}" | grep -E '\.dump$')"
  uploaded="$(find "${WORK}/remote/bucket/postgres" -name "${dump}.gpg" 2>/dev/null)"
  if [[ -z "${uploaded}" ]]; then
    fail "off-site: no encrypted copy uploaded"
  elif backup_files "${repo}" | grep -q '\.gpg$'; then
    fail "off-site: encrypted copy left in the backup dir"
  elif ! GNUPGHOME="${WORK}/gnupg" gpg --batch --quiet --pinentry-mode loopback \
    --passphrase-file "${WORK}/passphrase" --decrypt "${uploaded}" 2> /dev/null \
    | cmp -s - "${repo}/backups/${dump}"; then
    fail "off-site: uploaded copy does not decrypt to the local dump"
  else
    pass "off-site uploads an encrypted copy that decrypts to the dump"
  fi
else
  fail "off-site: script exited non-zero: $(cat "${repo}/out.log")"
fi
rm -f "${BIN}/rclone"

# 6. The settings file is parsed, never executed.
repo="$(new_repo env-file)"
cat > "${repo}/.env.backup" << EOF
# comment
\$(touch ${WORK}/pwned)
BACKUP_RETENTION_DAYS="3"
\`touch ${WORK}/pwned\`
EOF
mkdir -p "${repo}/backups"
touch -d '5 days ago' "${repo}/backups/youto_20200101T000000Z.dump"
if run_backup "${repo}" BACKUP_ENV_FILE="${repo}/.env.backup" && [[ ! -e "${WORK}/pwned" ]] \
  && [[ ! -e "${repo}/backups/youto_20200101T000000Z.dump" ]]; then
  pass "the settings file is parsed (retention 3 applied), not executed"
else
  fail "env file: run failed or file content was executed: $(cat "${repo}/out.log")"
fi

# 7. A second run while one holds the lock exits non-zero without dumping.
repo="$(new_repo locked)"
mkdir -p "${repo}/backups"
exec 8> "${repo}/backups/.lock"
flock -n 8
if run_backup "${repo}"; then
  fail "lock: concurrent run exited 0"
elif [[ -n "$(backup_files "${repo}")" ]] || ! grep -q "already running" "${repo}/out.log"; then
  fail "lock: concurrent run dumped anyway or gave no reason"
else
  pass "a concurrent run is refused"
fi
exec 8>&-

# 8. Retention: old dumps (new and legacy format) are pruned, recent ones kept.
repo="$(new_repo retention)"
mkdir -p "${repo}/backups"
touch -d '10 days ago' "${repo}/backups/youto_20200101T000000Z.dump" \
  "${repo}/backups/youto_20200101T000000Z.dump.sha256" "${repo}/backups/youto_20200101_000000.sql.gz"
touch -d '2 days ago' "${repo}/backups/youto_20200109T000000Z.dump"
if run_backup "${repo}" \
  && [[ ! -e "${repo}/backups/youto_20200101T000000Z.dump" ]] \
  && [[ ! -e "${repo}/backups/youto_20200101T000000Z.dump.sha256" ]] \
  && [[ ! -e "${repo}/backups/youto_20200101_000000.sql.gz" ]] \
  && [[ -e "${repo}/backups/youto_20200109T000000Z.dump" ]]; then
  pass "retention prunes old dumps and keeps recent ones"
else
  fail "retention: $(backup_files "${repo}" | tr '\n' ' ') $(cat "${repo}/out.log")"
fi

if ((failures > 0)); then
  echo "${failures} backup test(s) failed" >&2
  exit 1
fi
echo "all backup tests passed"
