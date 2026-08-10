from datetime import UTC, datetime
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, verify_same_origin_for_write
from app.db.session import get_db
from app.models import KeywordImport, Opportunity, Project, User
from app.services.activity import log_event
from app.services.keyword_analysis import KeywordImportError, analyze_keyword_csv, content_hash

router = APIRouter(
    prefix="/api/imports",
    tags=["imports"],
    dependencies=[Depends(verify_same_origin_for_write)],
)


class KeywordImportCreate(BaseModel):
    project_id: str | None = None
    original_filename: str = Field(min_length=1, max_length=255)
    content: str = Field(min_length=1)


def serialize_import(keyword_import: KeywordImport) -> dict:
    return {
        "id": keyword_import.id,
        "project_id": keyword_import.project_id,
        "original_filename": keyword_import.original_filename,
        "valid_rows": keyword_import.valid_rows,
        "rejected_rows": keyword_import.rejected_rows,
        "status": keyword_import.status,
        "error_message": keyword_import.error_message,
        "created_at": keyword_import.created_at.isoformat(),
        "completed_at": keyword_import.completed_at.isoformat()
        if keyword_import.completed_at
        else None,
    }


@router.get("")
def list_imports(
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> dict:
    rows = db.scalars(
        select(KeywordImport)
        .where(KeywordImport.organization_id == current_user.organization_id)
        .order_by(KeywordImport.created_at.desc())
        .limit(100)
    ).all()
    return {"items": [serialize_import(row) for row in rows]}


@router.post("", status_code=status.HTTP_201_CREATED)
def create_import(
    payload: KeywordImportCreate,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> dict:
    project = None
    if payload.project_id:
        project = db.get(Project, payload.project_id)
        if project is None or project.organization_id != current_user.organization_id:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found.")

    digest = content_hash(payload.content)
    existing = db.scalar(
        select(KeywordImport).where(
            KeywordImport.organization_id == current_user.organization_id,
            KeywordImport.content_hash == digest,
        )
    )
    if existing is not None:
        return {
            "import": serialize_import(existing),
            "duplicate": True,
            "opportunity_count": len(existing.opportunities),
        }

    keyword_import = KeywordImport(
        organization_id=current_user.organization_id,
        user_id=current_user.id,
        project_id=project.id if project else None,
        original_filename=payload.original_filename,
        content_hash=digest,
        status="processing",
    )
    db.add(keyword_import)
    db.flush()
    log_event(
        db,
        current_user,
        "keyword_file_imported",
        {"original_filename": payload.original_filename},
        project_id=project.id if project else None,
        idempotency_key=f"keyword_file_imported:{keyword_import.id}",
    )

    try:
        result = analyze_keyword_csv(payload.content)
    except KeywordImportError as exc:
        keyword_import.status = "failed"
        keyword_import.error_message = str(exc)
        keyword_import.completed_at = datetime.now(UTC)
        log_event(
            db,
            current_user,
            "analysis_failed",
            {"reason": str(exc)},
            project_id=project.id if project else None,
            idempotency_key=f"analysis_failed:{keyword_import.id}",
        )
        db.commit()
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    keyword_import.valid_rows = result["valid_rows"]
    keyword_import.rejected_rows = result["rejected_rows"]
    keyword_import.status = "completed"
    keyword_import.completed_at = datetime.now(UTC)
    created = 0
    for item in result["opportunities"]:
        db.add(
            Opportunity(
                organization_id=current_user.organization_id,
                project_id=project.id if project else None,
                keyword_import_id=keyword_import.id,
                **item,
            )
        )
        created += 1
    current_user.imported_dataset_count += 1
    current_user.generated_opportunity_count += created
    log_event(
        db,
        current_user,
        "analysis_completed",
        {"valid_rows": keyword_import.valid_rows, "rejected_rows": keyword_import.rejected_rows},
        project_id=project.id if project else None,
        idempotency_key=f"analysis_completed:{keyword_import.id}",
    )
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail="This import already exists."
        ) from exc
    db.refresh(keyword_import)
    return {
        "import": serialize_import(keyword_import),
        "duplicate": False,
        "opportunity_count": created,
    }
