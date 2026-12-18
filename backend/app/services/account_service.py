"""Email/password accounts: signup with email verification, login, password reset, Google.

Google sign-in logs into any existing account with the same email, so a password
account only becomes usable once its owner proves they control the inbox. Until then,
a Google sign-in for that email takes the account over and discards the password
someone else may have set (pre-account takeover).

Responses for "send me an email" endpoints never reveal whether an account exists.
"""

import secrets
from urllib.parse import quote

from fastapi import BackgroundTasks, HTTPException
from sqlalchemy.orm import Session

from app.config import settings
from app.models.user import User
from app.models.user_stats import UserStats
from app.schemas.user import TokenResponse, UserResponse
from app.services.auth_service import (
    EMAIL_VERIFY_TOKEN_TYPE,
    PASSWORD_RESET_TOKEN_TYPE,
    create_access_token,
    create_email_verify_token,
    create_password_reset_token,
    create_session_refresh_token,
    hash_password,
    password_fingerprint_matches,
    refresh_token_matches_password,
    verify_account_link_token,
    verify_login_password,
)
from app.services.email_service import (
    send_account_exists_email,
    send_password_reset_email,
    send_verification_email,
    send_welcome_email,
)
from app.services import redis_service
from app.services.google_oauth_service import GoogleProfile

SIGNUP_MESSAGE = "Check your email to verify your account."
RESEND_VERIFICATION_MESSAGE = "If that account still needs verifying, we've sent a new link."
FORGOT_PASSWORD_MESSAGE = "If an account exists for that email, we've sent a password reset link."

INVALID_TOKEN_DETAIL = {"code": "invalid_token", "message": "This link is invalid or has expired."}
ALREADY_VERIFIED_DETAIL = {
    "code": "already_verified",
    "message": "This email is already verified. Please log in.",
}
EMAIL_NOT_VERIFIED_DETAIL = {
    "code": "email_not_verified",
    "message": "Please verify your email first. We can resend the link.",
}


def issue_tokens(user: User) -> TokenResponse:
    """Access + refresh tokens for ``user`` (a login)."""
    return TokenResponse(
        access_token=create_access_token({"sub": str(user.id)}),
        refresh_token=create_session_refresh_token(user.id, user.password_hash),
        user=UserResponse.model_validate(user),
    )


def random_password_hash() -> str:
    """Hash of a secret nobody knows: the account can't be logged into with a password."""
    return hash_password(secrets.token_urlsafe(32))


def create_user_with_stats(db: Session, user: User) -> User:
    """Insert ``user`` with its UserStats row and commit."""
    db.add(user)
    db.flush()  # populate user.id before creating stats
    db.add(UserStats(user_id=user.id))
    db.commit()
    db.refresh(user)
    return user


def _frontend_link(path: str, token: str | None = None) -> str:
    link = f"{settings.FRONTEND_URL.rstrip('/')}{path}"
    if token is not None:
        link += f"?token={quote(token, safe='')}"
    return link


def _queue_verification_email(background_tasks: BackgroundTasks, user: User) -> None:
    token = create_email_verify_token(user.id, user.password_hash)
    background_tasks.add_task(
        send_verification_email,
        user.email,
        user.name or "",
        _frontend_link("/verify-email", token),
    )


def _find_user(db: Session, email: str) -> User | None:
    return db.query(User).filter(User.email == email).first()


def signup(
    db: Session,
    background_tasks: BackgroundTasks,
    email: str,
    password: str,
    name: str | None,
) -> None:
    """Start a password signup. Every branch looks the same to the caller (no enumeration)."""
    # Hash first on every branch so response time doesn't reveal whether the email exists.
    password_hash = hash_password(password)
    user = _find_user(db, email)

    if user is None:
        user = create_user_with_stats(
            db,
            User(
                email=email,
                password_hash=password_hash,
                name=name or email.split("@")[0],
                email_verified=False,
            ),
        )
        _queue_verification_email(background_tasks, user)
        return

    if user.is_guest:
        return  # guest addresses can't receive mail; nothing to do

    if not user.email_verified:
        # Nobody has proven they own this inbox yet: the latest signup wins. The new
        # hash also invalidates verification links sent for the previous password.
        user.password_hash = password_hash
        if name:
            user.name = name
        db.commit()
        db.refresh(user)
        _queue_verification_email(background_tasks, user)
        return

    background_tasks.add_task(send_account_exists_email, user.email, _frontend_link("/login"))


