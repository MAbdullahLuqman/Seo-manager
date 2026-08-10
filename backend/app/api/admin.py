from datetime import UTC, datetime, timedelta
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.api.deps import require_admin
from app.db.session import get_db
from app.models import (
    ContentTask,
    ContentTaskStatus,
    KeywordImport,
    Opportunity,
    Project,
    SignupEvent,
    User,
)
from app.services.activity import log_event

router = APIRouter(prefix="/api/admin", tags=["admin"])

SORT_COLUMNS = {
    "created_at": User.created_at,
    "last_login_at": User.last_login_at,
    "last_active_at": User.last_active_at,
    "email": User.email,
}


def safe_user(user: User) -> dict:
    return {
        "id": user.id,
        "name": user.name,
        "email": user.email,
        "company_name": user.company_name,
        "role": user.role.value,
        "plan": user.plan,
        "account_status": user.account_status,
        "auth_provider": user.auth_provider,
        "signup_source": user.signup_source,
        "created_at": _iso(user.created_at),
        "email_verified_at": _iso(user.email_verified_at),
        "last_login_at": _iso(user.last_login_at),
        "last_active_at": _iso(user.last_active_at),
        "onboarding_completed": user.onboarding_completed,
        "onboarding_completed_at": _iso(user.onboarding_completed_at),
        "project_count": user.project_count,
        "imported_dataset_count": user.imported_dataset_count,
        "generated_opportunity_count": user.generated_opportunity_count,
        "completed_task_count": user.completed_task_count,
    }


def _iso(value: datetime | None) -> str | None:
    return value.isoformat() if value else None


def _audit(db: Session, admin: User, page: str) -> None:
    log_event(db, admin, "admin_page_viewed", {"page": page})
    db.commit()


@router.get("/summary")
def admin_summary(
    db: Annotated[Session, Depends(get_db)],
    admin: Annotated[User, Depends(require_admin)],
) -> dict:
    now = datetime.now(UTC)
    today = now.replace(hour=0, minute=0, second=0, microsecond=0)
    _audit(db, admin, "/admin")
    return {
        "total_registered_users": db.scalar(select(func.count(User.id))) or 0,
        "new_signups_today": _count_users_since(db, today),
        "new_signups_7_days": _count_users_since(db, now - timedelta(days=7)),
        "new_signups_30_days": _count_users_since(db, now - timedelta(days=30)),
        "verified_users": db.scalar(
            select(func.count(User.id)).where(User.email_verified_at.is_not(None))
        )
        or 0,
        "users_completed_onboarding": db.scalar(
            select(func.count(User.id)).where(User.onboarding_completed.is_(True))
        )
        or 0,
        "total_projects": db.scalar(select(func.count(Project.id))) or 0,
        "total_keyword_imports": db.scalar(select(func.count(KeywordImport.id))) or 0,
        "completed_analyses": db.scalar(
            select(func.count(KeywordImport.id)).where(KeywordImport.status == "completed")
        )
        or 0,
        "failed_analyses": db.scalar(
            select(func.count(KeywordImport.id)).where(KeywordImport.status == "failed")
        )
        or 0,
        "total_generated_opportunities": db.scalar(select(func.count(Opportunity.id))) or 0,
        "completed_tasks": db.scalar(
            select(func.count(ContentTask.id)).where(ContentTask.status == ContentTaskStatus.DONE)
        )
        or 0,
    }


@router.get("/users")
def admin_users(
    db: Annotated[Session, Depends(get_db)],
    admin: Annotated[User, Depends(require_admin)],
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 25,
    search: str | None = None,
    account_status: str | None = None,
    plan: str | None = None,
    auth_provider: str | None = None,
    onboarding_completed: bool | None = None,
    signup_source: str | None = None,
    sort: str = "created_at",
    direction: str = "desc",
) -> dict:
    _audit(db, admin, "/admin/users")
    query = select(User)
    count_query = select(func.count(User.id))
    conditions = []
    if search:
        pattern = f"%{search.strip()}%"
        conditions.append(
            or_(
                User.email.ilike(pattern),
                User.name.ilike(pattern),
                User.company_name.ilike(pattern),
            )
        )
    for column, value in (
        (User.account_status, account_status),
        (User.plan, plan),
        (User.auth_provider, auth_provider),
        (User.signup_source, signup_source),
    ):
        if value:
            conditions.append(column == value)
    if onboarding_completed is not None:
        conditions.append(User.onboarding_completed.is_(onboarding_completed))
    for condition in conditions:
        query = query.where(condition)
        count_query = count_query.where(condition)

    sort_column = SORT_COLUMNS.get(sort, User.created_at)
    if direction.lower() == "asc":
        query = query.order_by(sort_column.asc())
    else:
        query = query.order_by(sort_column.desc())
    total = db.scalar(count_query) or 0
    users = db.scalars(query.offset((page - 1) * page_size).limit(page_size)).all()
    return {
        "items": [safe_user(user) for user in users],
        "page": page,
        "page_size": page_size,
        "total": total,
    }


