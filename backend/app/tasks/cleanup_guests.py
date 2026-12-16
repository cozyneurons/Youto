from app.utils.logger import logger


def cleanup_expired_guests() -> int:
    """Delete guest accounts older than GUEST_TTL_HOURS with all their data.

    Returns how many guests were deleted. A failure is logged and reported as 0 so
    the rest of the cron run still happens; the next run retries.
    """
    from app.services import database, guest_service

    db = database.SessionLocal()
    try:
        return guest_service.delete_expired_guests(db)
    except Exception:
        db.rollback()
        logger.exception("Expired guest cleanup failed")
        return 0
    finally:
        db.close()
