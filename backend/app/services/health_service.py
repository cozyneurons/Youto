"""Readiness check: can we reach the database, and has it been migrated?"""

from sqlalchemy import text
from sqlalchemy.orm import Session

from app.utils.logger import logger


def is_ready(db: Session) -> bool:
    """True when the DB answers and ``alembic_version`` holds a revision.

    Deliberately does not compare the revision with this image's head: after a
    migration, a rollback to an older image must still pass (expand/contract).
    """
    try:
        db.execute(text("SELECT 1"))
        stamped = db.execute(text("SELECT version_num FROM alembic_version LIMIT 1")).first()
    except Exception:
        logger.exception("Readiness check failed")
        db.rollback()
        return False
    if stamped is None:
        logger.error("Readiness check failed: database has no Alembic revision stamp")
        return False
    return True
