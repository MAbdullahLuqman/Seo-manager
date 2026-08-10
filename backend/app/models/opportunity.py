from datetime import UTC, datetime
from uuid import uuid4

from sqlalchemy import JSON, DateTime, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


def utc_now() -> datetime:
    return datetime.now(UTC)


class Opportunity(Base):
    __tablename__ = "opportunities"
    __table_args__ = (
        UniqueConstraint(
            "organization_id",
            "keyword_import_id",
            "url",
            "query",
            "opportunity_type",
            name="uq_opportunity_source",
        ),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    organization_id: Mapped[str] = mapped_column(
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    project_id: Mapped[str | None] = mapped_column(
        ForeignKey("projects.id", ondelete="SET NULL"),
        index=True,
    )
    keyword_import_id: Mapped[str | None] = mapped_column(
        ForeignKey("keyword_imports.id", ondelete="SET NULL"),
        index=True,
    )
    task_id: Mapped[str | None] = mapped_column(
        ForeignKey("content_tasks.id", ondelete="SET NULL"),
        unique=True,
    )
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    url: Mapped[str] = mapped_column(String(2048), nullable=False)
    query: Mapped[str] = mapped_column(String(1024), nullable=False)
    opportunity_type: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    status: Mapped[str] = mapped_column(String(50), nullable=False, default="new", index=True)
    priority_score: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    potential_impact: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    confidence: Mapped[str] = mapped_column(String(50), nullable=False, default="medium")
    effort: Mapped[str] = mapped_column(String(50), nullable=False, default="medium")
    explanation: Mapped[str] = mapped_column(Text, nullable=False)
    evidence: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=utc_now,
        onupdate=utc_now,
    )

    organization = relationship("Organization", back_populates="opportunities")
    project = relationship("Project", back_populates="opportunities")
    keyword_import = relationship("KeywordImport", back_populates="opportunities")
