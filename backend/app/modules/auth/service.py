from datetime import UTC, datetime, timedelta
from urllib.parse import urlencode
from uuid import UUID, uuid4

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.db_base import utc_now
from app.core.email import EmailSender
from app.core.errors import (
    BadRequestError,
    ConflictError,
    ForbiddenError,
    RateLimitedError,
    UnauthorizedError,
)
from app.core.security import (
    create_access_token,
    generate_secure_token,
    hash_password,
    hash_token,
    mask_email,
    verify_dummy_password,
    verify_password,
)
from app.modules.audit.service import record_audit_event
from app.modules.auth.models import AuthToken, AuthTokenType, UserSession
from app.modules.auth.repository import (
    AuthTokenRepository,
    UserAccountRepository,
    UserSessionRepository,
)
from app.modules.auth.schemas import (
    AuthUserResponse,
    LoginRequest,
    LoginResponse,
    LogoutAllResponse,
    LogoutResponse,
    RegisterRequest,
    RegisterResponse,
    ResendVerificationRequest,
    ResendVerificationResponse,
    SessionInfoResponse,
    VerifyEmailResponse,
)
from app.modules.users.models import SystemRole, User

EMAIL_VERIFICATION_TTL_HOURS = 24
VERIFICATION_RESEND_COOLDOWN_SECONDS = 60
_INVALID_CREDENTIALS_MSG = "Invalid email or password."


def _ensure_utc(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=UTC)
    return value.astimezone(UTC)


def _build_verification_url(raw_token: str) -> str:
    settings = get_settings()
    base_origin = settings.cors_origins[0] if settings.cors_origins else "http://localhost:5173"
    query = urlencode({"token": raw_token})
    return f"{base_origin.rstrip('/')}/verify-email?{query}"


def _send_verification_email(
    email_sender: EmailSender, *, to_email: str, full_name: str, raw_token: str
) -> None:
    verify_url = _build_verification_url(raw_token)
    body = (
        f"Hi {full_name},\n\n"
        "Welcome to TaskFlow! Please verify your email address by opening the link below:\n\n"
        f"{verify_url}\n\n"
        f"This verification link expires in {EMAIL_VERIFICATION_TTL_HOURS} hours.\n"
        "If you did not create a TaskFlow account, you can safely ignore this email."
    )
    email_sender.send_email(
        to_email=to_email,
        subject="Verify your TaskFlow email address",
        text_body=body,
    )


def to_auth_user_response(user: User) -> AuthUserResponse:
    """Serialize a User ORM entity into the public authenticated user summary."""
    return AuthUserResponse(
        id=user.id,
        email=user.email,
        full_name=user.full_name,
        system_role=user.system_role.value,
        email_verified=user.email_verified_at is not None,
        timezone=user.timezone,
        avatar_url=user.avatar_url,
    )


def register_user(
    db: Session,
    *,
    payload: RegisterRequest,
    email_sender: EmailSender,
    ip_address: str | None = None,
) -> RegisterResponse:
    """Register a new unverified user, issue a 24h verification token, and audit the event."""
    user_repo = UserAccountRepository(db)
    token_repo = AuthTokenRepository(db)

    existing = user_repo.get_by_email(payload.email)
    if existing is not None:
        raise ConflictError(
            "An account with this email address already exists.",
            code="EMAIL_ALREADY_REGISTERED",
        )

    now = utc_now()
    user = User(
        email=payload.email,
        full_name=payload.full_name,
        password_hash=hash_password(payload.password),
        system_role=SystemRole.REGULAR_USER,
        is_active=True,
        email_verified_at=None,
    )
    user_repo.add(user)
    user_repo.flush()

    raw_token = generate_secure_token()
    verification_token = AuthToken(
        user_id=user.id,
        token_type=AuthTokenType.EMAIL_VERIFICATION,
        token_hash=hash_token(raw_token),
        expires_at=now + timedelta(hours=EMAIL_VERIFICATION_TTL_HOURS),
        created_at=now,
    )
    token_repo.add(verification_token)

    record_audit_event(
        db,
        action="auth.registered",
        target_type="user",
        actor_id=user.id,
        target_id=user.id,
        ip_address=ip_address,
        metadata={"email_verified": False},
    )
    db.commit()

    _send_verification_email(
        email_sender,
        to_email=user.email,
        full_name=user.full_name,
        raw_token=raw_token,
    )

    return RegisterResponse(
        user_id=user.id,
        email_masked=mask_email(user.email),
        full_name=user.full_name,
        email_verified=False,
        message="Account created. Please check your email to verify your address.",
    )


