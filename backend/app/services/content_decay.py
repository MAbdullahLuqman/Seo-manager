from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import ContentTask, ContentTaskStatus


def create_or_update_decay_task(
    db: Session,
    *,
    organization_id: str,
    url: str,
    baseline_clicks: int,
    recent_clicks: int,
) -> ContentTask | None:
    if baseline_clicks < 30 or recent_clicks < 0:
        return None

    decline = ((baseline_clicks - recent_clicks) / baseline_clicks) * 100
    if decline < 30:
        return None

    task = db.scalar(
        select(ContentTask).where(
            ContentTask.organization_id == organization_id,
            ContentTask.url == url,
            ContentTask.status != ContentTaskStatus.DONE,
        )
    )
    if task is None:
        task = ContentTask(organization_id=organization_id, url=url)
        db.add(task)
    task.drop_percentage = Decimal(str(round(decline, 2)))
    db.commit()
    db.refresh(task)
    return task
