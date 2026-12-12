import pytest
from pydantic import SecretStr, ValidationError
from pydantic_settings import SettingsConfigDict

from app.core.config import Settings

PROD_SECRET = "a-real-production-secret-key-with-plenty-of-entropy-123456"  # noqa: S105
PROD_DB_URL = "postgresql+psycopg://app_user:strong_pass@db.internal:5432/taskflow"


class IsolatedSettings(Settings):
    """Settings subclass that ignores any local .env file during unit tests."""

    model_config = SettingsConfigDict(env_file=None, extra="ignore")


@pytest.fixture(autouse=True)
def clean_settings_env(monkeypatch: pytest.MonkeyPatch) -> None:
    """Clear ambient CI/shell settings env vars so config tests remain deterministic."""
    for var in (
        "ENVIRONMENT",
        "LOG_LEVEL",
        "DATABASE_URL",
        "REDIS_URL",
        "SECRET_KEY",
        "ACCESS_TOKEN_EXPIRE_MINUTES",
        "REFRESH_TOKEN_EXPIRE_DAYS",
        "COOKIE_SECURE",
        "COOKIE_SAMESITE",
        "CORS_ORIGINS",
        "EMAIL_PROVIDER",
        "SMTP_HOST",
    ):
        monkeypatch.delenv(var, raising=False)


def test_default_development_settings_are_valid() -> None:
    settings = IsolatedSettings()

    assert settings.environment == "development"
    assert settings.access_token_expire_minutes == 15
    assert settings.refresh_token_expire_days == 7
    assert settings.cors_origins == ["http://localhost:5173"]


def test_secret_fields_are_masked_in_repr() -> None:
    settings = IsolatedSettings(
        secret_key=SecretStr(PROD_SECRET),
        database_url=SecretStr(PROD_DB_URL),
    )
    serialized = repr(settings)

    assert PROD_SECRET not in serialized
    assert "strong_pass" not in serialized


def test_production_settings_valid_when_hardened() -> None:
    settings = IsolatedSettings(
        environment="production",
        database_url=SecretStr(PROD_DB_URL),
        redis_url="rediss://redis.internal:6379/0",
        secret_key=SecretStr(PROD_SECRET),
        cookie_secure=True,
        cors_origins=["https://app.taskflow.example"],
    )

    assert settings.environment == "production"
    assert settings.cookie_secure is True


def test_production_rejects_default_secret_key() -> None:
    with pytest.raises(ValidationError, match="SECRET_KEY"):
        IsolatedSettings(
            environment="production",
            database_url=SecretStr(PROD_DB_URL),
            cookie_secure=True,
            cors_origins=["https://app.taskflow.example"],
        )


def test_staging_rejects_default_database_url() -> None:
    with pytest.raises(ValidationError, match="DATABASE_URL"):
        IsolatedSettings(
            environment="staging",
            secret_key=SecretStr(PROD_SECRET),
            cookie_secure=True,
            cors_origins=["https://staging.taskflow.example"],
        )


def test_production_requires_secure_cookies() -> None:
    with pytest.raises(ValidationError, match="COOKIE_SECURE"):
        IsolatedSettings(
            environment="production",
            database_url=SecretStr(PROD_DB_URL),
            secret_key=SecretStr(PROD_SECRET),
            cookie_secure=False,
            cors_origins=["https://app.taskflow.example"],
        )


def test_short_secret_key_rejected() -> None:
    with pytest.raises(ValidationError, match="32 characters"):
        IsolatedSettings(
            secret_key=SecretStr("too-short"),
        )


def test_cors_origins_parses_comma_separated_and_json_env_vars(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("CORS_ORIGINS", "http://localhost:5173, https://taskflow.local")
    csv_settings = IsolatedSettings()
    assert csv_settings.cors_origins == ["http://localhost:5173", "https://taskflow.local"]

    monkeypatch.setenv("CORS_ORIGINS", '["http://localhost:5173", "https://app.taskflow.local"]')
    json_settings = IsolatedSettings()
    assert json_settings.cors_origins == ["http://localhost:5173", "https://app.taskflow.local"]

    monkeypatch.delenv("CORS_ORIGINS")
    with pytest.raises(ValidationError, match="Wildcard"):
        IsolatedSettings(cors_origins=["*"])


def test_invalid_database_and_redis_schemes_rejected() -> None:
    with pytest.raises(ValidationError, match="DATABASE_URL"):
        IsolatedSettings(
            environment="development",
            database_url=SecretStr("sqlite:///./local.db"),
        )

    test_settings = IsolatedSettings(
        environment="test",
        database_url=SecretStr("sqlite:///:memory:"),
    )
    assert test_settings.environment == "test"

    with pytest.raises(ValidationError, match="REDIS_URL"):
        IsolatedSettings(
            redis_url="http://localhost:6379",
        )


def test_smtp_provider_requires_host() -> None:
    with pytest.raises(ValidationError, match="SMTP_HOST"):
        IsolatedSettings(
            email_provider="smtp",
            smtp_host="",
        )


def test_samesite_none_requires_secure_cookie() -> None:
    with pytest.raises(ValidationError, match="COOKIE_SECURE"):
        IsolatedSettings(
            cookie_samesite="none",
            cookie_secure=False,
        )
