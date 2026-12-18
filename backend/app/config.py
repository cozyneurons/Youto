from __future__ import annotations

import json
from typing import List, Union

from pydantic import field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


# Values that must never sign tokens outside development/test: the old code default
# and the placeholders shipped in the .env.example files / production guide.
INSECURE_SECRET_KEYS = frozenset(
    {
        "changeme-in-production-use-a-long-random-string",
        "your-super-secret-key-change-in-production-min-32-chars",
        "change-me-to-a-long-random-secret-key-min-32-chars",
        "GENERATE_A_RANDOM_64_CHAR_HEX_STRING",
    }
)
MIN_SECRET_KEY_LENGTH = 32
RELAXED_ENVIRONMENTS = frozenset({"development", "test"})


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # "production" (default) enforces secret checks; "development"/"test" relax them.
    APP_ENV: str = "production"
    DATABASE_URL: str = "postgresql://postgres:postgres@localhost:5432/youto"
    REDIS_URL: str = "redis://localhost:6379"
    SECRET_KEY: str = "changeme-in-production-use-a-long-random-string"
    # Shared secret for /api/cron/* callers (X-Cron-Secret header). Empty disables cron.
    CRON_SECRET: str = ""
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60
    REFRESH_TOKEN_EXPIRE_DAYS: int = 30
    YOUTUBE_API_KEY: str = ""
    # Transcript APIs (free tiers): SerpApi first, Supadata as the backup. YouTube
    # blocks caption requests from servers, so transcripts come only from these.
    SERPAPI_API_KEY: str = ""
    SUPADATA_API_KEY: str = ""
    GEMINI_API_KEY: str = ""
    # Gemini-only fallback list for callers that don't name a feature (comma-separated
    # or JSON list in env).
    GEMINI_MODELS: Union[List[str], str] = [
        "gemini-3.5-flash-lite",
        "gemini-3.8-flash",
        "gemini-4-hydrogen",
    ]
    # One model chain per AI feature, tried in order until one answers. Entries are
    # "gemini:<model>" or "groq:<model>" (a bare name means Gemini). Every model has its
    # own free-tier quota, so spreading features across models adds up. See
    # docs/architecture/AI_MODELS.md for the free limits behind these defaults.
    AI_SUMMARY_MODELS: Union[List[str], str] = [
        "gemini:gemini-3.5-flash-lite",
        "gemini:gemini-3.8-flash",
        "gemini:gemini-4-hydrogen",
    ]
    AI_QUIZ_MODELS: Union[List[str], str] = [
        "gemini:gemini-3.5-flash-lite",
        "gemini:gemini-3.8-flash",
        "gemini:gemini-4-hydrogen",
    ]
    AI_RECOMMENDATION_MODELS: Union[List[str], str] = [
        "groq:openai/gpt-oss-120b",
        "gemini:gemma-4-31b-it",
        "gemini:gemini-3.5-flash-lite",
    ]
    AI_PHASES_MODELS: Union[List[str], str] = [
        "groq:openai/gpt-oss-20b",
        "groq:openai/gpt-oss-120b",
        "gemini:gemini-3.5-flash-lite",
    ]
    # The AI tutor sends up to ~10k tokens of transcript per question, too much for Groq's
    # free 8K tokens a minute. Gemma 4 has the biggest free daily pool (and 256K context),
    # which keeps busy tutor use from eating the summary and quiz models' quota.
    AI_TUTOR_MODELS: Union[List[str], str] = [
        "gemini:gemma-4-31b-it",
        "gemini:gemini-3.5-flash-lite",
        "gemini:gemini-4-hydrogen",
    ]
    GROQ_API_KEY: str = ""
    GOOGLE_CLIENT_ID: str = ""
    # Extra origins allowed by pattern: this project's Vercel preview deployments only.
    # Empty disables pattern matching.
    CORS_ORIGIN_REGEX: str = r"^https://youto-[a-z0-9-]+-cozyneurons-projects\.vercel\.app$"
    ALLOWED_ORIGINS: Union[List[str], str] = [
        "https://youto.app",
        "https://www.youto.app",
        "http://localhost:5173",
        "http://localhost:3000",
    ]
    SMTP_HOST: str = ""
    SMTP_PORT: int = 587
    SMTP_USERNAME: str = ""
    SMTP_PASSWORD: str = ""
    SMTP_FROM_EMAIL: str = "noreply@youto.app"
    # Public web app URL, used for links in emails (verify email, reset password).
    FRONTEND_URL: str = "http://localhost:5173"
    # Guest demo accounts: global cap on new guests per UTC day (needs Redis; fails
    # closed), hours until a guest and its data are deleted, and the playlist size cap
    # for guest imports (each imported video may cost a Gemini call).
    GUEST_DAILY_CAP: int = 50
    GUEST_TTL_HOURS: int = 24
    GUEST_MAX_PLAYLIST_VIDEOS: int = 15
    # Seconds between videos when imports and the retry cron fetch video metadata, so
    # YouTube sees a trickle rather than a burst from the server.
    VIDEO_METADATA_DELAY_SECONDS: float = 2.0

    @field_validator("DATABASE_URL", mode="before")
    @classmethod
    def normalize_database_url(cls, value: str) -> str:
        if isinstance(value, str) and value.startswith("postgres://"):
            return value.replace("postgres://", "postgresql://", 1)
        return value

    @field_validator(
        "ALLOWED_ORIGINS",
        "GEMINI_MODELS",
        "AI_SUMMARY_MODELS",
        "AI_QUIZ_MODELS",
        "AI_RECOMMENDATION_MODELS",
        "AI_PHASES_MODELS",
        "AI_TUTOR_MODELS",
        mode="before",
    )
    @classmethod
    def parse_allowed_origins(cls, value: object) -> List[str]:
        if isinstance(value, str):
            raw = value.strip()
            if not raw:
                return []
            try:
                parsed = json.loads(raw)
                if isinstance(parsed, list):
                    return [str(item) for item in parsed]
                return [str(parsed)]
            except Exception:
                if "," in raw:
                    return [item.strip() for item in raw.split(",") if item.strip()]
                return [raw]
        if isinstance(value, list):
            return [str(item) for item in value]
        return []

    @model_validator(mode="after")
    def enforce_secrets_outside_dev(self) -> "Settings":
        if self.APP_ENV.lower() in RELAXED_ENVIRONMENTS:
            return self
        if self.SECRET_KEY in INSECURE_SECRET_KEYS:
            raise ValueError(
                "SECRET_KEY is a known default/placeholder. Generate one with "
                '`python -c "import secrets; print(secrets.token_hex(32))"`, '
                "or set APP_ENV=development for local work."
            )
        if len(self.SECRET_KEY) < MIN_SECRET_KEY_LENGTH:
            raise ValueError(
                f"SECRET_KEY must be at least {MIN_SECRET_KEY_LENGTH} characters outside "
                "development/test."
            )
        if self.CRON_SECRET and self.CRON_SECRET == self.SECRET_KEY:
            raise ValueError("CRON_SECRET must differ from SECRET_KEY.")
        return self


settings = Settings()
