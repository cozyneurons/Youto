from fastapi import APIRouter, BackgroundTasks, Body, Depends, HTTPException

from sqlalchemy.orm import Session

from app.config import settings
from app.services import account_service, guest_service, rate_limit
from app.services.database import get_db
from app.services.google_oauth_service import (
    GoogleAuthError,
    GoogleUnavailableError,
    verify_google_access_token,
)
from app.services.auth_service import (
    create_access_token,
    create_session_refresh_token,
    verify_token,
)
from app.schemas.user import (
    EmailRequest,
    MessageResponse,
    ResetPasswordRequest,
    TokenRequest,
    UserCreate,
    UserLogin,
    UserResponse,
    TokenResponse,
    GoogleOAuthRequest,
    LogoutRequest,
    RefreshRequest,
    RefreshTokenResponse,
)
from app.models.user import User
from app.middleware.auth_middleware import get_current_user
from app.utils.logger import logger

router = APIRouter()


def _email_key(email: str) -> str:
    return email.strip().lower()


@router.post("/signup", response_model=MessageResponse, status_code=202)
def signup(payload: UserCreate, background_tasks: BackgroundTasks, db: Session = Depends(get_db)):
    """Start a password signup; the account works once its email is verified.

    The response is the same whether or not the email is already registered.
    """
    rate_limit.enforce(rate_limit.SIGNUP, _email_key(payload.email))
    account_service.signup(db, background_tasks, payload.email, payload.password, payload.name)
    return MessageResponse(message=account_service.SIGNUP_MESSAGE)


@router.post("/login", response_model=TokenResponse)
def login(payload: UserLogin, db: Session = Depends(get_db)):
    """Authenticate a user and return JWT tokens (403 until the email is verified)."""
    rate_limit.enforce(rate_limit.LOGIN, _email_key(payload.email))
    user = account_service.authenticate(db, payload.email, payload.password)
    return account_service.issue_tokens(user)


@router.post("/verify-email", response_model=TokenResponse)
def verify_email(
    payload: TokenRequest, background_tasks: BackgroundTasks, db: Session = Depends(get_db)
):
    """Confirm an email from the link we sent, and log the user in."""
    user = account_service.verify_email(db, background_tasks, payload.token)
    return account_service.issue_tokens(user)


@router.post("/resend-verification", response_model=MessageResponse, status_code=202)
def resend_verification(
    payload: EmailRequest, background_tasks: BackgroundTasks, db: Session = Depends(get_db)
):
    """Send a new verification link if the account exists and isn't verified yet."""
    rate_limit.enforce(rate_limit.RESEND_VERIFICATION, _email_key(payload.email))
    account_service.resend_verification(db, background_tasks, payload.email)
    return MessageResponse(message=account_service.RESEND_VERIFICATION_MESSAGE)


@router.post("/forgot-password", response_model=MessageResponse, status_code=202)
def forgot_password(
    payload: EmailRequest, background_tasks: BackgroundTasks, db: Session = Depends(get_db)
):
    """Email a password reset link if the account exists."""
    rate_limit.enforce(rate_limit.FORGOT_PASSWORD, _email_key(payload.email))
    account_service.forgot_password(db, background_tasks, payload.email)
    return MessageResponse(message=account_service.FORGOT_PASSWORD_MESSAGE)


@router.post("/reset-password", response_model=TokenResponse)
def reset_password(payload: ResetPasswordRequest, db: Session = Depends(get_db)):
    """Set a new password from a reset link, and log the user in."""
    user = account_service.reset_password(db, payload.token, payload.password)
    return account_service.issue_tokens(user)


from app.services.redis_service import (
    consume_refresh_token,
    revoke_refresh_token,
    RedisUnavailableError,
)


