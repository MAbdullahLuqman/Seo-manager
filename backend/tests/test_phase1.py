from datetime import UTC, datetime, timedelta

import jwt
import pytest
from cryptography.fernet import Fernet
from fastapi import HTTPException
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.core.config import settings
from app.db.base import Base
from app.db.session import get_db
from app.main import app
from app.models import (
    ContentTask,
    ContentTaskStatus,
    CreditTransaction,
    GA4DailyMetric,
    GSCDailyMetric,
    KeywordImport,
    Opportunity,
    Organization,
    Project,
    SignupEvent,
    User,
    UserRole,
)
from app.services.content_decay import create_or_update_decay_task
from app.services.credit import apply_credit_transaction
from app.services.google_oauth import upsert_google_account
from app.services.safe_url import validate_public_http_url
from app.services.session_jwt import create_session_jwt
from app.services.stripe_webhook import verify_stripe_signature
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
    assert index_columns["ix_gsc_daily_metrics_org_url_date"] == [
        "organization_id",
        "url",
        "date",
    ]
    assert "revenue" in GA4DailyMetric.__table__.c
    assert "idempotency_key" in CreditTransaction.__table__.c


@pytest.fixture()
def db_session() -> Session:
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)

    with Session(engine, expire_on_commit=False) as session:
        yield session


@pytest.fixture()
def client(db_session: Session) -> TestClient:
    def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


def create_user(db_session: Session, email: str) -> User:
    org = Organization(name=f"{email} Org")
    user = User(email=email, organization=org)
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)
    return user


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


def test_google_signup_creates_one_profile_and_signup_event(
    db_session: Session,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        settings, "google_token_encryption_key", Fernet.generate_key().decode("utf-8")
    )
    monkeypatch.setattr(settings, "admin_email_set", set())
    profile = {
        "sub": "google-sub-1",
        "email": "NewUser@Example.com",
        "name": "New User",
        "email_verified": True,
    }
    tokens = {"access_token": "access", "refresh_token": "refresh", "expires_in": 3600}

    first = upsert_google_account(db_session, profile, tokens)
    second = upsert_google_account(
        db_session, profile, {"access_token": "access-2", "expires_in": 3600}
    )

    assert first.user_id == second.user_id
    users = db_session.scalars(select(User).where(User.email == "newuser@example.com")).all()
    assert len(users) == 1
    user = users[0]
    assert user.auth_provider_user_id == "google-sub-1"
    assert user.created_at.tzinfo is not None
    assert user.email_verified_at is not None
    assert user.last_login_at is not None
    assert user.role == UserRole.USER
    events = db_session.scalars(
        select(SignupEvent).where(SignupEvent.event_name == "user_signed_up")
    ).all()
    assert len(events) == 1


def test_admin_role_is_server_controlled(
    db_session: Session,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        settings, "google_token_encryption_key", Fernet.generate_key().decode("utf-8")
    )
    monkeypatch.setattr(settings, "admin_email_set", {"admin@example.com"})

    admin = upsert_google_account(
        db_session,
        {"email": "admin@example.com", "name": "Admin", "role": "USER"},
        {"access_token": "access", "expires_in": 3600},
    ).user
    normal = upsert_google_account(
        db_session,
        {"email": "normal@example.com", "name": "Normal", "role": "ADMIN"},
        {"access_token": "access-2", "expires_in": 3600},
    ).user

    assert admin.role == UserRole.ADMIN
    assert normal.role == UserRole.USER


