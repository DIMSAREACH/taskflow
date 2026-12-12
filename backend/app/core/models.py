"""Central SQLAlchemy model registry ensuring Base.metadata includes all domain tables."""

from app.core.db_base import Base
from app.modules.audit.models import AuditLog
from app.modules.auth.models import AuthToken, AuthTokenType, UserSession
from app.modules.projects.models import Project, ProjectMember, ProjectPriority, ProjectStatus
from app.modules.tasks.models import (
    Task,
    TaskAssignee,
    TaskLabel,
    TaskLabelLink,
    TaskPriority,
    TaskStatus,
)
from app.modules.users.models import SystemRole, User
from app.modules.workspaces.models import (
    InvitationStatus,
    Workspace,
    WorkspaceInvitation,
    WorkspaceMember,
    WorkspaceRole,
)

__all__ = [
    "AuditLog",
    "AuthToken",
    "AuthTokenType",
    "Base",
    "InvitationStatus",
    "Project",
    "ProjectMember",
    "ProjectPriority",
    "ProjectStatus",
    "SystemRole",
    "Task",
    "TaskAssignee",
    "TaskLabel",
    "TaskLabelLink",
    "TaskPriority",
    "TaskStatus",
    "User",
    "UserSession",
    "Workspace",
    "WorkspaceInvitation",
    "WorkspaceMember",
    "WorkspaceRole",
]
