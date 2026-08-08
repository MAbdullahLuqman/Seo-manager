from datetime import UTC, datetime, timedelta

import jwt
from fastapi import HTTPException, status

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