@router.post("/refresh", response_model=RefreshTokenResponse)
def refresh_token(payload: RefreshRequest, db: Session = Depends(get_db)):
    """Refresh an access token using a valid refresh token (Refresh Token Rotation)."""
    payload_data = verify_token(payload.refresh_token)
    if not payload_data or payload_data.get("type") != "refresh":
        raise HTTPException(status_code=401, detail="Invalid or expired refresh token")

    jti = payload_data.get("jti")
    if not jti:
        # For backwards compatibility with old tokens without a jti, we could allow it or reject it.
        # But for strict security, we reject it.
        raise HTTPException(status_code=401, detail="Invalid refresh token structure")

    user_id = payload_data.get("sub")
    if not isinstance(user_id, str) or not user_id.isdigit():
        raise HTTPException(status_code=401, detail="Invalid token subject")

    user = db.query(User).filter(User.id == int(user_id)).first()
    if not user:
        raise HTTPException(status_code=401, detail="User no longer exists")

    # Issued before the latest password reset: that ended the session.
    try:
        allowed = account_service.refresh_token_allowed(payload_data, user)
    except RedisUnavailableError:
        raise HTTPException(status_code=503, detail="Service unavailable for token validation")
    if not allowed:
        raise HTTPException(status_code=401, detail="Invalid or expired refresh token")

    # Atomically consume the old refresh token (rotation): only one caller can win.
    try:
        first_use = consume_refresh_token(jti, ttl_days=settings.REFRESH_TOKEN_EXPIRE_DAYS)
    except RedisUnavailableError:
        raise HTTPException(status_code=503, detail="Service unavailable for token validation")
    if not first_use:
        raise HTTPException(
            status_code=401, detail="Refresh token has already been consumed or revoked"
        )

    return RefreshTokenResponse(
        access_token=create_access_token({"sub": str(user.id)}),
        refresh_token=create_session_refresh_token(user.id, user.password_hash),
    )


@router.post("/google-oauth", response_model=TokenResponse)
def google_oauth(
    payload: GoogleOAuthRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
):
    """Google OAuth sign-in/up.

    The frontend uses the implicit grant, so ``payload.id_token`` carries a Google
    access token; it is verified (audience + verified email) before any login.
    """
    if not settings.GOOGLE_CLIENT_ID:
        logger.error("Google OAuth attempted but GOOGLE_CLIENT_ID is not configured")
        raise HTTPException(status_code=503, detail="Google sign-in is not configured")

    try:
        profile = verify_google_access_token(payload.id_token)
    except GoogleAuthError as exc:
        raise HTTPException(status_code=401, detail=str(exc))
    except GoogleUnavailableError:
        raise HTTPException(status_code=503, detail="Google sign-in is temporarily unavailable")

    user = account_service.google_sign_in(db, background_tasks, profile)
    return account_service.issue_tokens(user)


@router.post("/guest", response_model=TokenResponse, status_code=201)
def start_guest(db: Session = Depends(get_db)):
    """Create a guest demo account and log it in (global daily cap)."""
    user = guest_service.create_guest(db)
    return account_service.issue_tokens(user)


@router.post("/logout")
def logout(payload: LogoutRequest | None = Body(default=None)):
    """Revoke the caller's refresh token so it can't mint new access tokens.

    Authorized by possession of the refresh token itself, so logout still works
    after the access token has expired. Access tokens stay valid until they expire
    (``ACCESS_TOKEN_EXPIRE_MINUTES``); the client discards them.
    """
    message = {"message": "Logged out successfully"}
    if payload is None or not payload.refresh_token:
        return message

    token_data = verify_token(payload.refresh_token)
    if not token_data or token_data.get("type") != "refresh" or not token_data.get("jti"):
        # Expired or malformed: nothing usable to revoke.
        return message

    try:
        revoke_refresh_token(token_data["jti"], ttl_days=settings.REFRESH_TOKEN_EXPIRE_DAYS)
    except RedisUnavailableError:
        raise HTTPException(status_code=503, detail="Could not revoke session, please retry")
    return message


@router.get("/me", response_model=UserResponse)
def get_me(current_user: User = Depends(get_current_user)):
    """Return the currently authenticated user."""
    return current_user
