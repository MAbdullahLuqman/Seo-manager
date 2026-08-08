from datetime import UTC, datetime, timedelta
from typing import Any
from urllib.parse import urlencode

import httpx
from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models import GoogleAccount, Organization, User
from app.services.session_jwt import create_session_jwt
from app.services.token_crypto import encrypt_token

GOOGLE_AUTH_URL = "https://accounts.google.com/o/oauth2/v2/auth"
GOOGLE_TOKEN_URL = "https://oauth2.googleapis.com/token"
GOOGLE_USERINFO_URL = "https://openidconnect.googleapis.com/v1/userinfo"
GOOGLE_SCOPES = (
    "openid",
    "email",
    "profile",
    "https://www.googleapis.com/auth/webmasters.readonly",
    "https://www.googleapis.com/auth/analytics.readonly",
)


def require_google_oauth_settings() -> None:
    missing = [
        name
        for name, value in (
            ("GOOGLE_CLIENT_ID", settings.google_client_id),
            ("GOOGLE_CLIENT_SECRET", settings.google_client_secret),
            ("GOOGLE_TOKEN_ENCRYPTION_KEY", settings.google_token_encryption_key),
            ("SESSION_JWT_SECRET", settings.session_jwt_secret),
        )
        if not value
    ]
    if missing:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Missing required OAuth settings: {', '.join(missing)}",
        )


def build_google_auth_url(state: str) -> str:
    require_google_oauth_settings()
    params = {
        "client_id": settings.google_client_id,
        "redirect_uri": settings.google_oauth_redirect_uri,
        "response_type": "code",
        "scope": " ".join(GOOGLE_SCOPES),
        "access_type": "offline",
        "prompt": "consent",
        "include_granted_scopes": "true",
        "state": state,
    }
    return f"{GOOGLE_AUTH_URL}?{urlencode(params)}"


async def exchange_code_for_tokens(code: str) -> dict[str, Any]:
    require_google_oauth_settings()
    async with httpx.AsyncClient(timeout=30) as client:
        response = await client.post(
            GOOGLE_TOKEN_URL,
            data={
                "code": code,
                "client_id": settings.google_client_id,
                "client_secret": settings.google_client_secret,
                "redirect_uri": settings.google_oauth_redirect_uri,
                "grant_type": "authorization_code",
            },
        )

    if response.status_code >= 400:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Google OAuth token exchange failed.",
        )

    return response.json()


async def fetch_google_profile(access_token: str) -> dict[str, Any]:
    async with httpx.AsyncClient(timeout=30) as client:
        response = await client.get(
            GOOGLE_USERINFO_URL,
            headers={"authorization": f"Bearer {access_token}"},
        )

    if response.status_code >= 400:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unable to fetch Google user profile.",
        )

    return response.json()


def upsert_google_account(
    db: Session,
    profile: dict[str, Any],
    tokens: dict[str, Any],
) -> GoogleAccount:
    email = profile.get("email")
    if not isinstance(email, str) or not email:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Google profile did not include an email address.",
        )

    user = db.scalar(select(User).where(User.email == email))
    if user is None:
        organization = Organization(name=f"{email} Organization")
        user = User(
            email=email,
            name=profile.get("name"),
            avatar_url=profile.get("picture"),
            organization=organization,
        )
        db.add(user)
        db.flush()
    else:
        user.name = profile.get("name") or user.name
        user.avatar_url = profile.get("picture") or user.avatar_url

    google_account = db.scalar(
        select(GoogleAccount).where(
            GoogleAccount.user_id == user.id,
            GoogleAccount.organization_id == user.organization_id,
        )
    )
    if google_account is None:
        google_account = GoogleAccount(user_id=user.id, organization_id=user.organization_id)
        db.add(google_account)

    access_token = tokens.get("access_token")
    if not isinstance(access_token, str) or not access_token:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Google did not return an access token.",
        )

    refresh_token = tokens.get("refresh_token")
    expires_in = tokens.get("expires_in")
    google_account.access_token = encrypt_token(access_token) or ""
    if isinstance(refresh_token, str) and refresh_token:
        google_account.refresh_token = encrypt_token(refresh_token)
    if isinstance(expires_in, int):
        google_account.token_expiry = datetime.now(UTC) + timedelta(seconds=expires_in)

    db.commit()
    db.refresh(google_account)
    return google_account


def create_session_for_google_account(google_account: GoogleAccount) -> str:
    return create_session_jwt(google_account.user)
