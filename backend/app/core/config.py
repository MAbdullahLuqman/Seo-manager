from functools import cached_property

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    api_cors_origins: str = Field(
        default="http://localhost:3000,http://localhost:5173",
        alias="API_CORS_ORIGINS",
    )
    firebase_project_id: str = Field(
        default="the-seo-manager",
        alias="FIREBASE_PROJECT_ID",
    )
    firestore_database_id: str = Field(
        default="(default)",
        alias="FIRESTORE_DATABASE_ID",
    )
    firebase_service_account_path: str | None = Field(
        default=None,
        alias="FIREBASE_SERVICE_ACCOUNT_PATH",
    )
    database_url: str = Field(
        default="postgresql+psycopg://postgres:postgres@localhost:5432/seo_workflow_manager",
        alias="DATABASE_URL",
    )
    direct_url: str | None = Field(default=None, alias="DIRECT_URL")
    google_client_id: str | None = Field(default=None, alias="GOOGLE_CLIENT_ID")
    google_client_secret: str | None = Field(default=None, alias="GOOGLE_CLIENT_SECRET")
    google_oauth_redirect_uri: str = Field(
        default="http://localhost:8000/api/auth/google/callback",
        alias="GOOGLE_OAUTH_REDIRECT_URI",
    )
    google_token_encryption_key: str | None = Field(
        default=None,
        alias="GOOGLE_TOKEN_ENCRYPTION_KEY",
    )
    session_jwt_secret: str | None = Field(default=None, alias="SESSION_JWT_SECRET")
    session_jwt_issuer: str = Field(default="seo-workflow-manager-api", alias="SESSION_JWT_ISSUER")
    session_jwt_audience: str = Field(default="seo-workflow-manager", alias="SESSION_JWT_AUDIENCE")
    session_jwt_ttl_minutes: int = Field(default=60 * 24 * 7, alias="SESSION_JWT_TTL_MINUTES")
    frontend_base_url: str = Field(default="http://localhost:3000", alias="FRONTEND_BASE_URL")

    @cached_property
    def cors_origins(self) -> list[str]:
        return [origin.strip() for origin in self.api_cors_origins.split(",") if origin.strip()]

    @staticmethod
    def normalize_postgres_url(url: str) -> str:
        if url.startswith("postgresql://"):
            return url.replace("postgresql://", "postgresql+psycopg://", 1)

        return url

    @cached_property
    def sqlalchemy_database_url(self) -> str:
        return self.normalize_postgres_url(self.database_url)

    @cached_property
    def sqlalchemy_direct_url(self) -> str:
        return self.normalize_postgres_url(self.direct_url or self.database_url)


settings = Settings()
