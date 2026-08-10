from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, verify_same_origin_for_write
from app.db.session import get_db
from app.models import Project, User
from app.services.activity import log_event

router = APIRouter(
    prefix="/api/projects",
    tags=["projects"],
    dependencies=[Depends(verify_same_origin_for_write)],
)


class ProjectCreate(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    domain: str = Field(min_length=1, max_length=255)


def serialize_project(project: Project) -> dict:
    return {
        "id": project.id,
        "name": project.name,
        "domain": project.domain,
        "status": project.status,
        "created_at": project.created_at.isoformat(),
        "updated_at": project.updated_at.isoformat(),
    }


@router.get("")
def list_projects(
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> dict:
    projects = db.scalars(
        select(Project)
        .where(Project.organization_id == current_user.organization_id)
        .order_by(Project.created_at.desc())
    ).all()
    return {"items": [serialize_project(project) for project in projects]}


@router.post("", status_code=status.HTTP_201_CREATED)
def create_project(
    payload: ProjectCreate,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> dict:
    domain = (
        payload.domain.strip().lower().removeprefix("https://").removeprefix("http://").strip("/")
    )
    project = Project(
        organization_id=current_user.organization_id,
        owner_user_id=current_user.id,
        name=payload.name.strip(),
        domain=domain,
    )
    db.add(project)
    try:
        db.flush()
        current_user.project_count += 1
        log_event(db, current_user, "project_created", {"domain": domain}, project_id=project.id)
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A project with this domain already exists.",
        ) from exc
    db.refresh(project)
    return serialize_project(project)
