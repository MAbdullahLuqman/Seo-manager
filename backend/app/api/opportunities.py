from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, verify_same_origin_for_write
from app.api.tasks import serialize_task
from app.db.session import get_db
from app.models import ContentTask, ContentTaskStatus, Opportunity, User
from app.services.activity import log_event

router = APIRouter(
    prefix="/api/opportunities",
    tags=["opportunities"],
    dependencies=[Depends(verify_same_origin_for_write)],
)


def serialize_opportunity(opportunity: Opportunity) -> dict:
    return {
        "id": opportunity.id,
        "project_id": opportunity.project_id,
        "keyword_import_id": opportunity.keyword_import_id,
        "task_id": opportunity.task_id,
        "title": opportunity.title,
        "url": opportunity.url,
        "query": opportunity.query,
        "opportunity_type": opportunity.opportunity_type,
        "status": opportunity.status,
        "priority_score": opportunity.priority_score,
        "potential_impact": opportunity.potential_impact,
        "confidence": opportunity.confidence,
        "effort": opportunity.effort,
        "explanation": opportunity.explanation,
        "evidence": opportunity.evidence,
        "created_at": opportunity.created_at.isoformat(),
        "updated_at": opportunity.updated_at.isoformat(),
    }


@router.get("")
def list_opportunities(
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
    status_filter: str | None = None,
    project_id: str | None = None,
) -> dict:
    query = select(Opportunity).where(Opportunity.organization_id == current_user.organization_id)
    if status_filter:
        query = query.where(Opportunity.status == status_filter)
    if project_id:
        query = query.where(Opportunity.project_id == project_id)
    rows = db.scalars(
        query.order_by(Opportunity.priority_score.desc(), Opportunity.created_at.desc()).limit(200)
    ).all()
    return {"items": [serialize_opportunity(row) for row in rows]}


@router.post("/{opportunity_id}/convert-to-task")
def convert_to_task(
    opportunity_id: str,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> dict:
    opportunity = db.get(Opportunity, opportunity_id)
    if opportunity is None or opportunity.organization_id != current_user.organization_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Opportunity not found.")

    if opportunity.task_id:
        task = db.get(ContentTask, opportunity.task_id)
        if task is not None:
            return {"task": serialize_task(task), "duplicate": True}

    task = ContentTask(
        organization_id=current_user.organization_id,
        url=opportunity.url,
        status=ContentTaskStatus.TO_DO,
    )
    db.add(task)
    db.flush()
    opportunity.task_id = task.id
    opportunity.status = "converted"
    log_event(
        db,
        current_user,
        "opportunity_converted_to_task",
        {"opportunity_type": opportunity.opportunity_type},
        project_id=opportunity.project_id,
        idempotency_key=f"opportunity_converted_to_task:{opportunity.id}",
    )
    db.commit()
    db.refresh(task)
    return {"task": serialize_task(task), "duplicate": False}
