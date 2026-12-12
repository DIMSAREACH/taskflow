from collections.abc import Generator
from datetime import timedelta
from uuid import uuid4

import jwt
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.db_base import utc_now
from app.core.errors import UnauthorizedError
from app.core.rate_limit import reset_rate_limiter
from app.core.security import (
    JWT_ALGORITHM,
    create_access_token,
    decode_access_token,
    hash_password,
    hash_token,
)
from app.modules.audit.models import AuditLog
from app.modules.auth.cookies import REFRESH_COOKIE_NAME
from app.modules.auth.models import UserSession
from app.modules.users.models import SystemRole, User


@pytest.fixture(autouse=True)
def _reset_rate_limiter_state() -> Generator[None, None, None]:
    reset_rate_limiter()
    yield
    reset_rate_limiter()


def _create_account(
    db: Session,
    *,
    email: str,
    password: str,
    full_name: str = "Alex Rivera",
    verified: bool = True,
    is_active: bool = True,
    deleted: bool = False,
) -> User:
    now = utc_now()
    user = User(
        email=email.strip().lower(),
        full_name=full_name,
        password_hash=hash_password(password),
        system_role=SystemRole.REGULAR_USER,
        is_active=is_active,
        email_verified_at=now if verified else None,
        deleted_at=now if deleted else None,
    )
    db.add(user)
    db.commit()
    return user


# ---------------------------------------------------------------------------
# Unit tests: JWT access token signing & claim validation (DEC-010)
# ---------------------------------------------------------------------------


@pytest.mark.unit
def test_create_and_decode_access_token_round_trip() -> None:
    user_id = uuid4()
    session_id = uuid4()
    token, expires_in = create_access_token(
        user_id=user_id,
        system_role=SystemRole.REGULAR_USER.value,
        session_id=session_id,
    )
    assert expires_in == get_settings().access_token_expire_minutes * 60

    claims = decode_access_token(token)
    assert claims.user_id == user_id
    assert claims.session_id == session_id
    assert claims.system_role == SystemRole.REGULAR_USER.value
    assert claims.expires_at - claims.issued_at == expires_in


@pytest.mark.unit
def test_decode_access_token_rejects_tampered_expired_and_incomplete_tokens() -> None:
    settings = get_settings()
    now = utc_now()

    # Wrong signing secret
    wrong_secret_token = jwt.encode(
        {
            "sub": str(uuid4()),
            "sys_role": "regular_user",
            "sid": str(uuid4()),
            "iat": int(now.timestamp()),
            "exp": int((now + timedelta(minutes=15)).timestamp()),
        },
        "a-completely-different-secret-key-at-least-32-bytes",
        algorithm=JWT_ALGORITHM,
    )
    with pytest.raises(UnauthorizedError) as exc_wrong:
        decode_access_token(wrong_secret_token)
    assert exc_wrong.value.code == "INVALID_ACCESS_TOKEN"

    # Expired token
    expired_token = jwt.encode(
        {
            "sub": str(uuid4()),
            "sys_role": "regular_user",
            "sid": str(uuid4()),
            "iat": int((now - timedelta(minutes=30)).timestamp()),
            "exp": int((now - timedelta(minutes=5)).timestamp()),
        },
        settings.secret_key.get_secret_value(),
        algorithm=JWT_ALGORITHM,
    )
    with pytest.raises(UnauthorizedError) as exc_expired:
        decode_access_token(expired_token)
    assert exc_expired.value.code == "INVALID_ACCESS_TOKEN"

    # Missing required sid claim
    missing_sid_token = jwt.encode(
        {
            "sub": str(uuid4()),
            "sys_role": "regular_user",
            "iat": int(now.timestamp()),
            "exp": int((now + timedelta(minutes=15)).timestamp()),
        },
        settings.secret_key.get_secret_value(),
        algorithm=JWT_ALGORITHM,
    )
    with pytest.raises(UnauthorizedError) as exc_missing:
        decode_access_token(missing_sid_token)
    assert exc_missing.value.code == "INVALID_ACCESS_TOKEN"


# ---------------------------------------------------------------------------
# Integration tests: login, session creation, HttpOnly cookie, /auth/me, limits
# ---------------------------------------------------------------------------


