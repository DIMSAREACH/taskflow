from collections.abc import Generator
from datetime import timedelta
from uuid import UUID

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.db_base import utc_now
from app.core.rate_limit import reset_rate_limiter
from app.core.security import generate_secure_token, hash_password
from app.modules.audit.models import AuditLog
from app.modules.auth.cookies import REFRESH_COOKIE_NAME
from app.modules.auth.models import UserSession
from app.modules.auth.service import revoke_all_user_sessions
from app.modules.users.models import SystemRole, User


@pytest.fixture(autouse=True)
def _reset_rate_limiter_state() -> Generator[None, None, None]:
    reset_rate_limiter()
    yield
    reset_rate_limiter()


def _create_verified_user(
    db: Session,
    *,
    email: str = "alex@company.com",
    password: str = "SecurePassword2026!",
) -> User:
    now = utc_now()
    user = User(
        email=email,
        full_name="Alex Rivera",
        password_hash=hash_password(password),
        system_role=SystemRole.REGULAR_USER,
        is_active=True,
        email_verified_at=now,
    )
    db.add(user)
    db.commit()
    return user


def _login_user(
    client: TestClient,
    *,
    email: str = "alex@company.com",
    password: str = "SecurePassword2026!",
    user_agent: str = "TaskFlow-Device/1.0",
) -> tuple[str, str, str]:
    """Return (access_token, session_id, raw_refresh_cookie)."""
    client.cookies.clear()
    res = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": password},
        headers={"User-Agent": user_agent},
    )
    assert res.status_code == 200
    body = res.json()
    refresh_cookie = res.cookies.get(REFRESH_COOKIE_NAME)
    assert refresh_cookie is not None
    return body["access_token"], body["session_id"], refresh_cookie


@pytest.mark.integration
def test_refresh_rotates_token_invalidates_prior_session_and_issues_fresh_access_token(
    api_client: TestClient,
    integration_db: Session,
) -> None:
    user = _create_verified_user(integration_db)
    access_1, session_1_id, refresh_1 = _login_user(api_client)

    api_client.cookies.clear()
    refresh_res = api_client.post(
        "/api/v1/auth/refresh",
        cookies={REFRESH_COOKIE_NAME: refresh_1},
    )
    assert refresh_res.status_code == 200
    body = refresh_res.json()
    access_2 = body["access_token"]
    session_2_id = body["session_id"]
    refresh_2 = refresh_res.cookies.get(REFRESH_COOKIE_NAME)

    assert session_2_id != session_1_id
    assert refresh_2 is not None
    assert refresh_2 != refresh_1
    assert "HttpOnly" in refresh_res.headers.get("set-cookie", "")

    session_1 = integration_db.get(UserSession, UUID(session_1_id))
    session_2 = integration_db.get(UserSession, UUID(session_2_id))
    assert session_1 is not None and session_2 is not None
    assert session_1.revoked_at is not None
    assert session_1.replaced_by_session_id == session_2.id
    assert session_2.token_family_id == session_1.token_family_id
    assert session_2.revoked_at is None

    # Old access token is rejected immediately; rotated access token works
    old_me = api_client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {access_1}"})
    assert old_me.status_code == 401
    assert old_me.json()["error"]["code"] == "SESSION_INVALID"

    new_me = api_client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {access_2}"})
    assert new_me.status_code == 200
    assert new_me.json()["id"] == str(user.id)

    audit = integration_db.scalar(
        select(AuditLog).where(
            AuditLog.action == "auth.session_refreshed",
            AuditLog.target_id == session_2.id,
        )
    )
    assert audit is not None


