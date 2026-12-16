"""Packaging guards: the backend image must ship everything the deploy runs.

The deploy runs ``alembic upgrade head`` inside the image, so the migrations, their
config and the app must survive ``.dockerignore``.
"""

import fnmatch
import importlib.util
from pathlib import Path

import pytest
import sqlalchemy as sa
from alembic.operations import Operations
from alembic.runtime.migration import MigrationContext

BACKEND_DIR = Path(__file__).resolve().parent.parent
DOCKERIGNORE = BACKEND_DIR / ".dockerignore"
VERSIONS_DIR = BACKEND_DIR / "alembic" / "versions"

REQUIRED_IN_IMAGE = [
    "alembic.ini",
    "alembic/env.py",
    "alembic/script.py.mako",
    "app/main.py",
    "requirements.txt",
]


def _patterns() -> list[str]:
    lines = DOCKERIGNORE.read_text().splitlines()
    return [ln.strip() for ln in lines if ln.strip() and not ln.strip().startswith("#")]


def _is_excluded(rel_path: str, patterns: list[str]) -> bool:
    """Approximate Docker's matching: a pattern excludes a path or any of its parent dirs."""
    parts = rel_path.split("/")
    candidates = ["/".join(parts[: i + 1]) for i in range(len(parts))]
    excluded = False
    for raw in patterns:
        negate = raw.startswith("!")
        pattern = raw[1:] if negate else raw
        pattern = pattern.lstrip("/").rstrip("/")
        hit = any(
            fnmatch.fnmatchcase(c, pattern) or fnmatch.fnmatchcase(c.split("/")[-1], pattern)
            for c in candidates
        )
        if hit:
            excluded = not negate
    return excluded


def test_matcher_sanity():
    assert _is_excluded("alembic/versions/x.py", ["alembic/versions/"])
    assert _is_excluded("tests/test_a.py", ["tests/"])
    assert _is_excluded("cookies.txt", ["cookies*.txt"])
    assert not _is_excluded("app/main.py", ["tests/"])


@pytest.mark.parametrize("rel_path", REQUIRED_IN_IMAGE)
def test_dockerignore_keeps_runtime_files(rel_path):
    assert (BACKEND_DIR / rel_path).exists(), rel_path
    assert not _is_excluded(rel_path, _patterns()), f".dockerignore excludes {rel_path}"


def test_dockerignore_keeps_every_migration():
    migrations = sorted(p.name for p in VERSIONS_DIR.glob("*.py"))
    assert "0000_baseline_initial_schema.py" in migrations
    patterns = _patterns()
    excluded = [m for m in migrations if _is_excluded(f"alembic/versions/{m}", patterns)]
    assert excluded == [], f".dockerignore excludes migrations: {excluded}"


@pytest.mark.parametrize("rel_path", ["cookies.txt", "cookies/cookies.txt", ".env", "test.db"])
def test_dockerignore_excludes_local_secrets_and_data(rel_path):
    assert _is_excluded(rel_path, _patterns()), f".dockerignore should exclude {rel_path}"


def _load_baseline():
    path = VERSIONS_DIR / "0000_baseline_initial_schema.py"
    spec = importlib.util.spec_from_file_location("baseline_migration", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_baseline_refuses_unstamped_database(tmp_path):
    """A create_all-era DB without an alembic stamp must stop with a clear message."""
    engine = sa.create_engine(f"sqlite:///{tmp_path / 'unstamped.db'}")
    sa.Table("users", sa.MetaData(), sa.Column("id", sa.Integer, primary_key=True)).create(engine)
    baseline = _load_baseline()
    try:
        with engine.begin() as conn:
            with Operations.context(MigrationContext.configure(conn)):
                with pytest.raises(RuntimeError, match="alembic stamp"):
                    baseline.upgrade()
            assert sa.inspect(conn).get_table_names() == ["users"]
    finally:
        engine.dispose()
