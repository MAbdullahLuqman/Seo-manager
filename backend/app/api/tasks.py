from datetime import UTC, datetime
from typing import Any

from fastapi import APIRouter, HTTPException, Query, status
from google.cloud.firestore_v1 import FieldFilter

from app.api.deps import get_firestore_client
from app.schemas.content_task import ContentTaskCreate, ContentTaskRead, ContentTaskUpdate

router = APIRouter(prefix="/api/tasks", tags=["tasks"])

TASK_COLLECTION = "content_tasks"
ORG_COLLECTION = "organizations"


def utc_now() -> datetime:
    return datetime.now(UTC)


def serialize_task(task_id: str, data: dict[str, Any]) -> ContentTaskRead:
    return ContentTaskRead(
        id=task_id,
        url=data["url"],
        status=data["status"],
        drop_percentage=data.get("drop_percentage"),
        organization_id=data["organization_id"],
    )


def ensure_organization(organization_id: str) -> None:
    db = get_firestore_client()
    organization_ref = db.collection(ORG_COLLECTION).document(organization_id)
    snapshot = organization_ref.get()
    if snapshot.exists:
        return

    if organization_id != "default":
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Organization not found")

    organization_ref.set(
        {
            "name": "Abdullah SEO Manager",
            "credit_balance": 500,
            "created_at": utc_now(),
            "updated_at": utc_now(),
        }
    )


@router.get("", response_model=list[ContentTaskRead])
def list_tasks(organization_id: str = Query(default="default", min_length=1)) -> list[ContentTaskRead]:
    ensure_organization(organization_id)
    db = get_firestore_client()
    query = (
        db.collection(TASK_COLLECTION)
        .where(filter=FieldFilter("organization_id", "==", organization_id))
        .order_by("created_at")
    )
    return [serialize_task(snapshot.id, snapshot.to_dict() or {}) for snapshot in query.stream()]


@router.post("", response_model=ContentTaskRead, status_code=status.HTTP_201_CREATED)
def create_task(payload: ContentTaskCreate) -> ContentTaskRead:
    ensure_organization(payload.organization_id)
    db = get_firestore_client()
    created_at = utc_now()
    data = {
        **payload.model_dump(mode="json"),
        "created_at": created_at,
        "updated_at": created_at,
    }
    _, task_ref = db.collection(TASK_COLLECTION).add(data)
    return serialize_task(task_ref.id, data)


@router.put("/{task_id}", response_model=ContentTaskRead)
def update_task(task_id: str, payload: ContentTaskUpdate) -> ContentTaskRead:
    db = get_firestore_client()
    task_ref = db.collection(TASK_COLLECTION).document(task_id)
    snapshot = task_ref.get()

    if not snapshot.exists:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found")

    updates = payload.model_dump(exclude_unset=True, mode="json")
    updates["updated_at"] = utc_now()
    task_ref.update(updates)

    updated = task_ref.get()
    return serialize_task(updated.id, updated.to_dict() or {})
