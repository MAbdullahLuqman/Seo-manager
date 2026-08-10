from pydantic import BaseModel, ConfigDict, Field, HttpUrl

from app.models import ContentTaskStatus


class ContentTaskBase(BaseModel):
    url: HttpUrl
    status: ContentTaskStatus = ContentTaskStatus.TO_DO
    drop_percentage: float | None = Field(default=None, ge=0, le=100)


class ContentTaskCreate(ContentTaskBase):
    pass


class ContentTaskUpdate(BaseModel):
    url: HttpUrl | None = None
    status: ContentTaskStatus | None = None
    drop_percentage: float | None = Field(default=None, ge=0, le=100)


class ContentTaskRead(ContentTaskBase):
    model_config = ConfigDict(from_attributes=True)

    id: str
    organization_id: str
