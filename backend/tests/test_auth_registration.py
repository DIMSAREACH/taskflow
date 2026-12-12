import re
from collections.abc import Generator
from dataclasses import dataclass
from datetime import timedelta
from urllib.parse import parse_qs, urlparse

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.db_base import utc_now
from app.core.email import get_email_sender
from app.core.rate_limit import reset_rate_limiter
from app.core.security import (
    generate_secure_token,
    hash_password,
    hash_token,
    mask_email,
    validate_password_policy,
    verify_password,
)
from app.main import create_app
from app.modules.audit.models import AuditLog
from app.modules.auth.models import AuthToken, AuthTokenType
from app.modules.users.models import User

_URL_RE = re.compile(r"https?://\S+")


@dataclass(frozen=True)
class SentEmail:
    to_email: str
    subject: str
    text_body: str


class SpyEmailSender:
    """In-memory EmailSender test double capturing dispatched emails."""

    def __init__(self) -> None:
        self.sent: list[SentEmail] = []

    def send_email(self, *, to_email: str, subject: str, text_body: str) -> None:
        self.sent.append(SentEmail(to_email=to_email, subject=subject, text_body=text_body))


def _extract_verification_token(email_body: str) -> str:
    match = _URL_RE.search(email_body)
    assert match is not None, f"No verification URL found in email body: {email_body}"
    parsed = urlparse(match.group(0))
    tokens = parse_qs(parsed.query).get("token")
    assert tokens and len(tokens) == 1
    return tokens[0]


@pytest.fixture(autouse=True)
def _reset_rate_limiter_state() -> Generator[None, None, None]:
    reset_rate_limiter()
    yield
    reset_rate_limiter()


@pytest.fixture
def spy_email_sender() -> SpyEmailSender:
    return SpyEmailSender()


@pytest.fixture
def auth_client(
    integration_db: Session, spy_email_sender: SpyEmailSender
) -> Generator[TestClient, None, None]:
    """FastAPI TestClient with migrated SQLite DB and SpyEmailSender."""
    app = create_app()

    def _override_get_db() -> Generator[Session, None, None]:
        yield integration_db

    def _override_email_sender() -> SpyEmailSender:
        return spy_email_sender

    app.dependency_overrides[get_db] = _override_get_db
    app.dependency_overrides[get_email_sender] = _override_email_sender

    with TestClient(app, raise_server_exceptions=False) as client:
        yield client
    app.dependency_overrides.clear()


# ---------------------------------------------------------------------------
# Unit tests: password policy, Argon2id hashing, token hashing, email masking
# ---------------------------------------------------------------------------


@pytest.mark.unit
def test_password_policy_accepts_compliant_password() -> None:
    assert validate_password_policy("TaskFlow2026!") == "TaskFlow2026!"


@pytest.mark.unit
@pytest.mark.parametrize(
    ("candidate", "expected_fragment"),
    [
        ("Short1!a", "at least 12"),
        ("A" * 129 + "a1!", "at most 128"),
        ("alllowercase123!", "uppercase"),
        ("ALLUPPERCASE123!", "lowercase"),
        ("NoDigitsOrSymbols", "number or symbol"),
    ],
)
def test_password_policy_rejects_non_compliant_passwords(
    candidate: str, expected_fragment: str
) -> None:
    with pytest.raises(ValueError, match=expected_fragment):
        validate_password_policy(candidate)


@pytest.mark.unit
def test_argon2_password_hashing_and_verification() -> None:
    hashed = hash_password("StrongPass123!")
    assert hashed.startswith("$argon2id$")
    assert "StrongPass123!" not in hashed
    assert verify_password("StrongPass123!", hashed) is True
    assert verify_password("WrongPass123!", hashed) is False
    assert verify_password("StrongPass123!", "not-a-valid-hash") is False


@pytest.mark.unit
def test_token_generation_hashing_and_email_masking() -> None:
    raw_a = generate_secure_token()
    raw_b = generate_secure_token()
    assert raw_a != raw_b
    assert len(raw_a) >= 32
    assert hash_token(raw_a) == hash_token(raw_a)
    assert len(hash_token(raw_a)) == 64
    assert hash_token(raw_a) != raw_a

    assert mask_email("alex.rivera@company.com") == "al***a@company.com"
    assert mask_email("al@company.com") == "a***@company.com"
    assert mask_email("invalid-email") == "***"


# ---------------------------------------------------------------------------
# Integration tests: registration, email verification, resend, rate limiting
# ---------------------------------------------------------------------------