def test_protected_tasks_reject_missing_and_expired_session(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(settings, "session_jwt_secret", "test-secret-value-with-32-plus-bytes")

    assert client.get("/api/tasks").status_code == 401

    now = datetime.now(UTC)
    expired = jwt.encode(
        {
            "sub": "missing",
            "iss": settings.session_jwt_issuer,
            "aud": settings.session_jwt_audience,
            "iat": int((now - timedelta(hours=2)).timestamp()),
            "exp": int((now - timedelta(hours=1)).timestamp()),
        },
        settings.session_jwt_secret,
        algorithm="HS256",
    )
    assert client.get("/api/tasks", cookies={"seo_session": expired}).status_code == 401


def test_tasks_are_scoped_to_current_users_organization(
    db_session: Session,
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(settings, "session_jwt_secret", "test-secret-value-with-32-plus-bytes")
    user_a = create_user(db_session, "a@example.com")
    user_b = create_user(db_session, "b@example.com")
    task_a = ContentTask(organization_id=user_a.organization_id, url="https://a.example/page")
    task_b = ContentTask(organization_id=user_b.organization_id, url="https://b.example/page")
    db_session.add_all([task_a, task_b])
    db_session.commit()

    token_a = create_session_jwt(user_a)
    response = client.get("/api/tasks", cookies={"seo_session": token_a})
    assert response.status_code == 200
    assert [task["id"] for task in response.json()] == [task_a.id]

    blocked = client.put(
        f"/api/tasks/{task_b.id}",
        cookies={"seo_session": token_a},
        headers={"origin": settings.cors_origins[0]},
        json={"status": "DONE"},
    )
    assert blocked.status_code == 404


def test_state_changing_task_requests_require_allowed_origin(
    db_session: Session,
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(settings, "session_jwt_secret", "test-secret-value-with-32-plus-bytes")
    user = create_user(db_session, "writer@example.com")
    token = create_session_jwt(user)

    blocked = client.post(
        "/api/tasks",
        cookies={"seo_session": token},
        json={"url": "https://example.com/page"},
    )
    assert blocked.status_code == 403

    created = client.post(
        "/api/tasks",
        cookies={"seo_session": token},
        headers={"origin": settings.cors_origins[0]},
        json={"url": "https://example.com/page"},
    )
    assert created.status_code == 201
    assert created.json()["organization_id"] == user.organization_id


def test_admin_routes_require_admin_role(
    db_session: Session,
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(settings, "session_jwt_secret", "test-secret-value-with-32-plus-bytes")
    normal = create_user(db_session, "normal-admin-check@example.com")
    admin = create_user(db_session, "admin-check@example.com")
    admin.role = UserRole.ADMIN
    db_session.commit()

    normal_response = client.get(
        "/api/admin/summary", cookies={"seo_session": create_session_jwt(normal)}
    )
    admin_response = client.get(
        "/api/admin/summary", cookies={"seo_session": create_session_jwt(admin)}
    )

    assert normal_response.status_code == 403
    assert admin_response.status_code == 200
    assert "total_registered_users" in admin_response.json()


def test_users_cannot_access_another_users_projects(
    db_session: Session,
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(settings, "session_jwt_secret", "test-secret-value-with-32-plus-bytes")
    user_a = create_user(db_session, "project-a@example.com")
    user_b = create_user(db_session, "project-b@example.com")
    project_b = Project(
        organization_id=user_b.organization_id,
        owner_user_id=user_b.id,
        name="B Site",
        domain="b.example",
    )
    db_session.add(project_b)
    db_session.commit()

    token_a = create_session_jwt(user_a)
    response = client.get("/api/projects", cookies={"seo_session": token_a})
    assert response.status_code == 200
    assert response.json()["items"] == []

    blocked_import = client.post(
        "/api/imports",
        cookies={"seo_session": token_a},
        headers={"origin": settings.cors_origins[0]},
        json={
            "project_id": project_b.id,
            "original_filename": "keywords.csv",
            "content": "query,url,impressions,clicks,position\nseo,https://b.example,100,1,10",
        },
    )
    assert blocked_import.status_code == 404


def test_keyword_import_analysis_persists_opportunities(
    db_session: Session,
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(settings, "session_jwt_secret", "test-secret-value-with-32-plus-bytes")
    user = create_user(db_session, "importer@example.com")
    token = create_session_jwt(user)

    created = client.post(
        "/api/imports",
        cookies={"seo_session": token},
        headers={"origin": settings.cors_origins[0]},
        json={
            "original_filename": "keywords.csv",
            "content": (
                "query,url,impressions,clicks,position\n"
                "seo tool,https://example.com/a,1200,10,9\n"
                "bad formula,=cmd,100,1,11\n"
            ),
        },
    )
    assert created.status_code == 201
    body = created.json()
    assert body["import"]["status"] == "completed"
    assert body["import"]["valid_rows"] == 1
    assert body["import"]["rejected_rows"] == 1
    assert body["opportunity_count"] >= 1
    assert (
        db_session.scalar(select(KeywordImport).where(KeywordImport.user_id == user.id)) is not None
    )
    assert (
        db_session.scalar(
            select(Opportunity).where(Opportunity.organization_id == user.organization_id)
        )
        is not None
    )

    duplicate = client.post(
        "/api/imports",
        cookies={"seo_session": token},
        headers={"origin": settings.cors_origins[0]},
        json={
            "original_filename": "keywords-again.csv",
            "content": (
                "query,url,impressions,clicks,position\n"
                "seo tool,https://example.com/a,1200,10,9\n"
                "bad formula,=cmd,100,1,11\n"
            ),
        },
    )
    assert duplicate.status_code == 201
    assert duplicate.json()["duplicate"] is True
    assert len(db_session.scalars(select(KeywordImport)).all()) == 1


def test_invalid_keyword_import_returns_useful_error(
    db_session: Session,
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(settings, "session_jwt_secret", "test-secret-value-with-32-plus-bytes")
    user = create_user(db_session, "bad-import@example.com")
    response = client.post(
        "/api/imports",
        cookies={"seo_session": create_session_jwt(user)},
        headers={"origin": settings.cors_origins[0]},
        json={"original_filename": "bad.csv", "content": "query,url\nseo,https://example.com"},
    )
    assert response.status_code == 400
    assert "Missing required columns" in response.json()["detail"]


def test_opportunity_conversion_and_task_status_persist(
    db_session: Session,
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(settings, "session_jwt_secret", "test-secret-value-with-32-plus-bytes")
    user = create_user(db_session, "opportunity@example.com")
    opportunity = Opportunity(
        organization_id=user.organization_id,
        title="Striking distance keyword",
        url="https://example.com/page",
        query="seo",
        opportunity_type="striking_distance",
        explanation="Position 9 with impressions.",
        evidence={"position": 9, "impressions": 1000},
    )
    db_session.add(opportunity)
    db_session.commit()
    token = create_session_jwt(user)

    first = client.post(
        f"/api/opportunities/{opportunity.id}/convert-to-task",
        cookies={"seo_session": token},
        headers={"origin": settings.cors_origins[0]},
    )
    second = client.post(
        f"/api/opportunities/{opportunity.id}/convert-to-task",
        cookies={"seo_session": token},
        headers={"origin": settings.cors_origins[0]},
    )
    assert first.status_code == 200
    assert second.status_code == 200
    assert second.json()["duplicate"] is True
    assert len(db_session.scalars(select(ContentTask)).all()) == 1

    task_id = first.json()["task"]["id"]
    updated = client.put(
        f"/api/tasks/{task_id}",
        cookies={"seo_session": token},
        headers={"origin": settings.cors_origins[0]},
        json={"status": "IN_PROGRESS"},
    )
    listed = client.get("/api/tasks", cookies={"seo_session": token})
    assert updated.status_code == 200
    assert listed.json()[0]["status"] == "IN_PROGRESS"


def test_admin_users_pagination_filtering_and_secret_redaction(
    db_session: Session,
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(settings, "session_jwt_secret", "test-secret-value-with-32-plus-bytes")
    admin = create_user(db_session, "admin-list@example.com")
    admin.role = UserRole.ADMIN
    active = create_user(db_session, "active-user@example.com")
    inactive = create_user(db_session, "inactive-user@example.com")
    inactive.account_status = "disabled"
    db_session.commit()

    response = client.get(
        "/api/admin/users?page=1&page_size=1&account_status=active",
        cookies={"seo_session": create_session_jwt(admin)},
    )
    payload = response.json()
    serialized = str(payload).lower()
    assert response.status_code == 200
    assert payload["page_size"] == 1
    assert payload["total"] >= 2
    assert all(item["account_status"] == "active" for item in payload["items"])
    assert active.email in serialized
    assert "access_token" not in serialized
    assert "refresh_token" not in serialized
    assert "secret" not in serialized


def test_database_constraints_prevent_duplicate_dangerous_rows(db_session: Session) -> None:
    org = Organization(name="Constraint Org")
    db_session.add(org)
    db_session.commit()

    db_session.add_all(
        [
            CreditTransaction(
                organization_id=org.id,
                amount=-1,
                action_type="dataforseo",
                idempotency_key="same-charge",
            ),
            CreditTransaction(
                organization_id=org.id,
                amount=-1,
                action_type="dataforseo",
                idempotency_key="same-charge",
            ),
        ]
    )
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()

    db_session.add_all(
        [
            GSCDailyMetric(
                organization_id=org.id,
                url="https://example.com/page",
                query="seo",
                date=datetime.now(UTC).date(),
            ),
            GSCDailyMetric(
                organization_id=org.id,
                url="https://example.com/page",
                query="seo",
                date=datetime.now(UTC).date(),
            ),
        ]
    )
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()

    db_session.add_all(
        [
            ContentTask(organization_id=org.id, url="https://example.com/page"),
            ContentTask(organization_id=org.id, url="https://example.com/page"),
        ]
    )
    with pytest.raises(IntegrityError):
        db_session.commit()


def test_credit_transaction_is_idempotent_and_cannot_overdraw(db_session: Session) -> None:
    org = Organization(name="Credits", credit_balance=5)
    db_session.add(org)
    db_session.commit()

    first = apply_credit_transaction(
        db_session,
        organization_id=org.id,
        amount=-3,
        action_type="dataforseo",
        idempotency_key="charge-1",
    )
    second = apply_credit_transaction(
        db_session,
        organization_id=org.id,
        amount=-3,
        action_type="dataforseo",
        idempotency_key="charge-1",
    )
    db_session.refresh(org)
    assert first.id == second.id
    assert org.credit_balance == 2

    with pytest.raises(HTTPException):
        apply_credit_transaction(
            db_session,
            organization_id=org.id,
            amount=-3,
            action_type="dataforseo",
            idempotency_key="charge-2",
        )


def test_duplicate_content_decay_task_is_prevented(db_session: Session) -> None:
    org = Organization(name="Decay")
    db_session.add(org)
    db_session.commit()

    first = create_or_update_decay_task(
        db_session,
        organization_id=org.id,
        url="https://example.com/page",
        baseline_clicks=100,
        recent_clicks=40,
    )
    second = create_or_update_decay_task(
        db_session,
        organization_id=org.id,
        url="https://example.com/page",
        baseline_clicks=100,
        recent_clicks=20,
    )
    assert first is not None
    assert second is not None
    assert first.id == second.id
    assert float(second.drop_percentage) == 80.0


def test_stripe_webhook_signature_verification() -> None:
    import hmac
    from hashlib import sha256

    payload = b'{"type":"checkout.session.completed"}'
    secret = "whsec_test"
    timestamp = "123"
    signature = hmac.new(secret.encode(), timestamp.encode() + b"." + payload, sha256).hexdigest()

    verify_stripe_signature(payload, f"t={timestamp},v1={signature}", secret)
    with pytest.raises(HTTPException):
        verify_stripe_signature(payload, f"t={timestamp},v1=bad", secret)


def test_safe_url_rejects_internal_urls_and_accepts_public_url() -> None:
    assert validate_public_http_url("https://example.com/page") == "https://example.com/page"

    for raw_url in (
        "http://localhost:8000",
        "http://127.0.0.1",
        "http://10.0.0.5",
        "http://169.254.169.254/latest/meta-data",
        "http://[::1]/",
        "ftp://example.com/file",
    ):
        with pytest.raises(HTTPException):
            validate_public_http_url(raw_url)