def verify_email(
    db: Session,
    *,
    raw_token: str,
    ip_address: str | None = None,
) -> VerifyEmailResponse:
    """Verify a user's email address using a valid, single-use, unexpired token (DEC-009)."""
    token_repo = AuthTokenRepository(db)
    user_repo = UserAccountRepository(db)

    now = utc_now()
    token_record = token_repo.get_by_hash(
        token_hash=hash_token(raw_token),
        token_type=AuthTokenType.EMAIL_VERIFICATION,
    )
    if (
        token_record is None
        or token_record.used_at is not None
        or _ensure_utc(token_record.expires_at) <= now
    ):
        raise BadRequestError(
            "Verification link is invalid or has expired.",
            code="INVALID_OR_EXPIRED_TOKEN",
        )

    user = user_repo.get_by_id(token_record.user_id)
    if user is None or not user.is_active or user.deleted_at is not None:
        raise BadRequestError(
            "Verification link is invalid or has expired.",
            code="INVALID_OR_EXPIRED_TOKEN",
        )

    token_record.used_at = now
    if user.email_verified_at is None:
        user.email_verified_at = now

    record_audit_event(
        db,
        action="auth.email_verified",
        target_type="user",
        actor_id=user.id,
        target_id=user.id,
        ip_address=ip_address,
    )
    db.commit()

    return VerifyEmailResponse(
        verified=True,
        message="Your email address has been verified. You can now sign in.",
    )


def resend_verification_email(
    db: Session,
    *,
    payload: ResendVerificationRequest,
    email_sender: EmailSender,
    ip_address: str | None = None,
) -> ResendVerificationResponse:
    """Re-issue a verification token with 60s cooldown and non-revealing behavior (DEC-009)."""
    generic_response = ResendVerificationResponse(
        message=(
            "If an unverified account exists for that email, a verification link has been sent."
        ),
        cooldown_seconds=VERIFICATION_RESEND_COOLDOWN_SECONDS,
    )

    user_repo = UserAccountRepository(db)
    token_repo = AuthTokenRepository(db)

    user = user_repo.get_by_email(payload.email)
    if (
        user is None
        or not user.is_active
        or user.deleted_at is not None
        or user.email_verified_at is not None
    ):
        return generic_response

    now = utc_now()
    latest = token_repo.get_latest_for_user(
        user_id=user.id,
        token_type=AuthTokenType.EMAIL_VERIFICATION,
    )
    if latest is not None:
        elapsed = (now - _ensure_utc(latest.created_at)).total_seconds()
        if elapsed < VERIFICATION_RESEND_COOLDOWN_SECONDS:
            remaining = max(1, int(VERIFICATION_RESEND_COOLDOWN_SECONDS - elapsed))
            raise RateLimitedError(
                f"Please wait {remaining} seconds before requesting another verification email.",
                code="RESEND_COOLDOWN_ACTIVE",
            )

    token_repo.invalidate_unused_for_user(
        user_id=user.id,
        token_type=AuthTokenType.EMAIL_VERIFICATION,
        used_at=now,
    )
    raw_token = generate_secure_token()
    token_repo.add(
        AuthToken(
            user_id=user.id,
            token_type=AuthTokenType.EMAIL_VERIFICATION,
            token_hash=hash_token(raw_token),
            expires_at=now + timedelta(hours=EMAIL_VERIFICATION_TTL_HOURS),
            created_at=now,
        )
    )
    record_audit_event(
        db,
        action="auth.verification_resent",
        target_type="user",
        actor_id=user.id,
        target_id=user.id,
        ip_address=ip_address,
    )
    db.commit()

    _send_verification_email(
        email_sender,
        to_email=user.email,
        full_name=user.full_name,
        raw_token=raw_token,
    )
    return generic_response


