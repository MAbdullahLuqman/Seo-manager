from functools import cached_property

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    api_cors_origins: str = Field(
        default="http://localhost:3000,http://localhost:5173",
        alias="API_CORS_ORIGINS",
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
    environment: str = Field(default="development", alias="ENVIRONMENT")
    cron_secret: str | None = Field(default=None, alias="CRON_SECRET")
    admin_emails: str = Field(default="", alias="ADMIN_EMAILS")

    @cached_property
    def cors_origins(self) -> list[str]:
        return [origin.strip() for origin in self.api_cors_origins.split(",") if origin.strip()]

    @cached_property
    def admin_email_set(self) -> set[str]:
        return {email.strip().lower() for email in self.admin_emails.split(",") if email.strip()}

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

    @cached_property
    def is_production(self) -> bool:
        return self.environment.lower() == "production"

    def validate_production_secrets(self) -> None:
        if not self.is_production:
            return

        if "*" in self.cors_origins:
            raise RuntimeError("API_CORS_ORIGINS cannot contain '*' in production.")

        missing = [
            name
            for name, value in (
                ("DATABASE_URL", self.database_url),
                ("GOOGLE_CLIENT_ID", self.google_client_id),
                ("GOOGLE_CLIENT_SECRET", self.google_client_secret),
                ("GOOGLE_TOKEN_ENCRYPTION_KEY", self.google_token_encryption_key),
                ("SESSION_JWT_SECRET", self.session_jwt_secret),
            )
            if not value
        ]
        if missing:
            raise RuntimeError(f"Missing required production settings: {', '.join(missing)}")


settings = Settings()
settings.validate_production_secrets()