def authenticate(db: Session, email: str, password: str) -> User:
    """Check a password login; raises 401 (bad credentials) or 403 (email not verified)."""
    user = _find_user(db, email)
    # Always run one bcrypt check, whether or not the account exists (SEC-8).
    password_ok = verify_login_password(password, user.password_hash if user else None)
    if not user or not password_ok or user.is_guest:
        raise HTTPException(status_code=401, detail="Invalid email or password")
    if not user.email_verified:
        raise HTTPException(status_code=403, detail=EMAIL_NOT_VERIFIED_DETAIL)
    return user


def _user_from_link_token(db: Session, token: str, token_type: str) -> User:
    parsed = verify_account_link_token(token, token_type)
    if parsed is None:
        raise HTTPException(status_code=400, detail=INVALID_TOKEN_DETAIL)
    user_id, pwh = parsed
    user = db.get(User, user_id)
    if user is None or user.is_guest or not password_fingerprint_matches(user.password_hash, pwh):
        raise HTTPException(status_code=400, detail=INVALID_TOKEN_DETAIL)
    return user


def verify_email(db: Session, background_tasks: BackgroundTasks, token: str) -> User:
    """Mark the token's user verified and return them to be logged in.

    The link logs its holder in, so it works once: after the email is verified it is
    refused, and a leaked or forwarded link can't be replayed as a login for 24 hours.
    """
    user = _user_from_link_token(db, token, EMAIL_VERIFY_TOKEN_TYPE)
    if user.email_verified:
        raise HTTPException(status_code=400, detail=ALREADY_VERIFIED_DETAIL)
    user.email_verified = True
    db.commit()
    db.refresh(user)
    background_tasks.add_task(send_welcome_email, user.email, user.name or "")
    return user


def resend_verification(db: Session, background_tasks: BackgroundTasks, email: str) -> None:
    user = _find_user(db, email)
    if user is not None and not user.is_guest and not user.email_verified:
        _queue_verification_email(background_tasks, user)


def forgot_password(db: Session, background_tasks: BackgroundTasks, email: str) -> None:
    # Google-only users may set a password this way: the link proves inbox ownership.
    user = _find_user(db, email)
    if user is None or user.is_guest:
        return
    token = create_password_reset_token(user.id, user.password_hash)
    background_tasks.add_task(
        send_password_reset_email, user.email, _frontend_link("/reset-password", token)
    )


def reset_password(db: Session, token: str, password: str) -> User:
    """Set a new password from a reset link; the changed hash invalidates the link."""
    user = _user_from_link_token(db, token, PASSWORD_RESET_TOKEN_TYPE)
    # Refresh tokens issued before ``pwh`` binding can't be matched to a password, so
    # record the reset first; if Redis is down the reset fails rather than half-works.
    try:
        redis_service.mark_password_reset(user.id, settings.REFRESH_TOKEN_EXPIRE_DAYS)
    except redis_service.RedisUnavailableError:
        raise HTTPException(status_code=503, detail="Service temporarily unavailable")
    user.password_hash = hash_password(password)
    user.email_verified = True  # the link was delivered to this inbox
    db.commit()
    db.refresh(user)
    return user


def refresh_token_allowed(payload: dict, user: User) -> bool:
    """False when the refresh token predates the user's latest password reset.

    Raises ``RedisUnavailableError`` for an unbound (pre-``pwh``) token when the reset
    marker can't be read.
    """
    if not refresh_token_matches_password(payload, user.password_hash):
        return False
    if payload.get("pwh") is None:
        # TODO(2027-01-20): drop once every pre-binding refresh token has expired (30 days).
        return not redis_service.password_reset_marked(user.id)
    return True


def google_sign_in(db: Session, background_tasks: BackgroundTasks, profile: GoogleProfile) -> User:
    """Log in (or sign up) the owner of a Google-verified email."""
    user = _find_user(db, profile.email)
    if user is None:
        user = create_user_with_stats(
            db,
            User(
                email=profile.email,
                password_hash=random_password_hash(),
                name=profile.name or profile.email.split("@")[0],
                avatar_url=profile.picture,
                email_verified=True,
            ),
        )
        background_tasks.add_task(send_welcome_email, user.email, user.name or "")
        return user

    if not user.email_verified:
        # Someone signed up with this email but never verified it, so the password may
        # be an attacker's. Google just proved who owns the inbox: discard that password.
        user.password_hash = random_password_hash()
        user.email_verified = True
        db.commit()
        db.refresh(user)
    return user
