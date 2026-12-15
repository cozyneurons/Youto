import hmac

from fastapi import Header, HTTPException

from app.config import settings


def require_cron_secret(x_cron_secret: str | None = Header(default=None)) -> None:
    """Authorize /api/cron/* callers with the dedicated ``CRON_SECRET``.

    The secret travels in the ``X-Cron-Secret`` header so it never lands in
    proxy or access logs, and it is separate from the JWT signing key. When
    ``CRON_SECRET`` is unset the endpoints are disabled rather than open.
    """
    expected = settings.CRON_SECRET
    if not expected:
        raise HTTPException(status_code=503, detail="Cron endpoints are not configured")
    if not x_cron_secret or not hmac.compare_digest(
        x_cron_secret.encode("utf-8"), expected.encode("utf-8")
    ):
        raise HTTPException(status_code=403, detail="Invalid cron secret")
