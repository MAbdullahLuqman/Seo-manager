from functools import lru_cache
from typing import Any

import firebase_admin
from fastapi import Header, HTTPException, status
from firebase_admin import auth, credentials, firestore

from app.core.config import settings


@lru_cache
def get_firebase_app() -> firebase_admin.App:
    if firebase_admin._apps:
        return firebase_admin.get_app()

    if settings.firebase_service_account_path:
        cred = credentials.Certificate(settings.firebase_service_account_path)
        return firebase_admin.initialize_app(cred, {"projectId": settings.firebase_project_id})

    return firebase_admin.initialize_app(options={"projectId": settings.firebase_project_id})


@lru_cache
def get_firestore_client() -> firestore.Client:
    return firestore.client(get_firebase_app(), database_id=settings.firestore_database_id)


def get_current_firebase_user(authorization: str | None = Header(default=None)) -> dict[str, Any]:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing Firebase ID token",
        )

    token = authorization.removeprefix("Bearer ").strip()
    try:
        get_firebase_app()
        return auth.verify_id_token(token)
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid Firebase ID token",
        ) from exc
