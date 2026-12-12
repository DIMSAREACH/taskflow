from datetime import UTC, datetime
from typing import Annotated

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.authorization import ActorContext
from app.core.database import get_db
from app.core.db_base import utc_now
from app.core.errors import AppError, ForbiddenError, UnauthorizedError
from app.core.security import decode_access_token
from app.modules.auth.models import UserSession
from app.modules.auth.repository import UserAccountRepository, UserSessionRepository
from app.modules.users.models import User

_bearer_scheme = HTTPBearer(auto_error=False)


def _ensure_utc(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=UTC)
    return value.astimezone(UTC)


def get_current_session_user(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer_scheme)],
    db: Annotated[Session, Depends(get_db)],
) -> tuple[User, UserSession]:
    """Authenticate Bearer JWT, verify active server-side session, and load active user."""
    if credentials is None or credentials.scheme.lower() != "bearer" or not credentials.credentials:
        raise UnauthorizedError("Authentication credentials were not provided.")

    claims = decode_access_token(credentials.credentials)

    session_repo = UserSessionRepository(db)
    session = session_repo.get_by_id(claims.session_id)
    now = utc_now()
    if (
        session is None
        or session.user_id != claims.user_id
        or session.revoked_at is not None
        or _ensure_utc(session.expires_at) <= now
    ):
        raise UnauthorizedError("Session is invalid or has expired.", code="SESSION_INVALID")

    user_repo = UserAccountRepository(db)
    user = user_repo.get_by_id(claims.user_id)
    if user is None or user.deleted_at is not None:
        raise UnauthorizedError("Authentication credentials are no longer valid.")
    if not user.is_active:
        raise ForbiddenError("This account is inactive.", code="ACCOUNT_INACTIVE")

    return user, session


def get_optional_session_user(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer_scheme)],
    db: Annotated[Session, Depends(get_db)],
) -> tuple[User, UserSession] | None:
    """Resolve authenticated user/session when present and valid, else return None."""
    if credentials is None:
        return None
    try:
        return get_current_session_user(credentials=credentials, db=db)
    except AppError:
        return None


def get_current_user(
    session_user: Annotated[tuple[User, UserSession], Depends(get_current_session_user)],
) -> User:
    """FastAPI dependency returning the authenticated active User model."""
    user, _ = session_user
    return user


def get_current_actor(
    user: Annotated[User, Depends(get_current_user)],
) -> ActorContext:
    """FastAPI dependency returning the authenticated ActorContext for RBAC guards."""
    return ActorContext.from_user(user)
