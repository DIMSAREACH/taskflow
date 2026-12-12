from datetime import datetime
from uuid import UUID

from sqlalchemy import desc, select, update
from sqlalchemy.orm import Session

from app.core.repository import BaseRepository
from app.modules.auth.models import AuthToken, AuthTokenType, UserSession
from app.modules.users.models import User


class UserAccountRepository(BaseRepository[User]):
    """Data-access boundary for User account authentication and onboarding queries."""

    def __init__(self, db: Session) -> None:
        super().__init__(db, User)

    def get_by_email(self, email: str) -> User | None:
        normalized = email.strip().lower()
        return self.db.scalar(select(User).where(User.email == normalized))


class AuthTokenRepository(BaseRepository[AuthToken]):
    """Data-access boundary for single-use verification and reset tokens."""

    def __init__(self, db: Session) -> None:
        super().__init__(db, AuthToken)

    def get_by_hash(self, *, token_hash: str, token_type: AuthTokenType) -> AuthToken | None:
        return self.db.scalar(
            select(AuthToken).where(
                AuthToken.token_hash == token_hash,
                AuthToken.token_type == token_type,
            )
        )

    def get_latest_for_user(self, *, user_id: UUID, token_type: AuthTokenType) -> AuthToken | None:
        return self.db.scalar(
            select(AuthToken)
            .where(AuthToken.user_id == user_id, AuthToken.token_type == token_type)
            .order_by(desc(AuthToken.created_at))
            .limit(1)
        )

    def invalidate_unused_for_user(
        self, *, user_id: UUID, token_type: AuthTokenType, used_at: datetime
    ) -> None:
        self.db.execute(
            update(AuthToken)
            .where(
                AuthToken.user_id == user_id,
                AuthToken.token_type == token_type,
                AuthToken.used_at.is_(None),
            )
            .values(used_at=used_at)
        )


class UserSessionRepository(BaseRepository[UserSession]):
    """Data-access boundary for persistent refresh-token sessions (DEC-010)."""

    def __init__(self, db: Session) -> None:
        super().__init__(db, UserSession)

    def get_by_refresh_hash(self, refresh_token_hash: str) -> UserSession | None:
        return self.db.scalar(
            select(UserSession).where(UserSession.refresh_token_hash == refresh_token_hash)
        )

    def list_non_revoked_for_user(self, user_id: UUID) -> list[UserSession]:
        return list(
            self.db.scalars(
                select(UserSession)
                .where(
                    UserSession.user_id == user_id,
                    UserSession.revoked_at.is_(None),
                )
                .order_by(desc(UserSession.created_at))
            ).all()
        )

    def revoke_family(self, token_family_id: UUID, *, revoked_at: datetime) -> int:
        active_sessions = list(
            self.db.scalars(
                select(UserSession).where(
                    UserSession.token_family_id == token_family_id,
                    UserSession.revoked_at.is_(None),
                )
            ).all()
        )
        for session in active_sessions:
            session.revoked_at = revoked_at
        return len(active_sessions)

    def revoke_all_for_user(
        self,
        user_id: UUID,
        *,
        revoked_at: datetime,
        except_session_id: UUID | None = None,
    ) -> int:
        stmt = select(UserSession).where(
            UserSession.user_id == user_id,
            UserSession.revoked_at.is_(None),
        )
        if except_session_id is not None:
            stmt = stmt.where(UserSession.id != except_session_id)
        active_sessions = list(self.db.scalars(stmt).all())
        for session in active_sessions:
            session.revoked_at = revoked_at
        return len(active_sessions)
