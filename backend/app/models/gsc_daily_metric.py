from datetime import date
from decimal import Decimal
from uuid import uuid4

from sqlalchemy import Date, Index, Integer, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class GSCDailyMetric(Base):
    __tablename__ = "gsc_daily_metrics"
    __table_args__ = (Index("ix_gsc_daily_metrics_url_date", "url", "date"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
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
