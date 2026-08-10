from uuid import uuid4

from sqlalchemy import Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class Organization(Base):
    __tablename__ = "organizations"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    stripe_customer_id: Mapped[str | None] = mapped_column(String(255), unique=True)
    credit_balance: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=500,
        server_default="500",
    )

    users = relationship("User", back_populates="organization")
    google_accounts = relationship("GoogleAccount", back_populates="organization")
    content_tasks = relationship("ContentTask", back_populates="organization")
    credit_transactions = relationship("CreditTransaction", back_populates="organization")
    projects = relationship("Project", back_populates="organization")
    keyword_imports = relationship("KeywordImport", back_populates="organization")
    opportunities = relationship("Opportunity", back_populates="organization")
    signup_events = relationship("SignupEvent", back_populates="organization")
