from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.db_base import Base


class BaseRepository[ModelT: Base]:
    """Consistent base persistence boundary for SQLAlchemy 2.0 ORM models."""

    def __init__(self, db: Session, model: type[ModelT]) -> None:
        self.db = db
        self.model = model

    def get_by_id(self, entity_id: UUID) -> ModelT | None:
        return self.db.get(self.model, entity_id)

    def add(self, entity: ModelT) -> ModelT:
        self.db.add(entity)
        return entity

    def delete(self, entity: ModelT) -> None:
        self.db.delete(entity)

    def flush(self) -> None:
        self.db.flush()


class WorkspaceScopedRepository[ModelT: Base](BaseRepository[ModelT]):
    """Repository base that enforces workspace isolation and soft-delete filtering."""

    def get_in_workspace(
        self,
        *,
        workspace_id: UUID,
        entity_id: UUID,
        include_deleted: bool = False,
    ) -> ModelT | None:
        columns = self.model.__table__.c
        stmt = select(self.model).where(
            columns["id"] == entity_id,
            columns["workspace_id"] == workspace_id,
        )
        if not include_deleted and "deleted_at" in columns:
            stmt = stmt.where(columns["deleted_at"].is_(None))
        return self.db.scalar(stmt)
