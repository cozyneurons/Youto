# Postgres backups

`scripts/backup_postgres.sh` backs up the production database on the EC2 host. The
`Scheduled Jobs` workflow (`.github/workflows/scheduled-jobs.yml`, job `backup`) copies the
current script to `/home/ubuntu/youto/scripts/` and runs it daily at 02:30 UTC. You can also
run it by hand, or from Actions → Scheduled Jobs → Run workflow → `backup`.

## What a run does

1. Takes a lock (`backups/.lock`), so two runs never overlap.
2. Runs `pg_dump -Fc` inside the `postgres` container, using that container's own
   `POSTGRES_USER`/`POSTGRES_DB`. The app's `.env` is never read or sourced.
3. Writes to `backups/youto_<UTC timestamp>.dump.partial` with mode 600 (`umask 077`).
4. Verifies the archive with `pg_restore -l` and checks that it contains the `users` table data.
5. Renames it to `youto_<ts>.dump` and writes `youto_<ts>.dump.sha256`. A failed or unverified
   dump leaves nothing behind and the run exits non-zero, so the workflow goes red.
6. Optional: encrypts the dump with gpg (AES256) and uploads it to an S3-compatible bucket.
7. Only then deletes local dumps older than `BACKUP_RETENTION_DAYS` (default 7), including
   `*.sql.gz` files from the old script.

After the run, the workflow lists the newest files and fails if the root disk is 85% or more full.

## Settings: `/home/ubuntu/youto/.env.backup`

The settings live in their own file, never in the app's `.env`. The backend container loads
`.env`, and bucket credentials must not be inside the app container. The script parses the
file as `KEY=value` lines (only `BACKUP_*` keys) and never executes it. Variables already in the
environment win over the file. The template is `scripts/backup.env.example`. Without the
file, the script makes local backups only, with 7-day retention.

| Key | Meaning |
|---|---|
| `BACKUP_RETENTION_DAYS` | Days to keep local dumps (default 7). |
| `BACKUP_REMOTE_PATH` | `bucket/prefix`. Empty means no off-site copy. |
| `BACKUP_S3_ENDPOINT` | S3 endpoint of the provider (see below). |
| `BACKUP_S3_REGION` | B2: bucket region (e.g. `us-west-004`). R2: `auto`. |
| `BACKUP_S3_PROVIDER` | rclone provider. `Other` works for both. |
| `BACKUP_S3_ACCESS_KEY_ID`, `BACKUP_S3_SECRET_ACCESS_KEY` | Key limited to the one bucket. |
| `BACKUP_GPG_PASSPHRASE_FILE` | File holding the encryption passphrase (mode 600). |

## Optional: encrypted off-site copy (free tier)

Local backups sit on the same disk as the database, so they don't survive losing the
instance. The off-site copy fixes that. It stays off until `BACKUP_REMOTE_PATH` is set.

### 1. Pick a provider and create a bucket

Both offer a free tier of about 10 GB, far more than this database needs. Check the
providers' current terms before you sign up.

- **Backblaze B2** (recommended). Its application keys can be **write-only**, so the server can
  add backups but not read or delete them.
  - Create a private bucket, e.g. `youto-backups`.
  - App Keys → Add a key: access to that bucket only, type **Write Only**.
  - Endpoint: `https://s3.<region>.backblazeb2.com`, as shown on the bucket page.
    `BACKUP_S3_REGION` is the `<region>` part.
- **Cloudflare R2**. No egress fees, but its keys can't be write-only, and activating R2 needs a
  payment method on file even within the free tier.
  - Create a bucket.
  - Manage R2 API tokens → **Object Read & Write**, limited to that bucket.
  - Endpoint: `https://<account-id>.r2.cloudflarestorage.com`. Region: `auto`.

Add a lifecycle rule on the bucket that deletes objects older than 30 to 90 days. The script
never deletes remote files, so the server key needs no delete rights.

### 2. Set it up on the host

```sh
# rclone >= 1.59 is needed; Ubuntu's apt package is older. Use the arm64 .deb on Graviton.
curl -fsSLO https://downloads.rclone.org/rclone-current-linux-amd64.deb
sudo dpkg -i rclone-current-linux-amd64.deb
rclone version && gpg --version | head -1

cd /home/ubuntu/youto
umask 077
openssl rand -base64 48 > .backup-passphrase
# Store this passphrase in your password manager too. Without it the off-site copies
# cannot be decrypted.
# Copy scripts/backup.env.example from the repo (scp, or paste it), then:
nano .env.backup        # set BACKUP_REMOTE_PATH, endpoint, region, keys
chmod 600 .env.backup .backup-passphrase
./scripts/backup_postgres.sh   # should print "Uploading encrypted copy as .../YYYY/MM/..."
```

Check that the object appears in the provider's console under `<prefix>/YYYY/MM/`.

## Restore

Always take a fresh backup before you restore over the live database.

```sh
cd /home/ubuntu/youto
C="docker compose -f docker-compose.prod.yml"

# Optional: check the file is intact.
(cd backups && sha256sum -c youto_<ts>.dump.sha256)

# From an off-site copy: download youto_<ts>.dump.gpg from the bucket console
# (the server key may be write-only), then:
gpg --batch --pinentry-mode loopback --passphrase-file .backup-passphrase \
  --decrypt youto_<ts>.dump.gpg > youto_<ts>.dump

# Stop writes, restore, start again.
$C stop backend
$C exec -T postgres sh -c \
  'pg_restore -U "$POSTGRES_USER" -d "$POSTGRES_DB" --clean --if-exists --no-owner' \
  < backups/youto_<ts>.dump
$C start backend
```

Older `*.sql.gz` files from the previous script are plain SQL:

```sh
gunzip -c backups/youto_YYYYMMDD_HHMMSS.sql.gz \
  | $C exec -T postgres sh -c 'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB"'
```

## Restore drill (do it once, then every few months)

Restore into a throwaway container, so production is not touched:

```sh
docker run --rm -d --name pgdrill -e POSTGRES_PASSWORD=drill postgres:16-alpine
sleep 5
docker exec -i pgdrill pg_restore -U postgres -d postgres --no-owner < backups/youto_<ts>.dump
docker exec pgdrill psql -U postgres -Atc 'select count(*) from users'
docker rm -f pgdrill
```

## Tests

`scripts/tests/test_backup_postgres.sh` runs the script against a stubbed `docker`
(`scripts/tests/fake-docker`) and `rclone` (`scripts/tests/fake-rclone`). It covers a failed
dump, an unverifiable archive, the lock, retention, the settings parser and the encrypted upload.
CI runs it, with ShellCheck, in the `scripts-checks` job of `test.yml`.
