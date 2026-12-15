"""Verify a Google OAuth access token and return the signed-in user's profile."""

from dataclasses import dataclass
from typing import Optional

import httpx

from app.config import settings
from app.utils.logger import logger

TOKENINFO_URL = "https://oauth2.googleapis.com/tokeninfo"
USERINFO_URL = "https://www.googleapis.com/oauth2/v3/userinfo"
_TIMEOUT = httpx.Timeout(10.0)


class GoogleAuthError(Exception):
    """The token was rejected; respond 401."""


class GoogleUnavailableError(Exception):
    """Google could not be reached or did not answer cleanly; respond 503."""


@dataclass
class GoogleProfile:
    email: str
    name: Optional[str]
    picture: Optional[str]


def _client() -> httpx.Client:
    return httpx.Client(timeout=_TIMEOUT)


def verify_google_access_token(token: str) -> GoogleProfile:
    """Check the token was issued to our client and return the user's profile.

    Fails closed: unless ``tokeninfo`` answers 200 with our ``aud`` and a verified
    email, the token is refused, so a token minted for another Google client can
    never sign in here.
    """
    try:
        with _client() as client:
            tokeninfo_resp = client.get(TOKENINFO_URL, params={"access_token": token})
            if 400 <= tokeninfo_resp.status_code < 500:
                raise GoogleAuthError("Invalid Google access token")
            if tokeninfo_resp.status_code != 200:
                logger.warning("Google tokeninfo returned HTTP %s", tokeninfo_resp.status_code)
                raise GoogleUnavailableError("Google token verification unavailable")

            tokeninfo = tokeninfo_resp.json()
            if tokeninfo.get("aud") != settings.GOOGLE_CLIENT_ID:
                raise GoogleAuthError("Token audience mismatch")
            if str(tokeninfo.get("email_verified", "")).lower() != "true":
                raise GoogleAuthError("Email not verified")
            verified_email = tokeninfo.get("email")
            if not verified_email:
                raise GoogleAuthError("Google token missing email")

            userinfo_resp = client.get(USERINFO_URL, headers={"Authorization": f"Bearer {token}"})
    except httpx.HTTPError as exc:
        logger.warning("Network error verifying Google token: %s", exc)
        raise GoogleUnavailableError("Failed to reach Google verification server") from exc
    except ValueError as exc:  # malformed JSON from Google
        logger.warning("Malformed tokeninfo response from Google: %s", exc)
        raise GoogleUnavailableError("Google token verification unavailable") from exc

    if userinfo_resp.status_code != 200:
        raise GoogleAuthError("Failed to fetch user profile")
    try:
        user_info = userinfo_resp.json()
    except ValueError as exc:
        raise GoogleUnavailableError("Google profile response was malformed") from exc

    # The profile must belong to the same account tokeninfo vouched for.
    if user_info.get("email") != verified_email:
        raise GoogleAuthError("Google profile does not match token")

    return GoogleProfile(
        email=verified_email, name=user_info.get("name"), picture=user_info.get("picture")
    )
