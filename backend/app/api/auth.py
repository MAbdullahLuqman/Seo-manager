import secrets
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.config import settings
from app.db.session import get_db
from app.models import User
from app.services.google_oauth import (
    build_google_auth_url,
    create_session_for_google_account,
    exchange_code_for_tokens,
    fetch_google_profile,
    upsert_google_account,
)

router = APIRouter(prefix="/api/auth", tags=["auth"])

OAUTH_STATE_COOKIE = "seo_google_oauth_state"
SESSION_COOKIE = "seo_session"


def cookie_settings() -> dict[str, object]:
    secure = settings.frontend_base_url.startswith("https://")
    return {
        "httponly": True,
        "secure": secure,
        "samesite": "none" if secure else "lax",
    }


def google_oauth_login_redirect() -> RedirectResponse:
    state = secrets.token_urlsafe(32)
    response = RedirectResponse(build_google_auth_url(state), status_code=status.HTTP_302_FOUND)
    response.set_cookie(
        OAUTH_STATE_COOKIE,
        state,
        max_age=600,
        **cookie_settings(),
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
        SESSION_COOKIE,
        session_jwt,
        max_age=settings.session_jwt_ttl_minutes * 60,
        **cookie_settings(),
    )
    cookie_options = cookie_settings()
    response.delete_cookie(
        OAUTH_STATE_COOKIE,
        secure=bool(cookie_options["secure"]),
        samesite=cookie_options["samesite"],
    )
    return response


@router.get("/me")
def read_current_user(current_user: Annotated[User, Depends(get_current_user)]) -> dict[str, str]:
    return {
        "id": current_user.id,
        "email": current_user.email,
        "name": current_user.name or "",
        "organization_id": current_user.organization_id,
        "role": current_user.role.value,
    }


def logout_response() -> RedirectResponse:
    response = RedirectResponse(settings.frontend_base_url, status_code=status.HTTP_302_FOUND)
    cookie_options = cookie_settings()
    response.delete_cookie(
        SESSION_COOKIE,
        secure=bool(cookie_options["secure"]),
        samesite=cookie_options["samesite"],
    )
    return response


@router.get("/logout", include_in_schema=False)
def logout_get() -> RedirectResponse:
    return logout_response()


@router.post("/logout")
def logout_post() -> RedirectResponse:
    return logout_response()
