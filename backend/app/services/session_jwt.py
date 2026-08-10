from datetime import UTC, datetime, timedelta

import jwt
from fastapi import HTTPException, status
from jwt import InvalidTokenError

from app.core.config import settings
from app.models import User

JWT_ALGORITHM = "HS256"


def create_session_jwt(user: User) -> str:
    if not settings.session_jwt_secret:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Missing SESSION_JWT_SECRET environment variable.",
        )

    now = datetime.now(UTC)
    expires_at = now + timedelta(minutes=settings.session_jwt_ttl_minutes)
    payload = {
        "sub": user.id,
        "email": user.email,
        "role": user.role.value,
        "organization_id": user.organization_id,
        "iss": settings.session_jwt_issuer,
        "aud": settings.session_jwt_audience,
        "iat": int(now.timestamp()),
        "exp": int(expires_at.timestamp()),
    }
    return jwt.encode(payload, settings.session_jwt_secret, algorithm=JWT_ALGORITHM)


def decode_session_jwt(token: str) -> dict[str, object]:
    if not settings.session_jwt_secret:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Missing SESSION_JWT_SECRET environment variable.",
        )

    try:
        return jwt.decode(
            token,
            settings.session_jwt_secret,
            algorithms=[JWT_ALGORITHM],
            audience=settings.session_jwt_audience,
            issuer=settings.session_jwt_issuer,
        )
    except InvalidTokenError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required.",
        ) from exc