@pytest.mark.integration
def test_refresh_reuse_detection_revokes_entire_session_family_and_clears_cookie(
    api_client: TestClient,
    integration_db: Session,
) -> None:
    _create_verified_user(integration_db)
    _, session_1_id, refresh_1 = _login_user(api_client)

    # Legitimate rotation produces session_2 + refresh_2
    api_client.cookies.clear()
    rot_res = api_client.post(
        "/api/v1/auth/refresh",
        cookies={REFRESH_COOKIE_NAME: refresh_1},
    )
    assert rot_res.status_code == 200
    access_2 = rot_res.json()["access_token"]
    session_2_id = rot_res.json()["session_id"]
    refresh_2 = rot_res.cookies.get(REFRESH_COOKIE_NAME)
    assert refresh_2 is not None

    # Replay the already-rotated refresh_1 -> reuse detection revokes entire family
    api_client.cookies.clear()
    reuse_res = api_client.post(
        "/api/v1/auth/refresh",
        cookies={REFRESH_COOKIE_NAME: refresh_1},
    )
    assert reuse_res.status_code == 401
    assert reuse_res.json()["error"]["code"] == "REFRESH_TOKEN_REUSED"
    assert "max-age=0" in reuse_res.headers.get("set-cookie", "").lower()

    integration_db.expire_all()
    session_2 = integration_db.get(UserSession, UUID(session_2_id))
    assert session_2 is not None
    assert session_2.revoked_at is not None

    # Both the legitimate rotated access token and refresh token are now revoked
    me_res = api_client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {access_2}"})
    assert me_res.status_code == 401

    api_client.cookies.clear()
    follow_refresh = api_client.post(
        "/api/v1/auth/refresh",
        cookies={REFRESH_COOKIE_NAME: refresh_2},
    )
    assert follow_refresh.status_code == 401
    assert follow_refresh.json()["error"]["code"] == "REFRESH_TOKEN_REUSED"

    audit = integration_db.scalar(
        select(AuditLog).where(
            AuditLog.action == "auth.refresh_reuse_detected",
            AuditLog.target_id == UUID(session_1_id),
        )
    )
    assert audit is not None


@pytest.mark.integration
def test_refresh_rejects_missing_unknown_and_expired_tokens_and_clears_cookie(
    api_client: TestClient,
    integration_db: Session,
) -> None:
    _create_verified_user(integration_db)
    _, session_id, raw_refresh = _login_user(api_client)

    api_client.cookies.clear()
    missing_res = api_client.post("/api/v1/auth/refresh")
    assert missing_res.status_code == 401
    assert missing_res.json()["error"]["code"] == "REFRESH_TOKEN_MISSING"

    unknown_res = api_client.post(
        "/api/v1/auth/refresh",
        cookies={REFRESH_COOKIE_NAME: generate_secure_token()},
    )
    assert unknown_res.status_code == 401
    assert unknown_res.json()["error"]["code"] == "SESSION_INVALID"
    assert "max-age=0" in unknown_res.headers.get("set-cookie", "").lower()

    session_row = integration_db.get(UserSession, UUID(session_id))
    assert session_row is not None
    session_row.expires_at = utc_now() - timedelta(minutes=5)
    integration_db.commit()

    api_client.cookies.clear()
    expired_res = api_client.post(
        "/api/v1/auth/refresh",
        cookies={REFRESH_COOKIE_NAME: raw_refresh},
    )
    assert expired_res.status_code == 401
    assert expired_res.json()["error"]["code"] == "SESSION_EXPIRED"
    assert "max-age=0" in expired_res.headers.get("set-cookie", "").lower()


@pytest.mark.integration
def test_logout_revokes_session_clears_cookie_and_blocks_subsequent_use(
    api_client: TestClient,
    integration_db: Session,
) -> None:
    _create_verified_user(integration_db)
    access_token, session_id, raw_refresh = _login_user(api_client)

    api_client.cookies.clear()
    logout_res = api_client.post(
        "/api/v1/auth/logout",
        headers={"Authorization": f"Bearer {access_token}"},
        cookies={REFRESH_COOKIE_NAME: raw_refresh},
    )
    assert logout_res.status_code == 200
    assert "max-age=0" in logout_res.headers.get("set-cookie", "").lower()

    integration_db.expire_all()
    session_row = integration_db.get(UserSession, UUID(session_id))
    assert session_row is not None
    assert session_row.revoked_at is not None

    audit = integration_db.scalar(
        select(AuditLog).where(
            AuditLog.action == "auth.logout",
            AuditLog.target_id == UUID(session_id),
        )
    )
    assert audit is not None

    # Access token and refresh cookie are both invalidated
    assert (
        api_client.get(
            "/api/v1/auth/me", headers={"Authorization": f"Bearer {access_token}"}
        ).status_code
        == 401
    )
    api_client.cookies.clear()
    assert (
        api_client.post(
            "/api/v1/auth/refresh", cookies={REFRESH_COOKIE_NAME: raw_refresh}
        ).status_code
        == 401
    )

    # Idempotent logout without credentials still succeeds cleanly
    api_client.cookies.clear()
    assert api_client.post("/api/v1/auth/logout").status_code == 200


