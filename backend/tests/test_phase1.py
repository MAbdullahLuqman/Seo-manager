from datetime import datetime

import pytest
from cryptography.fernet import Fernet
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.core.config import settings
from app.db.base import Base
from app.models import (
    ContentTaskStatus,
    CreditTransaction,
    GA4DailyMetric,
    GSCDailyMetric,
    Organization,
    UserRole,
)
from app.services.google_oauth import upsert_google_account
from app.services.session_jwt import create_session_jwt
from app.services.token_crypto import decrypt_token


def test_phase1_auth_routes_are_registered() -> None:
    from app.main import app

    paths = app.openapi()["paths"]

    assert "/api/auth/google/login" in paths
    assert "/api/auth/google/callback" in paths


def test_phase1_schema_defaults_and_index_metadata() -> None:
    assert Organization.__table__.c.credit_balance.default.arg == 500
    assert UserRole.USER.value == "USER"
    assert ContentTaskStatus.TO_DO.value == "TO_DO"

    index_columns = {
        index.name: [column.name for column in index.columns]
        for index in GSCDailyMetric.__table__.indexes
    }
    assert index_columns["ix_gsc_daily_metrics_url_date"] == ["url", "date"]
    assert "revenue" in GA4DailyMetric.__table__.c
    assert "created_at" in CreditTransaction.__table__.c


@pytest.fixture()
def db_session() -> Session:
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)

    with Session(engine, expire_on_commit=False) as session:
        yield session


def test_upsert_google_account_preserves_existing_refresh_token(
    db_session: Session,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    encryption_key = Fernet.generate_key().decode("utf-8")
    monkeypatch.setattr(settings, "google_token_encryption_key", encryption_key)
    monkeypatch.setattr(settings, "session_jwt_secret", "test-secret-value-with-32-plus-bytes")

    profile = {
        "email": "person@example.com",
        "name": "Example Person",
        "picture": "https://example.com/avatar.png",
    }

    first_account = upsert_google_account(
        db_session,
        profile,
        {
            "access_token": "first-access",
            "refresh_token": "first-refresh",
            "expires_in": 3600,
        },
    )
    original_refresh_token = first_account.refresh_token

    second_account = upsert_google_account(
        db_session,
        profile,
        {
            "access_token": "second-access",
            "expires_in": 1800,
        },
    )

    assert second_account.id == first_account.id
    assert second_account.refresh_token == original_refresh_token
    assert decrypt_token(second_account.refresh_token) == "first-refresh"
    assert decrypt_token(second_account.access_token) == "second-access"
    assert isinstance(second_account.token_expiry, datetime)

    session_token = create_session_jwt(second_account.user)
    assert isinstance(session_token, str)
    assert session_token.count(".") == 2
