import enum

from pydantic import BaseModel, ConfigDict, Field


class ContentTaskStatus(str, enum.Enum):
    todo = "todo"
    in_progress = "in_progress"
    review = "review"
    done = "done"


class ContentTaskBase(BaseModel):
    url: str = Field(min_length=1, max_length=2048)
    status: ContentTaskStatus = ContentTaskStatus.todo
    drop_percentage: float | None = None


class ContentTaskCreate(ContentTaskBase):
    organization_id: str = "default"


class ContentTaskUpdate(BaseModel):
    url: str | None = Field(default=None, min_length=1, max_length=2048)
    status: ContentTaskStatus | None = None
    drop_percentage: float | None = None


class ContentTaskRead(ContentTaskBase):
    model_config = ConfigDict(from_attributes=True)

    id: str
    organization_id: str