@router.get("/users/{user_id}")
def admin_user_detail(
    user_id: str,
    db: Annotated[Session, Depends(get_db)],
    admin: Annotated[User, Depends(require_admin)],
) -> dict:
    user = db.get(User, user_id)
    if user is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found.")
    _audit(db, admin, f"/admin/users/{user_id}")
    projects = db.scalars(
        select(Project)
        .where(Project.organization_id == user.organization_id)
        .order_by(Project.created_at.desc())
    ).all()
    events = db.scalars(
        select(SignupEvent)
        .where(SignupEvent.user_id == user.id)
        .order_by(SignupEvent.created_at.desc())
        .limit(25)
    ).all()
    return {
        "user": safe_user(user),
        "projects": [
            {
                "id": project.id,
                "name": project.name,
                "domain": project.domain,
                "status": project.status,
                "created_at": _iso(project.created_at),
            }
            for project in projects
        ],
        "recent_events": [safe_event(event) for event in events],
    }


@router.get("/signups")
def admin_signups(
    db: Annotated[Session, Depends(get_db)],
    admin: Annotated[User, Depends(require_admin)],
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 25,
) -> dict:
    _audit(db, admin, "/admin/signups")
    query = select(SignupEvent).where(SignupEvent.event_name == "user_signed_up")
    total = (
        db.scalar(
            select(func.count(SignupEvent.id)).where(SignupEvent.event_name == "user_signed_up")
        )
        or 0
    )
    events = db.scalars(
        query.order_by(SignupEvent.created_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()
    return {
        "items": [safe_event(event) for event in events],
        "page": page,
        "page_size": page_size,
        "total": total,
    }


@router.get("/imports")
def admin_imports(
    db: Annotated[Session, Depends(get_db)],
    admin: Annotated[User, Depends(require_admin)],
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 25,
    status_filter: str | None = None,
) -> dict:
    _audit(db, admin, "/admin/imports")
    query = select(KeywordImport)
    count_query = select(func.count(KeywordImport.id))
    if status_filter:
        query = query.where(KeywordImport.status == status_filter)
        count_query = count_query.where(KeywordImport.status == status_filter)
    total = db.scalar(count_query) or 0
    rows = db.scalars(
        query.order_by(KeywordImport.created_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()
    return {
        "items": [
            {
                "id": row.id,
                "user_id": row.user_id,
                "project_id": row.project_id,
                "original_filename": row.original_filename,
                "valid_rows": row.valid_rows,
                "rejected_rows": row.rejected_rows,
                "status": row.status,
                "error_message": row.error_message,
                "created_at": _iso(row.created_at),
                "completed_at": _iso(row.completed_at),
            }
            for row in rows
        ],
        "page": page,
        "page_size": page_size,
        "total": total,
    }


@router.get("/system/health")
def admin_system_health(
    db: Annotated[Session, Depends(get_db)],
    admin: Annotated[User, Depends(require_admin)],
) -> dict:
    _audit(db, admin, "/admin/system")
    return {
        "status": "ok",
        "database": "reachable",
        "users": db.scalar(select(func.count(User.id))) or 0,
    }


def safe_event(event: SignupEvent) -> dict:
    return {
        "id": event.id,
        "user_id": event.user_id,
        "organization_id": event.organization_id,
        "project_id": event.project_id,
        "event_name": event.event_name,
        "metadata": event.metadata_json,
        "created_at": _iso(event.created_at),
    }


def _count_users_since(db: Session, since: datetime) -> int:
    return db.scalar(select(func.count(User.id)).where(User.created_at >= since)) or 0
