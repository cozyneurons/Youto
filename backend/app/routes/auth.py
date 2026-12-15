import uuid

from fastapi import APIRouter, BackgroundTasks, Body, Depends, HTTPException

from sqlalchemy.orm import Session

from app.config import settings
from app.services import rate_limit
from app.services.database import get_db
from app.services.google_oauth_service import (
    GoogleAuthError,
    GoogleUnavailableError,
    verify_google_access_token,
)
from app.services.auth_service import (
    hash_password,
    verify_login_password,
    create_access_token,
    create_refresh_token,
    verify_token,
)
from app.services.email_service import send_welcome_email
from app.schemas.user import (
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
from app.models.user_stats import UserStats
from app.middleware.auth_middleware import get_current_user
from app.utils.logger import logger

router = APIRouter()


@router.post("/signup", response_model=TokenResponse)
def signup(payload: UserCreate, background_tasks: BackgroundTasks, db: Session = Depends(get_db)):
    """Create a new user account and return JWT tokens."""
    rate_limit.enforce(rate_limit.SIGNUP, payload.email.strip().lower())
    if db.query(User).filter(User.email == payload.email).first():
        raise HTTPException(status_code=400, detail="Email already registered")

    user = User(
        email=payload.email,
        password_hash=hash_password(payload.password),
        name=payload.name or payload.email.split("@")[0],
    )
    db.add(user)
    db.flush()  # populate user.id before creating stats

    db.add(UserStats(user_id=user.id))
    db.commit()
    db.refresh(user)

    background_tasks.add_task(send_welcome_email, user.email, user.name or "")

    return TokenResponse(
        access_token=create_access_token({"sub": str(user.id)}),
        refresh_token=create_refresh_token({"sub": str(user.id)}),
        user=UserResponse.model_validate(user),
    )


@router.post("/login", response_model=TokenResponse)
def login(payload: UserLogin, db: Session = Depends(get_db)):
    """Authenticate a user and return JWT tokens."""
    rate_limit.enforce(rate_limit.LOGIN, payload.email.strip().lower())
    user = db.query(User).filter(User.email == payload.email).first()
    # Always run one bcrypt check, whether or not the account exists (SEC-8).
    password_ok = verify_login_password(payload.password, user.password_hash if user else None)
    if not user or not password_ok:
        raise HTTPException(status_code=401, detail="Invalid email or password")

    return TokenResponse(
        access_token=create_access_token({"sub": str(user.id)}),
        refresh_token=create_refresh_token({"sub": str(user.id)}),
        user=UserResponse.model_validate(user),
    )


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
        refresh_token=create_refresh_token({"sub": str(user.id)}),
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

    user = db.query(User).filter(User.email == profile.email).first()
    if not user:
        # Auto-signup
        user = User(
            email=profile.email,
            password_hash=hash_password(str(uuid.uuid4())),
            name=profile.name or profile.email.split("@")[0],
            avatar_url=profile.picture,
        )
        db.add(user)
        db.flush()
        db.add(UserStats(user_id=user.id))
        db.commit()
        db.refresh(user)
        background_tasks.add_task(send_welcome_email, user.email, user.name or "")

    return TokenResponse(
        access_token=create_access_token({"sub": str(user.id)}),
        refresh_token=create_refresh_token({"sub": str(user.id)}),
        user=UserResponse.model_validate(user),
    )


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
