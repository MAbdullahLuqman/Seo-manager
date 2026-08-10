from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, verify_same_origin_for_write
from app.db.session import get_db
from app.models import ContentTask, User
from app.schemas.content_task import ContentTaskCreate, ContentTaskRead, ContentTaskUpdate

router = APIRouter(
    prefix="/api/tasks",
    tags=["tasks"],
    dependencies=[Depends(verify_same_origin_for_write)],
)


def serialize_task(task: ContentTask) -> ContentTaskRead:
    return ContentTaskRead(
        id=task.id,
        url=task.url,
        status=task.status.value,
        drop_percentage=float(task.drop_percentage) if task.drop_percentage is not None else None,
        organization_id=task.organization_id,
    )


@router.get("", response_model=list[ContentTaskRead])
def list_tasks(
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> list[ContentTaskRead]:
    tasks = db.scalars(
        select(ContentTask)
        .where(ContentTask.organization_id == current_user.organization_id)
        .order_by(ContentTask.created_at)
    ).all()
    return [serialize_task(task) for task in tasks]


@router.post("", response_model=ContentTaskRead, status_code=status.HTTP_201_CREATED)
def create_task(
    payload: ContentTaskCreate,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> ContentTaskRead:
    task = ContentTask(
        organization_id=current_user.organization_id,
        url=str(payload.url),
        status=payload.status,
        drop_percentage=payload.drop_percentage,
    )
    db.add(task)
    db.commit()
    db.refresh(task)
    return serialize_task(task)


def get_owned_task(db: Session, task_id: str, current_user: User) -> ContentTask:
    task = db.get(ContentTask, task_id)
    if task is None or task.organization_id != current_user.organization_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found")
    return task


@router.put("/{task_id}", response_model=ContentTaskRead)
def update_task(
    task_id: str,
    payload: ContentTaskUpdate,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> ContentTaskRead:
    task = get_owned_task(db, task_id, current_user)
    updates = payload.model_dump(exclude_unset=True)
    for name, value in updates.items():
        setattr(task, name, value)
    db.commit()
    db.refresh(task)
    return serialize_task(task)
