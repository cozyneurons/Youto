"""Liveness (/api/health) and readiness (/api/ready) probes."""

from sqlalchemy import text

from tests.conftest import engine


def _alembic_version(rows):
    with engine.begin() as conn:
        conn.execute(text("DROP TABLE IF EXISTS alembic_version"))
        conn.execute(text("CREATE TABLE alembic_version (version_num VARCHAR(32) NOT NULL)"))
        for rev in rows:
            conn.execute(text("INSERT INTO alembic_version VALUES (:r)"), {"r": rev})


def _drop_alembic_version():
    with engine.begin() as conn:
        conn.execute(text("DROP TABLE IF EXISTS alembic_version"))


def test_health_is_constant(client):
    assert client.get("/api/health").json() == {"status": "ok"}


def test_ready_when_db_is_stamped(client):
    _alembic_version(["b7e2c4a91f30"])
    try:
        resp = client.get("/api/ready")
        assert resp.status_code == 200
        assert resp.json() == {"status": "ready"}
        assert client.head("/api/ready").status_code == 200
    finally:
        _drop_alembic_version()


def test_ready_accepts_unknown_revision(client):
    # A rollback to an older image after a migration must still pass.
    _alembic_version(["ffffffffffff"])
    try:
        assert client.get("/api/ready").status_code == 200
    finally:
        _drop_alembic_version()


def test_not_ready_when_stamp_table_is_empty(client):
    _alembic_version([])
    try:
        resp = client.get("/api/ready")
        assert resp.status_code == 503
        assert resp.json()["detail"] == "Service not ready"
    finally:
        _drop_alembic_version()


def test_not_ready_when_db_is_unstamped(client):
    _drop_alembic_version()
    resp = client.get("/api/ready")
    assert resp.status_code == 503
    assert resp.json()["detail"] == "Service not ready"


def test_not_ready_when_db_unreachable_hides_error(client, monkeypatch):
    from sqlalchemy.orm import Session

    def boom(self, *args, **kwargs):
        raise RuntimeError("password authentication failed for secret-host")

    monkeypatch.setattr(Session, "execute", boom)
    resp = client.get("/api/ready")
    assert resp.status_code == 503
    assert "secret" not in resp.text
    assert "password" not in resp.text