def authenticate_user(
    db: Session,
    *,
    payload: LoginRequest,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> tuple[LoginResponse, str]:
    """Authenticate credentials, enforce verification/active rules, and create a session."""
    user_repo = UserAccountRepository(db)
    session_repo = UserSessionRepository(db)

    user = user_repo.get_by_email(payload.email)
    if user is None or user.deleted_at is not None:
        verify_dummy_password(payload.password)
        raise UnauthorizedError(_INVALID_CREDENTIALS_MSG, code="INVALID_CREDENTIALS")

    if not verify_password(payload.password, user.password_hash):
        record_audit_event(
            db,
            action="auth.login_failed",
            target_type="user",
            actor_id=user.id,
            target_id=user.id,
            ip_address=ip_address,
            metadata={"reason": "invalid_password"},
        )
        db.commit()
        raise UnauthorizedError(_INVALID_CREDENTIALS_MSG, code="INVALID_CREDENTIALS")

    if not user.is_active:
        record_audit_event(
            db,
            action="auth.login_failed",
            target_type="user",
            actor_id=user.id,
            target_id=user.id,
            ip_address=ip_address,
            metadata={"reason": "account_inactive"},
        )
        db.commit()
        raise ForbiddenError("This account is inactive.", code="ACCOUNT_INACTIVE")

    if user.email_verified_at is None:
        record_audit_event(
            db,
            action="auth.login_failed",
            target_type="user",
            actor_id=user.id,
            target_id=user.id,
            ip_address=ip_address,
            metadata={"reason": "email_not_verified"},
        )
        db.commit()
        raise ForbiddenError(
            "Please verify your email address before signing in.",
            code="EMAIL_NOT_VERIFIED",
        )

    settings = get_settings()
    now = utc_now()
    raw_refresh_token = generate_secure_token()
    truncated_ua = user_agent[:255] if user_agent else None

    session = UserSession(
        user_id=user.id,
        token_family_id=uuid4(),
        refresh_token_hash=hash_token(raw_refresh_token),
        user_agent=truncated_ua,
        ip_address=ip_address,
        expires_at=now + timedelta(days=settings.refresh_token_expire_days),
    )
    session_repo.add(session)
    session_repo.flush()

    access_token, expires_in = create_access_token(
        user_id=user.id,
        system_role=user.system_role.value,
        session_id=session.id,
        settings=settings,
    )

    record_audit_event(
        db,
        action="auth.login_succeeded",
        target_type="user_session",
        actor_id=user.id,
        target_id=session.id,
        ip_address=ip_address,
    )
    db.commit()

    return (
        LoginResponse(
            access_token=access_token,
            expires_in=expires_in,
            session_id=session.id,
            user=to_auth_user_response(user),
        ),
        raw_refresh_token,
    )


def refresh_user_session(
    db: Session,
    *,
    raw_refresh_token: str | None,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> tuple[LoginResponse, str]:
    """Rotate a valid refresh token and revoke the entire session family on reuse (DEC-010)."""
    if not raw_refresh_token:
        raise UnauthorizedError("Refresh token is missing.", code="REFRESH_TOKEN_MISSING")

    session_repo = UserSessionRepository(db)
    user_repo = UserAccountRepository(db)
    now = utc_now()

    session = session_repo.get_by_refresh_hash(hash_token(raw_refresh_token))
    if session is None:
        raise UnauthorizedError("Session is invalid or has expired.", code="SESSION_INVALID")

    # Reuse detection: presenting an already-rotated or revoked refresh token revokes the family.
    if session.revoked_at is not None or session.replaced_by_session_id is not None:
        revoked_count = session_repo.revoke_family(session.token_family_id, revoked_at=now)
        record_audit_event(
            db,
            action="auth.refresh_reuse_detected",
            target_type="user_session",
            actor_id=session.user_id,
            target_id=session.id,
            ip_address=ip_address,
            metadata={
                "token_family_id": str(session.token_family_id),
                "revoked_sessions": revoked_count,
            },
        )
        db.commit()
        raise UnauthorizedError(
            "Session token reuse detected. Please sign in again.",
            code="REFRESH_TOKEN_REUSED",
        )

    if _ensure_utc(session.expires_at) <= now:
        session.revoked_at = now
        db.commit()
        raise UnauthorizedError(
            "Session has expired. Please sign in again.", code="SESSION_EXPIRED"
        )

    user = user_repo.get_by_id(session.user_id)
    if (
        user is None
        or user.deleted_at is not None
        or not user.is_active
        or user.email_verified_at is None
    ):
        session_repo.revoke_family(session.token_family_id, revoked_at=now)
        db.commit()
        raise UnauthorizedError(
            "Account is not eligible to refresh session.",
            code="SESSION_INVALID",
        )

    settings = get_settings()
    new_raw_refresh = generate_secure_token()
    truncated_ua = user_agent[:255] if user_agent else session.user_agent

    new_session = UserSession(
        user_id=user.id,
        token_family_id=session.token_family_id,
        refresh_token_hash=hash_token(new_raw_refresh),
        user_agent=truncated_ua,
        ip_address=ip_address,
        expires_at=now + timedelta(days=settings.refresh_token_expire_days),
    )
    session_repo.add(new_session)
    session_repo.flush()

    session.revoked_at = now
    session.replaced_by_session_id = new_session.id

    access_token, expires_in = create_access_token(
        user_id=user.id,
        system_role=user.system_role.value,
        session_id=new_session.id,
        settings=settings,
    )

    record_audit_event(
        db,
        action="auth.session_refreshed",
        target_type="user_session",
        actor_id=user.id,
        target_id=new_session.id,
        ip_address=ip_address,
        metadata={"previous_session_id": str(session.id)},
    )
    db.commit()

    return (
        LoginResponse(
            access_token=access_token,
            expires_in=expires_in,
            session_id=new_session.id,
            user=to_auth_user_response(user),
        ),
        new_raw_refresh,
    )


def logout_session(
    db: Session,
    *,
    raw_refresh_token: str | None,
    bearer_session: UserSession | None,
    ip_address: str | None = None,
) -> LogoutResponse:
    """Revoke the active session identified by Bearer token and/or refresh cookie (DEC-010)."""
    session_repo = UserSessionRepository(db)
    now = utc_now()
    revoked_sessions: list[UserSession] = []

    if bearer_session is not None and bearer_session.revoked_at is None:
        bearer_session.revoked_at = now
        revoked_sessions.append(bearer_session)

    if raw_refresh_token:
        cookie_session = session_repo.get_by_refresh_hash(hash_token(raw_refresh_token))
        if (
            cookie_session is not None
            and cookie_session.revoked_at is None
            and (bearer_session is None or cookie_session.id != bearer_session.id)
        ):
            cookie_session.revoked_at = now
            revoked_sessions.append(cookie_session)

    for revoked in revoked_sessions:
        record_audit_event(
            db,
            action="auth.logout",
            target_type="user_session",
            actor_id=revoked.user_id,
            target_id=revoked.id,
            ip_address=ip_address,
        )

    if revoked_sessions:
        db.commit()

    return LogoutResponse(message="Signed out successfully.")


def revoke_all_user_sessions(
    db: Session,
    *,
    user_id: UUID,
    except_session_id: UUID | None = None,
    ip_address: str | None = None,
    audit_action: str = "auth.logout_all",
) -> int:
    """Revoke all active sessions for a user (used by logout-all, reset, and deactivation)."""
    session_repo = UserSessionRepository(db)
    now = utc_now()
    revoked_count = session_repo.revoke_all_for_user(
        user_id,
        revoked_at=now,
        except_session_id=except_session_id,
    )
    record_audit_event(
        db,
        action=audit_action,
        target_type="user",
        actor_id=user_id,
        target_id=user_id,
        ip_address=ip_address,
        metadata={
            "revoked_count": revoked_count,
            "kept_current": except_session_id is not None,
        },
    )
    db.commit()
    return revoked_count


def logout_all_sessions(
    db: Session,
    *,
    user: User,
    ip_address: str | None = None,
) -> LogoutAllResponse:
    """Revoke every active session for the authenticated user."""
    revoked_count = revoke_all_user_sessions(
        db,
        user_id=user.id,
        ip_address=ip_address,
    )
    return LogoutAllResponse(
        message="All active sessions have been signed out.",
        revoked_count=revoked_count,
    )


def list_active_sessions(
    db: Session,
    *,
    user: User,
    current_session_id: UUID,
) -> list[SessionInfoResponse]:
    """Return active non-expired sessions for the authenticated user."""
    session_repo = UserSessionRepository(db)
    now = utc_now()
    sessions = session_repo.list_non_revoked_for_user(user.id)
    return [
        SessionInfoResponse(
            id=item.id,
            user_agent=item.user_agent,
            ip_address=item.ip_address,
            created_at=_ensure_utc(item.created_at),
            expires_at=_ensure_utc(item.expires_at),
            is_current=item.id == current_session_id,
        )
        for item in sessions
        if _ensure_utc(item.expires_at) > now
    ]
