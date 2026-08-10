from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import SignupEvent, User

SECRET_WORDS = ("token", "secret", "password", "cookie", "authorization", "credential", "key")


def safe_metadata(metadata: dict[str, Any] | None) -> dict[str, Any]:
    clean: dict[str, Any] = {}
    for key, value in (metadata or {}).items():
        lowered = key.lower()
        if any(word in lowered for word in SECRET_WORDS):
            continue
        if isinstance(value, str):
            clean[key] = value[:500]
        elif isinstance(value, (int, float, bool)) or value is None:
            clean[key] = value
    return clean


def log_event(
    db: Session,
    user: User | None,
    event_name: str,
    metadata: dict[str, Any] | None = None,
    project_id: str | None = None,
    idempotency_key: str | None = None,
) -> SignupEvent:
    if idempotency_key:
        existing = db.scalar(
            select(SignupEvent).where(SignupEvent.idempotency_key == idempotency_key)
        )
        if existing is not None:
            return existing

    event = SignupEvent(
        user_id=user.id if user else None,
        organization_id=user.organization_id if user else None,
        project_id=project_id,
        event_name=event_name,
        metadata_json=safe_metadata(metadata),
        idempotency_key=idempotency_key,
    )
    db.add(event)
    return event
