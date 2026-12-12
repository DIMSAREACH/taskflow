from typing import Any
from uuid import UUID

from sqlalchemy.orm import Session

from app.core.logging import request_id_ctx
from app.modules.audit.models import AuditLog


def record_audit_event(
    db: Session,
    *,
    action: str,
    target_type: str,
    actor_id: UUID | None = None,
    workspace_id: UUID | None = None,
    target_id: UUID | None = None,
    metadata: dict[str, Any] | None = None,
    ip_address: str | None = None,
) -> AuditLog:
    """Append an immutable AuditLog entry within the caller's active DB transaction."""
    safe_metadata: dict[str, Any] = dict(metadata) if metadata is not None else {}
    entry = AuditLog(
        workspace_id=workspace_id,
        actor_id=actor_id,
        action=action,
        target_type=target_type,
        target_id=target_id,
        metadata_json=safe_metadata,
        ip_address=ip_address,
        request_id=request_id_ctx.get(),
    )
    db.add(entry)
    return entry
