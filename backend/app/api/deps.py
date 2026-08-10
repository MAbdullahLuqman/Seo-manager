from typing import Annotated

from fastapi import Cookie, Depends, Header, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.core.config import settings
from app.db.session import get_db
from app.models import User, UserRole
from app.services.session_jwt import decode_session_jwt


def get_current_user(
    db: Annotated[Session, Depends(get_db)],
    seo_session: Annotated[str | None, Cookie()] = None,
) -> User:
    if not seo_session:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required.",
        )

    payload = decode_session_jwt(seo_session)
    user_id = payload.get("sub")
    if not isinstance(user_id, str):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required.",
        )

    user = db.get(User, user_id)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required.",
        )
    return user


def require_admin(current_user: Annotated[User, Depends(get_current_user)]) -> User:
    if current_user.role != UserRole.ADMIN:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Permission denied.")
    return current_user


def verify_same_origin_for_write(
    request: Request,
    origin: Annotated[str | None, Header()] = None,
) -> None:
    if request.method in {"GET", "HEAD", "OPTIONS"}:
        return
    if origin and origin in settings.cors_origins:
        return
    raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Permission denied.")