@pytest.mark.integration
def test_register_creates_unverified_user_hashes_secrets_and_sends_email(
    auth_client: TestClient,
    integration_db: Session,
    spy_email_sender: SpyEmailSender,
) -> None:
    raw_password = "SecurePassword2026!"
    response = auth_client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "  Alex Rivera  ",
            "email": "Alex.Rivera@Company.com",
            "password": raw_password,
        },
    )

    assert response.status_code == 201
    body = response.json()
    assert body["full_name"] == "Alex Rivera"
    assert body["email_masked"] == "al***a@company.com"
    assert body["email_verified"] is False
    assert "verify your address" in body["message"].lower()

    # Verify DB persistence: normalized email, Argon2id password hash, unverified status
    user = integration_db.scalar(select(User).where(User.email == "alex.rivera@company.com"))
    assert user is not None
    assert str(user.id) == body["user_id"]
    assert user.email_verified_at is None
    assert user.password_hash.startswith("$argon2id$")
    assert raw_password not in user.password_hash
    assert verify_password(raw_password, user.password_hash) is True

    # Verify verification email captured and token stored hashed (not plaintext)
    assert len(spy_email_sender.sent) == 1
    sent = spy_email_sender.sent[0]
    assert sent.to_email == "alex.rivera@company.com"
    raw_token = _extract_verification_token(sent.text_body)

    token_row = integration_db.scalar(
        select(AuthToken).where(
            AuthToken.user_id == user.id,
            AuthToken.token_type == AuthTokenType.EMAIL_VERIFICATION,
        )
    )
    assert token_row is not None
    assert token_row.token_hash == hash_token(raw_token)
    assert token_row.token_hash != raw_token
    assert token_row.used_at is None

    # Verify audit event recorded
    audit = integration_db.scalar(
        select(AuditLog).where(
            AuditLog.action == "auth.registered",
            AuditLog.target_id == user.id,
        )
    )
    assert audit is not None
    assert audit.actor_id == user.id


@pytest.mark.integration
def test_register_rejects_invalid_payload_with_validation_envelope(
    auth_client: TestClient,
) -> None:
    response = auth_client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "A",
            "email": "not-an-email",
            "password": "weak",
        },
    )

    assert response.status_code == 422
    payload = response.json()
    assert payload["error"]["code"] == "VALIDATION_ERROR"
    assert isinstance(payload["error"]["details"], list)
    assert len(payload["error"]["details"]) >= 3


@pytest.mark.integration
def test_register_rejects_duplicate_email_case_insensitively(
    auth_client: TestClient,
    spy_email_sender: SpyEmailSender,
) -> None:
    first = auth_client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Alex Rivera",
            "email": "alex@company.com",
            "password": "SecurePassword2026!",
        },
    )
    assert first.status_code == 201

    duplicate = auth_client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Alex Duplicate",
            "email": "ALEX@company.com",
            "password": "AnotherPassword2026!",
        },
    )
    assert duplicate.status_code == 409
    assert duplicate.json()["error"]["code"] == "EMAIL_ALREADY_REGISTERED"
    assert len(spy_email_sender.sent) == 1


@pytest.mark.integration
def test_verify_email_marks_account_verified_and_rejects_reuse(
    auth_client: TestClient,
    integration_db: Session,
    spy_email_sender: SpyEmailSender,
) -> None:
    reg = auth_client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Morgan Lee",
            "email": "morgan@company.com",
            "password": "SecurePassword2026!",
        },
    )
    assert reg.status_code == 201
    raw_token = _extract_verification_token(spy_email_sender.sent[0].text_body)

    verify_res = auth_client.post("/api/v1/auth/verify-email", json={"token": raw_token})
    assert verify_res.status_code == 200
    assert verify_res.json()["verified"] is True

    user = integration_db.scalar(select(User).where(User.email == "morgan@company.com"))
    assert user is not None
    assert user.email_verified_at is not None

    audit = integration_db.scalar(
        select(AuditLog).where(
            AuditLog.action == "auth.email_verified",
            AuditLog.target_id == user.id,
        )
    )
    assert audit is not None

    # Token must be single-use
    replay_res = auth_client.post("/api/v1/auth/verify-email", json={"token": raw_token})
    assert replay_res.status_code == 400
    assert replay_res.json()["error"]["code"] == "INVALID_OR_EXPIRED_TOKEN"