@pytest.mark.integration
def test_logout_revokes_via_refresh_cookie_even_without_valid_bearer(
    api_client: TestClient,
    integration_db: Session,
) -> None:
    _create_verified_user(integration_db)
    _, session_id, raw_refresh = _login_user(api_client)

    api_client.cookies.clear()
    res = api_client.post(
        "/api/v1/auth/logout",
        headers={"Authorization": "Bearer expired-or-invalid-token"},
        cookies={REFRESH_COOKIE_NAME: raw_refresh},
    )
    assert res.status_code == 200

    integration_db.expire_all()
    session_row = integration_db.get(UserSession, UUID(session_id))
    assert session_row is not None
    assert session_row.revoked_at is not None


@pytest.mark.integration
def test_list_sessions_and_logout_all_revoke_every_active_session(
    api_client: TestClient,
    integration_db: Session,
) -> None:
    user = _create_verified_user(integration_db)
    access_1, session_1_id, _ = _login_user(api_client, user_agent="Device-A")
    access_2, session_2_id, _ = _login_user(api_client, user_agent="Device-B")

    sessions_res = api_client.get(
        "/api/v1/auth/sessions",
        headers={"Authorization": f"Bearer {access_2}"},
    )
    assert sessions_res.status_code == 200
    sessions = sessions_res.json()
    assert len(sessions) == 2
    by_id = {item["id"]: item for item in sessions}
    assert by_id[session_2_id]["is_current"] is True
    assert by_id[session_1_id]["is_current"] is False

    logout_all_res = api_client.post(
        "/api/v1/auth/logout-all",
        headers={"Authorization": f"Bearer {access_2}"},
    )
    assert logout_all_res.status_code == 200
    assert logout_all_res.json()["revoked_count"] == 2
    assert "max-age=0" in logout_all_res.headers.get("set-cookie", "").lower()

    assert (
        api_client.get(
            "/api/v1/auth/me", headers={"Authorization": f"Bearer {access_1}"}
        ).status_code
        == 401
    )
    assert (
        api_client.get(
            "/api/v1/auth/me", headers={"Authorization": f"Bearer {access_2}"}
        ).status_code
        == 401
    )

    audit = integration_db.scalar(
        select(AuditLog).where(
            AuditLog.action == "auth.logout_all",
            AuditLog.target_id == user.id,
        )
    )
    assert audit is not None


@pytest.mark.integration
def test_revoke_all_user_sessions_can_preserve_current_session(
    api_client: TestClient,
    integration_db: Session,
) -> None:
    user = _create_verified_user(integration_db)
    access_1, session_1_id, _ = _login_user(api_client, user_agent="Primary")
    access_2, _, _ = _login_user(api_client, user_agent="Secondary")

    revoked = revoke_all_user_sessions(
        integration_db,
        user_id=user.id,
        except_session_id=UUID(session_1_id),
    )
    assert revoked == 1

    assert (
        api_client.get(
            "/api/v1/auth/me", headers={"Authorization": f"Bearer {access_1}"}
        ).status_code
        == 200
    )
    assert (
        api_client.get(
            "/api/v1/auth/me", headers={"Authorization": f"Bearer {access_2}"}
        ).status_code
        == 401
    )
