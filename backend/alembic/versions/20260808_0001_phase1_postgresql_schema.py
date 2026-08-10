"""phase 1 postgresql schema

Revision ID: 20260808_0001
Revises:
Create Date: 2026-08-08
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "20260808_0001"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    user_role = sa.Enum("USER", "ADMIN", name="user_role")
    content_task_status = sa.Enum(
        "TO_DO",
        "IN_PROGRESS",
        "DONE",
        name="content_task_status",
    )

    op.create_table(
        "organizations",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("name", sa.String(length=255), nullable=False),
        sa.Column("stripe_customer_id", sa.String(length=255), nullable=True),
        sa.Column("credit_balance", sa.Integer(), server_default="500", nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("stripe_customer_id"),
    )
    op.create_table(
        "ga4_daily_metrics",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("organization_id", sa.String(length=36), nullable=False),
        sa.Column("url", sa.String(length=2048), nullable=False),
        sa.Column("date", sa.Date(), nullable=False),
        sa.Column("sessions", sa.Integer(), server_default="0", nullable=False),
        sa.Column("conversions", sa.Integer(), server_default="0", nullable=False),
        sa.Column("revenue", sa.Numeric(12, 2), server_default="0", nullable=False),
        sa.ForeignKeyConstraint(["organization_id"], ["organizations.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "organization_id",
            "url",
            "date",
            name="uq_ga4_daily_metric_org_url_date",
        ),
    )
    op.create_index(op.f("ix_ga4_daily_metrics_date"), "ga4_daily_metrics", ["date"])
    op.create_index(
        op.f("ix_ga4_daily_metrics_organization_id"),
        "ga4_daily_metrics",
        ["organization_id"],
    )
    op.create_index(op.f("ix_ga4_daily_metrics_url"), "ga4_daily_metrics", ["url"])
    op.create_table(
        "gsc_daily_metrics",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("organization_id", sa.String(length=36), nullable=False),
        sa.Column("url", sa.String(length=2048), nullable=False),
        sa.Column("query", sa.String(length=1024), nullable=False),
        sa.Column("date", sa.Date(), nullable=False),
        sa.Column("clicks", sa.Integer(), server_default="0", nullable=False),
        sa.Column("impressions", sa.Integer(), server_default="0", nullable=False),
        sa.Column("ctr", sa.Numeric(12, 8), server_default="0", nullable=False),
        sa.Column("position", sa.Numeric(10, 4), server_default="0", nullable=False),
        sa.ForeignKeyConstraint(["organization_id"], ["organizations.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "organization_id",
            "url",
            "query",
            "date",
            name="uq_gsc_daily_metric_org_url_query_date",
        ),
    )
    op.create_index(op.f("ix_gsc_daily_metrics_date"), "gsc_daily_metrics", ["date"])
    op.create_index(
        "ix_gsc_daily_metrics_org_url_date",
        "gsc_daily_metrics",
        ["organization_id", "url", "date"],
    )
    op.create_index(
        op.f("ix_gsc_daily_metrics_organization_id"),
        "gsc_daily_metrics",
        ["organization_id"],
    )
    op.create_table(
        "users",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("email", sa.String(length=320), nullable=False),
        sa.Column("name", sa.String(length=255), nullable=True),
        sa.Column("avatar_url", sa.String(length=2048), nullable=True),
        sa.Column("role", user_role, server_default="USER", nullable=False),
        sa.Column("organization_id", sa.String(length=36), nullable=False),
        sa.ForeignKeyConstraint(["organization_id"], ["organizations.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_users_email"), "users", ["email"], unique=True)
    op.create_index(op.f("ix_users_organization_id"), "users", ["organization_id"])
    op.create_table(
        "content_tasks",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("organization_id", sa.String(length=36), nullable=False),
        sa.Column("url", sa.String(length=2048), nullable=False),
        sa.Column("status", content_task_status, server_default="TO_DO", nullable=False),
        sa.Column("drop_percentage", sa.Numeric(6, 2), nullable=True),
        sa.Column("assigned_to", sa.String(length=36), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["assigned_to"], ["users.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["organization_id"], ["organizations.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "organization_id",
            "url",
            "status",
            name="uq_content_task_org_url_status",
        ),
    )
    op.create_index(op.f("ix_content_tasks_organization_id"), "content_tasks", ["organization_id"])
    op.create_table(
        "credit_transactions",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("organization_id", sa.String(length=36), nullable=False),
        sa.Column("amount", sa.Integer(), nullable=False),
        sa.Column("action_type", sa.String(length=100), nullable=False),
        sa.Column("idempotency_key", sa.String(length=255), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("amount <> 0", name="ck_credit_transaction_amount_nonzero"),
        sa.ForeignKeyConstraint(["organization_id"], ["organizations.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "organization_id",
            "idempotency_key",
            name="uq_credit_transaction_org_idem",
        ),
    )
    op.create_index(
        op.f("ix_credit_transactions_organization_id"),
        "credit_transactions",
        ["organization_id"],
    )
    op.create_table(
        "google_accounts",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("user_id", sa.String(length=36), nullable=False),
        sa.Column("organization_id", sa.String(length=36), nullable=False),
        sa.Column("access_token", sa.String(length=4096), nullable=False),
        sa.Column("refresh_token", sa.String(length=4096), nullable=True),
        sa.Column("token_expiry", sa.DateTime(timezone=True), nullable=True),
        sa.Column("gsc_property_url", sa.String(length=2048), nullable=True),
        sa.Column("ga4_property_id", sa.String(length=255), nullable=True),
        sa.ForeignKeyConstraint(["organization_id"], ["organizations.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("user_id", "organization_id", name="uq_google_account_user_org"),
    )
    op.create_index(
        op.f("ix_google_accounts_organization_id"),
        "google_accounts",
        ["organization_id"],
    )
    op.create_index(op.f("ix_google_accounts_user_id"), "google_accounts", ["user_id"])


def downgrade() -> None:
    op.drop_index(op.f("ix_google_accounts_user_id"), table_name="google_accounts")
    op.drop_index(op.f("ix_google_accounts_organization_id"), table_name="google_accounts")
    op.drop_table("google_accounts")
    op.drop_index(op.f("ix_credit_transactions_organization_id"), table_name="credit_transactions")
    op.drop_table("credit_transactions")
    op.drop_index(op.f("ix_content_tasks_organization_id"), table_name="content_tasks")
    op.drop_table("content_tasks")
    op.drop_index(op.f("ix_users_organization_id"), table_name="users")
    op.drop_index(op.f("ix_users_email"), table_name="users")
    op.drop_table("users")
    op.drop_index(op.f("ix_gsc_daily_metrics_organization_id"), table_name="gsc_daily_metrics")
    op.drop_index("ix_gsc_daily_metrics_org_url_date", table_name="gsc_daily_metrics")
    op.drop_index(op.f("ix_gsc_daily_metrics_date"), table_name="gsc_daily_metrics")
    op.drop_table("gsc_daily_metrics")
    op.drop_index(op.f("ix_ga4_daily_metrics_organization_id"), table_name="ga4_daily_metrics")
    op.drop_index(op.f("ix_ga4_daily_metrics_url"), table_name="ga4_daily_metrics")
    op.drop_index(op.f("ix_ga4_daily_metrics_date"), table_name="ga4_daily_metrics")
    op.drop_table("ga4_daily_metrics")
    op.drop_table("organizations")
    sa.Enum(name="content_task_status").drop(op.get_bind(), checkfirst=True)
    sa.Enum(name="user_role").drop(op.get_bind(), checkfirst=True)