@pytest.mark.integration
def test_login_succeeds_creates_session_sets_httponly_cookie_and_authorizes_me(
    api_client: TestClient,
    integration_db: Session,
) -> None:
    password = "SecurePassword2026!"
    user = _create_account(integration_db, email="alex@company.com", password=password)

    response = api_client.post(
        "/api/v1/auth/login",
        json={"email": "ALEX@company.com", "password": password},
        headers={"User-Agent": "TaskFlow-Test-Agent/1.0"},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["token_type"] == "bearer"
    assert body["expires_in"] == 900
    assert body["user"]["id"] == str(user.id)
    assert body["user"]["email"] == "alex@company.com"
    assert body["user"]["email_verified"] is True

    # Verify HttpOnly refresh cookie attributes (DEC-010)
    set_cookie_header = response.headers.get("set-cookie", "")
    assert f"{REFRESH_COOKIE_NAME}=" in set_cookie_header
    assert "HttpOnly" in set_cookie_header
    assert "Path=/api/v1/auth" in set_cookie_header
    assert "samesite=lax" in set_cookie_header.lower()

    raw_refresh_cookie = response.cookies.get(REFRESH_COOKIE_NAME)
    assert raw_refresh_cookie is not None

    # Verify UserSession persisted with hashed refresh token (not plaintext)
    session_row = integration_db.scalar(select(UserSession).where(UserSession.user_id == user.id))
    assert session_row is not None
    assert str(session_row.id) == body["session_id"]
    assert session_row.refresh_token_hash == hash_token(raw_refresh_cookie)
    assert session_row.refresh_token_hash != raw_refresh_cookie
    assert session_row.revoked_at is None
    assert session_row.user_agent == "TaskFlow-Test-Agent/1.0"

    # Verify audit event recorded
    audit = integration_db.scalar(
        select(AuditLog).where(
            AuditLog.action == "auth.login_succeeded",
            AuditLog.target_id == session_row.id,
        )
    )
    assert audit is not None
    assert audit.actor_id == user.id

    # Verify access token authorizes GET /api/v1/auth/me
    me_res = api_client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {body['access_token']}"},
    )
    assert me_res.status_code == 200
    me_body = me_res.json()
    assert me_body["id"] == str(user.id)
    assert me_body["email"] == "alex@company.com"
    assert me_body["full_name"] == "Alex Rivera"


@pytest.mark.integration
def test_login_rejects_wrong_password_and_unknown_email_safely(
    api_client: TestClient,
    integration_db: Session,
) -> None:
    user = _create_account(
        integration_db,
        email="morgan@company.com",
        password="SecurePassword2026!",
    )

    unknown_res = api_client.post(
        "/api/v1/auth/login",
        json={"email": "does-not-exist@company.com", "password": "SomePassword2026!"},
    )
    wrong_pw_res = api_client.post(
        "/api/v1/auth/login",
        json={"email": "morgan@company.com", "password": "WrongPassword2026!"},
    )

    assert unknown_res.status_code == 401
    assert wrong_pw_res.status_code == 401
    assert unknown_res.json()["error"]["code"] == "INVALID_CREDENTIALS"
    assert wrong_pw_res.json()["error"]["code"] == "INVALID_CREDENTIALS"
    assert unknown_res.json()["error"]["message"] == wrong_pw_res.json()["error"]["message"]
    assert REFRESH_COOKIE_NAME not in wrong_pw_res.cookies

    audit = integration_db.scalar(
        select(AuditLog).where(
            AuditLog.action == "auth.login_failed",
            AuditLog.target_id == user.id,
        )
    )
    assert audit is not None


@pytest.mark.integration
def test_login_blocks_unverified_account_only_after_password_check(
    api_client: TestClient,
    integration_db: Session,
) -> None:
    password = "SecurePassword2026!"
    _create_account(
        integration_db,
        email="unverified@company.com",
        password=password,
        verified=False,
    )

    # Wrong password must still return generic 401 (no email/verification enumeration)
    wrong_pw = api_client.post(
        "/api/v1/auth/login",
        json={"email": "unverified@company.com", "password": "WrongPassword2026!"},
    )
    assert wrong_pw.status_code == 401
    assert wrong_pw.json()["error"]["code"] == "INVALID_CREDENTIALS"

    # Correct password on unverified account returns structured 403 EMAIL_NOT_VERIFIED
    unverified_res = api_client.post(
        "/api/v1/auth/login",
        json={"email": "unverified@company.com", "password": password},
    )
    assert unverified_res.status_code == 403
    assert unverified_res.json()["error"]["code"] == "EMAIL_NOT_VERIFIED"
    assert REFRESH_COOKIE_NAME not in unverified_res.cookies


