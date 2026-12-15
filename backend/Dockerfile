FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    XDG_CACHE_HOME=/tmp/.cache

# Patch the base OS. No compiler or libpq-dev: every pinned requirement ships a
# manylinux wheel (psycopg2-binary bundles libpq).
RUN apt-get update \
    && apt-get upgrade -y --no-install-recommends \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY requirements.txt .
RUN pip install --upgrade "pip>=25.3" "setuptools>=78.1.1" "wheel>=0.46.2" \
    && pip install -r requirements.txt

# Unprivileged runtime user. App files stay root-owned, so the app can't modify them.
# yt-dlp caches under XDG_CACHE_HOME (/tmp/.cache). A mounted cookies.txt must be
# readable and writable by uid 10001 (yt-dlp writes the jar back on exit).
RUN useradd --system --uid 10001 --user-group --create-home --home-dir /home/app \
    --shell /usr/sbin/nologin app

COPY . .

USER 10001:10001

EXPOSE 8000

# Liveness only (/api/health is constant). Readiness (DB, migrations) is checked by the deploy.
HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
    CMD ["python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/api/health', timeout=4)"]

# Production compose overrides this with the same command.
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
