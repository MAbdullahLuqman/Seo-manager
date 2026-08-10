from datetime import date
from decimal import Decimal
from uuid import uuid4

from sqlalchemy import Date, ForeignKey, Index, Integer, Numeric, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class GSCDailyMetric(Base):
    __tablename__ = "gsc_daily_metrics"
    __table_args__ = (
        UniqueConstraint(
            "organization_id",
            "url",
            "query",
            "date",
            name="uq_gsc_daily_metric_org_url_query_date",
        ),
        Index("ix_gsc_daily_metrics_org_url_date", "organization_id", "url", "date"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    organization_id: Mapped[str] = mapped_column(
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    url: Mapped[str] = mapped_column(String(2048), nullable=False)
    query: Mapped[str] = mapped_column(String(1024), nullable=False)
    date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    clicks: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    impressions: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    ctr: Mapped[Decimal] = mapped_column(
        Numeric(12, 8),
        nullable=False,
        default=0,
        server_default="0",
    )
    position: Mapped[Decimal] = mapped_column(
        Numeric(10, 4),
        nullable=False,
        default=0,
        server_default="0",
    )
