"""Unit tests for Pydantic v2 Settings configuration parsing."""

import pytest
from pydantic import ValidationError

from app.config import Settings


def test_settings_normalizes_postgres_scheme():
    cfg = Settings(_env_file=None, DATABASE_URL="postgres://user:pass@host:5432/db")
    assert cfg.DATABASE_URL == "postgresql://user:pass@host:5432/db"


def test_settings_parses_allowed_origins_variants(monkeypatch):
    monkeypatch.setenv("ALLOWED_ORIGINS", '["https://a.app","https://b.app"]')
    cfg_json = Settings(_env_file=None)
    assert cfg_json.ALLOWED_ORIGINS == ["https://a.app", "https://b.app"]

    monkeypatch.setenv("ALLOWED_ORIGINS", "https://a.app, https://b.app")
    cfg_csv = Settings(_env_file=None)
    assert cfg_csv.ALLOWED_ORIGINS == ["https://a.app", "https://b.app"]

    monkeypatch.setenv("ALLOWED_ORIGINS", "https://only.app")
    cfg_single = Settings(_env_file=None)
    assert cfg_single.ALLOWED_ORIGINS == ["https://only.app"]


STRONG_KEY = "a" * 64


@pytest.mark.parametrize(
    "bad_key",
    [
        "changeme-in-production-use-a-long-random-string",
        "your-super-secret-key-change-in-production-min-32-chars",
        "change-me-to-a-long-random-secret-key-min-32-chars",
        "GENERATE_A_RANDOM_64_CHAR_HEX_STRING",
        "too-short",
    ],
)
def test_production_refuses_default_or_short_secret_key(bad_key):
    with pytest.raises(ValidationError, match="SECRET_KEY"):
        Settings(_env_file=None, APP_ENV="production", SECRET_KEY=bad_key)


def test_production_defaults_refuse_to_start(monkeypatch):
    monkeypatch.delenv("APP_ENV", raising=False)
    monkeypatch.delenv("SECRET_KEY", raising=False)
    with pytest.raises(ValidationError, match="SECRET_KEY"):
        Settings(_env_file=None)


def test_production_refuses_cron_secret_equal_to_signing_key():
    with pytest.raises(ValidationError, match="CRON_SECRET"):
        Settings(
            _env_file=None, APP_ENV="production", SECRET_KEY=STRONG_KEY, CRON_SECRET=STRONG_KEY
        )


def test_production_accepts_strong_secret_key():
    cfg = Settings(_env_file=None, APP_ENV="production", SECRET_KEY=STRONG_KEY)
    assert cfg.SECRET_KEY == STRONG_KEY


@pytest.mark.parametrize("env", ["development", "test", "Development"])
def test_dev_and_test_allow_placeholder_secret_key(env):
    cfg = Settings(_env_file=None, APP_ENV=env, SECRET_KEY="short")
    assert cfg.SECRET_KEY == "short"