@pytest.mark.integration
def test_login_blocks_inactive_and_soft_deleted_accounts(
    api_client: TestClient,
    integration_db: Session,
) -> None:
    password = "SecurePassword2026!"
    _create_account(
        integration_db,
        email="inactive@company.com",
        password=password,
        is_active=False,
    )
    _create_account(
        integration_db,
        email="deleted@company.com",
        password=password,
        deleted=True,
    )

    inactive_res = api_client.post(
        "/api/v1/auth/login",
        json={"email": "inactive@company.com", "password": password},
    )
    assert inactive_res.status_code == 403
    assert inactive_res.json()["error"]["code"] == "ACCOUNT_INACTIVE"

    deleted_res = api_client.post(
        "/api/v1/auth/login",
        json={"email": "deleted@company.com", "password": password},
    )
    assert deleted_res.status_code == 401
    assert deleted_res.json()["error"]["code"] == "INVALID_CREDENTIALS"


@pytest.mark.integration
def test_me_endpoint_rejects_missing_invalid_revoked_and_expired_sessions(
    api_client: TestClient,
    integration_db: Session,
) -> None:
    assert api_client.get("/api/v1/auth/me").status_code == 401

    bad_jwt = api_client.get(
        "/api/v1/auth/me",
        headers={"Authorization": "Bearer not-a-real-jwt"},
    )
    assert bad_jwt.status_code == 401
    assert bad_jwt.json()["error"]["code"] == "INVALID_ACCESS_TOKEN"

    password = "SecurePassword2026!"
    user = _create_account(integration_db, email="session@company.com", password=password)
    login_res = api_client.post(
        "/api/v1/auth/login",
        json={"email": "session@company.com", "password": password},
    )
    assert login_res.status_code == 200
    token = login_res.json()["access_token"]

    # Revoke server-side session -> access token immediately rejected
    session_row = integration_db.scalar(select(UserSession).where(UserSession.user_id == user.id))
    assert session_row is not None
    session_row.revoked_at = utc_now()
    integration_db.commit()

    revoked_res = api_client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert revoked_res.status_code == 401
    assert revoked_res.json()["error"]["code"] == "SESSION_INVALID"

    # Un-revoke but expire session -> still rejected
    session_row.revoked_at = None
    session_row.expires_at = utc_now() - timedelta(minutes=1)
    integration_db.commit()

    expired_res = api_client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert expired_res.status_code == 401
    assert expired_res.json()["error"]["code"] == "SESSION_INVALID"


@pytest.mark.integration
def test_login_rate_limiting_enforces_per_email_and_per_ip_limits(
    api_client: TestClient,
    integration_db: Session,
) -> None:
    _create_account(
        integration_db,
        email="ratelimit@company.com",
        password="SecurePassword2026!",
    )

    # 5 attempts allowed per email per minute; 6th blocked with 429
    for _ in range(5):
        res = api_client.post(
            "/api/v1/auth/login",
            json={"email": "ratelimit@company.com", "password": "WrongPassword2026!"},
        )
        assert res.status_code == 401

    email_limited = api_client.post(
        "/api/v1/auth/login",
        json={"email": "ratelimit@company.com", "password": "WrongPassword2026!"},
    )
    assert email_limited.status_code == 429
    assert email_limited.json()["error"]["code"] == "RATE_LIMITED"

    # Reset and verify 10 attempts/min per IP across distinct emails
    reset_rate_limiter()
    for idx in range(10):
        res = api_client.post(
            "/api/v1/auth/login",
            json={"email": f"distinct{idx}@company.com", "password": "WrongPassword2026!"},
        )
        assert res.status_code == 401

    ip_limited = api_client.post(
        "/api/v1/auth/login",
        json={"email": "distinct10@company.com", "password": "WrongPassword2026!"},
    )
    assert ip_limited.status_code == 429
    assert ip_limited.json()["error"]["code"] == "RATE_LIMITED"
