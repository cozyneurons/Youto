"""Unit tests for Pydantic v2 Settings configuration parsing."""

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
