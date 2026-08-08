from datetime import datetime
from uuid import uuid4

from sqlalchemy import DateTime, ForeignKey, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class GoogleAccount(Base):
    __tablename__ = "google_accounts"
    __table_args__ = (
        UniqueConstraint("user_id", "organization_id", name="uq_google_account_user_org"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    user_id: Mapped[str] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    organization_id: Mapped[str] = mapped_column(
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    access_token: Mapped[str] = mapped_column(String(4096), nullable=False)
    refresh_token: Mapped[str | None] = mapped_column(String(4096))
    token_expiry: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    gsc_property_url: Mapped[str | None] = mapped_column(String(2048))
    ga4_property_id: Mapped[str | None] = mapped_column(String(255))

    user = relationship("User", back_populates="google_accounts")
    organization = relationship("Organization", back_populates="google_accounts")
