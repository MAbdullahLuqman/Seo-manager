"""signup profiles, admin audit, and keyword imports

Revision ID: 20260811_0002
Revises: 20260808_0001
Create Date: 2026-08-11
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "20260811_0002"
down_revision: str | None = "20260808_0001"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("users", sa.Column("auth_provider_user_id", sa.String(length=255), nullable=True))
    op.add_column("users", sa.Column("company_name", sa.String(length=255), nullable=True))
    op.add_column(
        "users",
        sa.Column("account_type", sa.String(length=50), nullable=False, server_default="agency"),
    )
    op.add_column(
        "users",
        sa.Column("auth_provider", sa.String(length=50), nullable=False, server_default="google"),
    )
    op.add_column(
        "users",
        sa.Column("account_status", sa.String(length=50), nullable=False, server_default="active"),
    )
    op.add_column(
        "users", sa.Column("plan", sa.String(length=50), nullable=False, server_default="free")
    )
    op.add_column("users", sa.Column("signup_source", sa.String(length=100), nullable=True))
    op.add_column("users", sa.Column("referrer", sa.String(length=2048), nullable=True))
    op.add_column("users", sa.Column("utm_source", sa.String(length=255), nullable=True))
    op.add_column("users", sa.Column("utm_medium", sa.String(length=255), nullable=True))
    op.add_column("users", sa.Column("utm_campaign", sa.String(length=255), nullable=True))
    op.add_column(
        "users",
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("CURRENT_TIMESTAMP"),
        ),
    )
    op.add_column(
        "users",
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("CURRENT_TIMESTAMP"),
        ),
    )
    op.add_column(
        "users", sa.Column("email_verified_at", sa.DateTime(timezone=True), nullable=True)
    )
    op.add_column("users", sa.Column("last_login_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column("users", sa.Column("last_active_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column(
        "users",
        sa.Column("onboarding_completed", sa.Boolean(), nullable=False, server_default=sa.false()),
    )
    op.add_column(
        "users", sa.Column("onboarding_completed_at", sa.DateTime(timezone=True), nullable=True)
    )
    op.add_column("users", sa.Column("privacy_policy_version", sa.String(length=50), nullable=True))
    op.add_column(
        "users", sa.Column("privacy_accepted_at", sa.DateTime(timezone=True), nullable=True)
    )
    op.add_column(
        "users", sa.Column("project_count", sa.Integer(), nullable=False, server_default="0")
    )
    op.add_column(
        "users",
        sa.Column("imported_dataset_count", sa.Integer(), nullable=False, server_default="0"),
    )
    op.add_column(
        "users",
        sa.Column("generated_opportunity_count", sa.Integer(), nullable=False, server_default="0"),
    )
    op.add_column(
        "users", sa.Column("completed_task_count", sa.Integer(), nullable=False, server_default="0")
    )
    op.create_index(
        "ix_users_auth_provider_user_id", "users", ["auth_provider_user_id"], unique=True
    )
    op.create_index("ix_users_account_status", "users", ["account_status"])
    op.create_index("ix_users_created_at", "users", ["created_at"])
    op.create_index("ix_users_last_active_at", "users", ["last_active_at"])

    op.create_table(
        "projects",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("organization_id", sa.String(length=36), nullable=False),
        sa.Column("owner_user_id", sa.String(length=36), nullable=False),
        sa.Column("name", sa.String(length=255), nullable=False),
        sa.Column("domain", sa.String(length=255), nullable=False),
        sa.Column("status", sa.String(length=50), nullable=False, server_default="active"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["organization_id"], ["organizations.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["owner_user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("organization_id", "domain", name="uq_project_org_domain"),
    )
    op.create_index("ix_projects_organization_id", "projects", ["organization_id"])
    op.create_index("ix_projects_owner_user_id", "projects", ["owner_user_id"])
    op.create_index("ix_projects_status", "projects", ["status"])

    op.create_table(
        "keyword_imports",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("organization_id", sa.String(length=36), nullable=False),
        sa.Column("user_id", sa.String(length=36), nullable=True),
        sa.Column("project_id", sa.String(length=36), nullable=True),
        sa.Column("original_filename", sa.String(length=255), nullable=False),
        sa.Column("content_hash", sa.String(length=64), nullable=False),
        sa.Column("valid_rows", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("rejected_rows", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("status", sa.String(length=50), nullable=False, server_default="pending"),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["organization_id"], ["organizations.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["project_id"], ["projects.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("organization_id", "content_hash", name="uq_keyword_import_org_hash"),
    )
    op.create_index("ix_keyword_imports_created_at", "keyword_imports", ["created_at"])
    op.create_index("ix_keyword_imports_organization_id", "keyword_imports", ["organization_id"])
    op.create_index("ix_keyword_imports_project_id", "keyword_imports", ["project_id"])
    op.create_index("ix_keyword_imports_status", "keyword_imports", ["status"])
    op.create_index("ix_keyword_imports_user_id", "keyword_imports", ["user_id"])

    op.create_table(
        "signup_events",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("user_id", sa.String(length=36), nullable=True),
        sa.Column("organization_id", sa.String(length=36), nullable=True),
        sa.Column("project_id", sa.String(length=36), nullable=True),
        sa.Column("event_name", sa.String(length=100), nullable=False),
        sa.Column("metadata_json", sa.JSON(), nullable=False),
        sa.Column("idempotency_key", sa.String(length=255), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["organization_id"], ["organizations.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["project_id"], ["projects.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("idempotency_key", name="uq_signup_events_idempotency_key"),
    )
    op.create_index("ix_signup_events_created_at", "signup_events", ["created_at"])
    op.create_index("ix_signup_events_event_name", "signup_events", ["event_name"])
    op.create_index("ix_signup_events_organization_id", "signup_events", ["organization_id"])
    op.create_index("ix_signup_events_user_id", "signup_events", ["user_id"])

    op.create_table(
        "opportunities",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("organization_id", sa.String(length=36), nullable=False),
        sa.Column("project_id", sa.String(length=36), nullable=True),
        sa.Column("keyword_import_id", sa.String(length=36), nullable=True),
        sa.Column("task_id", sa.String(length=36), nullable=True),
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("url", sa.String(length=2048), nullable=False),
        sa.Column("query", sa.String(length=1024), nullable=False),
        sa.Column("opportunity_type", sa.String(length=100), nullable=False),
        sa.Column("status", sa.String(length=50), nullable=False, server_default="new"),
        sa.Column("priority_score", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("potential_impact", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("confidence", sa.String(length=50), nullable=False, server_default="medium"),
        sa.Column("effort", sa.String(length=50), nullable=False, server_default="medium"),
        sa.Column("explanation", sa.Text(), nullable=False),
        sa.Column("evidence", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["keyword_import_id"], ["keyword_imports.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["organization_id"], ["organizations.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["project_id"], ["projects.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["task_id"], ["content_tasks.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "organization_id",
            "keyword_import_id",
            "url",
            "query",
            "opportunity_type",
            name="uq_opportunity_source",
        ),
        sa.UniqueConstraint("task_id"),
    )
    op.create_index("ix_opportunities_keyword_import_id", "opportunities", ["keyword_import_id"])
    op.create_index("ix_opportunities_opportunity_type", "opportunities", ["opportunity_type"])
    op.create_index("ix_opportunities_organization_id", "opportunities", ["organization_id"])
    op.create_index("ix_opportunities_project_id", "opportunities", ["project_id"])
    op.create_index("ix_opportunities_status", "opportunities", ["status"])


def downgrade() -> None:
    op.drop_index("ix_opportunities_status", table_name="opportunities")
    op.drop_index("ix_opportunities_project_id", table_name="opportunities")
    op.drop_index("ix_opportunities_organization_id", table_name="opportunities")
    op.drop_index("ix_opportunities_opportunity_type", table_name="opportunities")
    op.drop_index("ix_opportunities_keyword_import_id", table_name="opportunities")
    op.drop_table("opportunities")
    op.drop_index("ix_signup_events_user_id", table_name="signup_events")
    op.drop_index("ix_signup_events_organization_id", table_name="signup_events")
    op.drop_index("ix_signup_events_event_name", table_name="signup_events")
    op.drop_index("ix_signup_events_created_at", table_name="signup_events")
    op.drop_table("signup_events")
    op.drop_index("ix_keyword_imports_user_id", table_name="keyword_imports")
    op.drop_index("ix_keyword_imports_status", table_name="keyword_imports")
    op.drop_index("ix_keyword_imports_project_id", table_name="keyword_imports")
    op.drop_index("ix_keyword_imports_organization_id", table_name="keyword_imports")
    op.drop_index("ix_keyword_imports_created_at", table_name="keyword_imports")
    op.drop_table("keyword_imports")
    op.drop_index("ix_projects_status", table_name="projects")
    op.drop_index("ix_projects_owner_user_id", table_name="projects")
    op.drop_index("ix_projects_organization_id", table_name="projects")
    op.drop_table("projects")
    op.drop_index("ix_users_last_active_at", table_name="users")
    op.drop_index("ix_users_created_at", table_name="users")
    op.drop_index("ix_users_account_status", table_name="users")
    op.drop_index("ix_users_auth_provider_user_id", table_name="users")
    for column in (
        "completed_task_count",
        "generated_opportunity_count",
        "imported_dataset_count",
        "project_count",
        "privacy_accepted_at",
        "privacy_policy_version",
        "onboarding_completed_at",
        "onboarding_completed",
        "last_active_at",
        "last_login_at",
        "email_verified_at",
        "updated_at",
        "created_at",
        "utm_campaign",
        "utm_medium",
        "utm_source",
        "referrer",
        "signup_source",
        "plan",
        "account_status",
        "auth_provider",
        "account_type",
        "company_name",
        "auth_provider_user_id",
    ):
        op.drop_column("users", column)
