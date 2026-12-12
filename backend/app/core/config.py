import json
from functools import lru_cache
from typing import Annotated, Any, Literal, Self

from pydantic import Field, SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict

_DEV_DATABASE_URL = "postgresql+psycopg://taskflow:taskflow_dev_change_me@localhost:5432/taskflow"
_DEV_SECRET_KEY = "dev-only-insecure-secret-key-change-in-production-32chars"  # noqa: S105

EnvironmentName = Literal["development", "test", "staging", "production"]
LogLevelName = Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]
SameSitePolicy = Literal["lax", "strict", "none"]
EmailProviderName = Literal["console", "smtp"]


class Settings(BaseSettings):
    """Validated runtime configuration for the TaskFlow backend."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = Field(default="TaskFlow API", min_length=1)
    app_version: str = Field(default="0.1.0", min_length=1)
    environment: EnvironmentName = "development"
    log_level: LogLevelName = "INFO"

    database_url: SecretStr = Field(default=SecretStr(_DEV_DATABASE_URL))
    redis_url: str = Field(default="redis://localhost:6379/0")
    secret_key: SecretStr = Field(default=SecretStr(_DEV_SECRET_KEY))

    access_token_expire_minutes: int = Field(default=15, ge=5, le=60)
    refresh_token_expire_days: int = Field(default=7, ge=1, le=30)
    cookie_secure: bool = False
    cookie_samesite: SameSitePolicy = "lax"

    cors_origins: Annotated[list[str], NoDecode] = Field(
        default_factory=lambda: ["http://localhost:5173"]
    )

    email_provider: EmailProviderName = "console"
    smtp_host: str | None = None
    smtp_port: int = Field(default=587, ge=1, le=65535)
    smtp_username: str | None = None
    smtp_password: SecretStr | None = None
    email_from: str = Field(default="noreply@taskflow.local", min_length=3)

    @field_validator("cors_origins", mode="before")
    @classmethod
    def parse_cors_origins(cls, value: Any) -> Any:
        if isinstance(value, str):
            stripped = value.strip()
            if not stripped:
                empty_origins: list[str] = []
                return empty_origins
            if stripped.startswith("["):
                parsed = json.loads(stripped)
                if not isinstance(parsed, list):
                    raise ValueError("CORS_ORIGINS JSON value must be a list of origin URLs.")
                return parsed
            return [item.strip() for item in stripped.split(",") if item.strip()]
        return value

    @field_validator("cors_origins")
    @classmethod
    def validate_cors_origins(cls, origins: list[str]) -> list[str]:
        for origin in origins:
            if origin == "*":
                raise ValueError("Wildcard '*' is not allowed in CORS_ORIGINS.")
            if not (origin.startswith("http://") or origin.startswith("https://")):
                raise ValueError(f"CORS origin must start with http:// or https://: {origin}")
        return origins

    @field_validator("redis_url")
    @classmethod
    def validate_redis_url(cls, value: str) -> str:
        if not (value.startswith("redis://") or value.startswith("rediss://")):
            raise ValueError("REDIS_URL must start with redis:// or rediss://.")
        return value

    @model_validator(mode="after")
    def validate_security_invariants(self) -> Self:
        db_url = self.database_url.get_secret_value()
        allowed_db_prefixes: tuple[str, ...] = ("postgresql://", "postgresql+psycopg://")
        if self.environment == "test":
            allowed_db_prefixes = (*allowed_db_prefixes, "sqlite://")
        if not db_url.startswith(allowed_db_prefixes):
            raise ValueError(
                "DATABASE_URL must use a supported PostgreSQL scheme "
                "(or sqlite:// in test environment)."
            )

        secret = self.secret_key.get_secret_value()
        if len(secret) < 32:
            raise ValueError("SECRET_KEY must be at least 32 characters long.")

        if self.environment in ("staging", "production"):
            if secret == _DEV_SECRET_KEY:
                raise ValueError("SECRET_KEY must not use the development default in staging/prod.")
            if db_url == _DEV_DATABASE_URL:
                raise ValueError(
                    "DATABASE_URL must not use the development default in staging/prod."
                )
            if not self.cookie_secure:
                raise ValueError("COOKIE_SECURE must be true in staging and production.")
            if not self.cors_origins:
                raise ValueError("CORS_ORIGINS must define at least one origin in staging/prod.")

        if self.cookie_samesite == "none" and not self.cookie_secure:
            raise ValueError("COOKIE_SECURE must be true when COOKIE_SAMESITE is 'none'.")

        if self.email_provider == "smtp" and not (self.smtp_host and self.smtp_host.strip()):
            raise ValueError("SMTP_HOST is required when EMAIL_PROVIDER is 'smtp'.")

        return self


@lru_cache
def get_settings() -> Settings:
    """Return cached validated application settings."""
    return Settings()