@pytest.mark.integration
def test_verify_email_rejects_expired_and_unknown_tokens(
    auth_client: TestClient,
    integration_db: Session,
    spy_email_sender: SpyEmailSender,
) -> None:
    reg = auth_client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Casey Park",
            "email": "casey@company.com",
            "password": "SecurePassword2026!",
        },
    )
    assert reg.status_code == 201
    raw_token = _extract_verification_token(spy_email_sender.sent[0].text_body)

    # Expire the stored token in DB
    token_row = integration_db.scalar(
        select(AuthToken).where(AuthToken.token_hash == hash_token(raw_token))
    )
    assert token_row is not None
    token_row.expires_at = utc_now() - timedelta(minutes=1)
    integration_db.commit()

    expired_res = auth_client.post("/api/v1/auth/verify-email", json={"token": raw_token})
    assert expired_res.status_code == 400
    assert expired_res.json()["error"]["code"] == "INVALID_OR_EXPIRED_TOKEN"

    unknown_res = auth_client.post(
        "/api/v1/auth/verify-email",
        json={"token": generate_secure_token()},
    )
    assert unknown_res.status_code == 400
    assert unknown_res.json()["error"]["code"] == "INVALID_OR_EXPIRED_TOKEN"


@pytest.mark.integration
def test_resend_verification_enforces_cooldown_and_rotates_token(
    auth_client: TestClient,
    integration_db: Session,
    spy_email_sender: SpyEmailSender,
) -> None:
    reg = auth_client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Jordan Kim",
            "email": "jordan@company.com",
            "password": "SecurePassword2026!",
        },
    )
    assert reg.status_code == 201
    first_token = _extract_verification_token(spy_email_sender.sent[0].text_body)

    # Immediate resend must hit the 60s per-account cooldown
    cooldown_res = auth_client.post(
        "/api/v1/auth/resend-verification",
        json={"email": "jordan@company.com"},
    )
    assert cooldown_res.status_code == 429
    assert cooldown_res.json()["error"]["code"] == "RESEND_COOLDOWN_ACTIVE"

    # Age the previous token past the 60s cooldown
    first_token_row = integration_db.scalar(
        select(AuthToken).where(AuthToken.token_hash == hash_token(first_token))
    )
    assert first_token_row is not None
    first_token_row.created_at = utc_now() - timedelta(seconds=65)
    integration_db.commit()

    resend_res = auth_client.post(
        "/api/v1/auth/resend-verification",
        json={"email": "jordan@company.com"},
    )
    assert resend_res.status_code == 200
    assert resend_res.json()["cooldown_seconds"] == 60
    assert len(spy_email_sender.sent) == 2

    second_token = _extract_verification_token(spy_email_sender.sent[1].text_body)
    assert second_token != first_token

    # Old token is now invalidated; new token verifies the account
    old_verify = auth_client.post("/api/v1/auth/verify-email", json={"token": first_token})
    assert old_verify.status_code == 400
    assert old_verify.json()["error"]["code"] == "INVALID_OR_EXPIRED_TOKEN"

    new_verify = auth_client.post("/api/v1/auth/verify-email", json={"token": second_token})
    assert new_verify.status_code == 200
    assert new_verify.json()["verified"] is True

    user = integration_db.scalar(select(User).where(User.email == "jordan@company.com"))
    assert user is not None
    resent_audit = integration_db.scalar(
        select(AuditLog).where(
            AuditLog.action == "auth.verification_resent",
            AuditLog.target_id == user.id,
        )
    )
    assert resent_audit is not None


@pytest.mark.integration
def test_resend_verification_is_non_revealing_for_unknown_and_verified_emails(
    auth_client: TestClient,
    spy_email_sender: SpyEmailSender,
) -> None:
    unknown_res = auth_client.post(
        "/api/v1/auth/resend-verification",
        json={"email": "nobody@company.com"},
    )
    assert unknown_res.status_code == 200
    assert len(spy_email_sender.sent) == 0

    reg = auth_client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Taylor Chen",
            "email": "taylor@company.com",
            "password": "SecurePassword2026!",
        },
    )
    assert reg.status_code == 201
    token = _extract_verification_token(spy_email_sender.sent[0].text_body)
    assert auth_client.post("/api/v1/auth/verify-email", json={"token": token}).status_code == 200

    verified_resend = auth_client.post(
        "/api/v1/auth/resend-verification",
        json={"email": "taylor@company.com"},
    )
    assert verified_resend.status_code == 200
    assert len(spy_email_sender.sent) == 1


@pytest.mark.integration
def test_register_rate_limit_blocks_excessive_requests(auth_client: TestClient) -> None:
    for idx in range(5):
        res = auth_client.post(
            "/api/v1/auth/register",
            json={
                "full_name": f"User Number {idx}",
                "email": f"user{idx}@company.com",
                "password": "SecurePassword2026!",
            },
        )
        assert res.status_code == 201

    blocked = auth_client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "User Blocked",
            "email": "user5@company.com",
            "password": "SecurePassword2026!",
        },
    )
    assert blocked.status_code == 429
    assert blocked.json()["error"]["code"] == "RATE_LIMITED"
