import secrets
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session

from app.core.config import settings
from app.db.session import get_db
from app.services.google_oauth import (
    build_google_auth_url,
    create_session_for_google_account,
    exchange_code_for_tokens,
    fetch_google_profile,
    upsert_google_account,
)

router = APIRouter(prefix="/api/auth", tags=["auth"])

OAUTH_STATE_COOKIE = "seo_google_oauth_state"


def google_oauth_login_redirect() -> RedirectResponse:
    state = secrets.token_urlsafe(32)
    response = RedirectResponse(build_google_auth_url(state), status_code=status.HTTP_302_FOUND)
    response.set_cookie(
        OAUTH_STATE_COOKIE,
        state,
        httponly=True,
        secure=settings.frontend_base_url.startswith("https://"),
        samesite="lax",
        max_age=600,
    )
    return response


@router.get("/google/login")
def login_google_oauth() -> RedirectResponse:
    return google_oauth_login_redirect()


@router.get("/google/start", include_in_schema=False)
def start_google_oauth() -> RedirectResponse:
    return google_oauth_login_redirect()


@router.get("/google/callback")
async def google_oauth_callback(
    request: Request,
    db: Annotated[Session, Depends(get_db)],
    code: Annotated[str | None, Query()] = None,
    state: Annotated[str | None, Query()] = None,
    error: Annotated[str | None, Query()] = None,
) -> RedirectResponse:
    if error:
        return RedirectResponse(
            f"{settings.frontend_base_url}/settings?google_oauth=error",
            status_code=status.HTTP_302_FOUND,
        )

    expected_state = request.cookies.get(OAUTH_STATE_COOKIE)
    if not state or not expected_state or not secrets.compare_digest(state, expected_state):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid OAuth state.")

    if not code:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Missing OAuth code.")

    tokens = await exchange_code_for_tokens(code)
    profile = await fetch_google_profile(tokens["access_token"])
    google_account = upsert_google_account(db, profile, tokens)
    session_jwt = create_session_for_google_account(google_account)

    response = RedirectResponse(
        f"{settings.frontend_base_url}/settings?google_oauth=connected&account={google_account.id}",
        status_code=status.HTTP_302_FOUND,
    )
    response.set_cookie(
        "seo_session",
        session_jwt,
        httponly=True,
        secure=settings.frontend_base_url.startswith("https://"),
        samesite="lax",
        max_age=settings.session_jwt_ttl_minutes * 60,
    )
    response.delete_cookie(OAUTH_STATE_COOKIE)
    return response
