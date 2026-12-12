from dataclasses import dataclass
from enum import StrEnum
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.errors import ForbiddenError, NotFoundError
from app.modules.projects.models import Project, ProjectMember
from app.modules.users.models import SystemRole, User
from app.modules.workspaces.models import Workspace, WorkspaceMember, WorkspaceRole


class Permission(StrEnum):
    """Canonical server-side permission actions aligned with Docs/DECISIONS.md §2.3."""

    # Platform
    ADMIN_ACCESS = "admin:access"

    # Workspace & Membership
    WORKSPACE_READ = "workspace:read"
    WORKSPACE_EDIT = "workspace:edit"
    WORKSPACE_ARCHIVE = "workspace:archive"
    WORKSPACE_DELETE = "workspace:delete"
    WORKSPACE_TRANSFER_OWNERSHIP = "workspace:transfer_ownership"
    MEMBER_LIST = "member:list"
    MEMBER_INVITE = "member:invite"
    MEMBER_CHANGE_ROLE = "member:change_role"
    MEMBER_REMOVE = "member:remove"
    WORKSPACE_AUDIT_READ = "workspace:audit_read"

    # Projects
    PROJECT_CREATE = "project:create"
    PROJECT_READ = "project:read"
    PROJECT_EDIT = "project:edit"
    PROJECT_MANAGE_MEMBERS = "project:manage_members"
    PROJECT_ARCHIVE = "project:archive"
    PROJECT_DELETE = "project:delete"

    # Tasks & Collaboration
    TASK_CREATE = "task:create"
    TASK_READ = "task:read"
    TASK_EDIT = "task:edit"
    TASK_UPDATE_STATUS = "task:update_status"
    TASK_ASSIGN = "task:assign"
    TASK_ARCHIVE = "task:archive"
    TASK_DELETE = "task:delete"
    COMMENT_CREATE = "comment:create"
    ATTACHMENT_UPLOAD = "attachment:upload"
    ATTACHMENT_DOWNLOAD = "attachment:download"
    ATTACHMENT_DELETE = "attachment:delete"


_GUEST_PERMISSIONS: frozenset[Permission] = frozenset(
    {
        Permission.WORKSPACE_READ,
        Permission.PROJECT_READ,
        Permission.TASK_READ,
        Permission.TASK_UPDATE_STATUS,
        Permission.COMMENT_CREATE,
        Permission.ATTACHMENT_DOWNLOAD,
    }
)

_MEMBER_PERMISSIONS: frozenset[Permission] = _GUEST_PERMISSIONS | frozenset(
    {
        Permission.MEMBER_LIST,
        Permission.TASK_CREATE,
        Permission.TASK_EDIT,
        Permission.TASK_ASSIGN,
        Permission.TASK_ARCHIVE,
        Permission.ATTACHMENT_UPLOAD,
        Permission.ATTACHMENT_DELETE,
    }
)

_PROJECT_MANAGER_PERMISSIONS: frozenset[Permission] = _MEMBER_PERMISSIONS | frozenset(
    {
        Permission.PROJECT_CREATE,
        Permission.PROJECT_EDIT,
        Permission.PROJECT_MANAGE_MEMBERS,
        Permission.PROJECT_ARCHIVE,
        Permission.TASK_DELETE,
    }
)

_WORKSPACE_ADMIN_PERMISSIONS: frozenset[Permission] = _PROJECT_MANAGER_PERMISSIONS | frozenset(
    {
        Permission.WORKSPACE_EDIT,
        Permission.MEMBER_INVITE,
        Permission.MEMBER_CHANGE_ROLE,
        Permission.MEMBER_REMOVE,
        Permission.WORKSPACE_AUDIT_READ,
        Permission.PROJECT_DELETE,
    }
)

_WORKSPACE_OWNER_PERMISSIONS: frozenset[Permission] = _WORKSPACE_ADMIN_PERMISSIONS | frozenset(
    {
        Permission.WORKSPACE_ARCHIVE,
        Permission.WORKSPACE_DELETE,
        Permission.WORKSPACE_TRANSFER_OWNERSHIP,
    }
)

ROLE_PERMISSIONS: dict[WorkspaceRole, frozenset[Permission]] = {
    WorkspaceRole.GUEST: _GUEST_PERMISSIONS,
    WorkspaceRole.MEMBER: _MEMBER_PERMISSIONS,
    WorkspaceRole.PROJECT_MANAGER: _PROJECT_MANAGER_PERMISSIONS,
    WorkspaceRole.WORKSPACE_ADMIN: _WORKSPACE_ADMIN_PERMISSIONS,
    WorkspaceRole.WORKSPACE_OWNER: _WORKSPACE_OWNER_PERMISSIONS,
}

_WORKSPACE_WIDE_PROJECT_ROLES: frozenset[WorkspaceRole] = frozenset(
    {
        WorkspaceRole.WORKSPACE_OWNER,
        WorkspaceRole.WORKSPACE_ADMIN,
    }
)


@dataclass(frozen=True)
class ActorContext:
    """Authenticated caller identity passed from routers to services and guards."""

    user_id: UUID
    system_role: SystemRole
    is_active: bool
    is_verified: bool

    @classmethod
    def from_user(cls, user: User) -> "ActorContext":
        return cls(
            user_id=user.id,
            system_role=user.system_role,
            is_active=user.is_active and user.deleted_at is None,
            is_verified=user.email_verified_at is not None,
        )


def has_workspace_permission(role: WorkspaceRole, permission: Permission) -> bool:
    """Pure default-deny check for whether a workspace role grants a permission."""
    return permission in ROLE_PERMISSIONS.get(role, frozenset())


def require_active_verified_actor(actor: ActorContext) -> None:
    """Verify the authenticated actor is active and email-verified (DEC-009, DEC-019)."""
    if not actor.is_active:
        raise ForbiddenError("This account is inactive.", code="ACCOUNT_INACTIVE")
    if not actor.is_verified:
        raise ForbiddenError(
            "Email verification is required before accessing workspace resources.",
            code="EMAIL_NOT_VERIFIED",
        )


def require_system_admin(actor: ActorContext) -> None:
    """Enforce strict separation between System Administrator and workspace roles (DEC-001)."""
    require_active_verified_actor(actor)
    if actor.system_role != SystemRole.SYSTEM_ADMIN:
        raise ForbiddenError("System administrator privileges required.", code="ADMIN_FORBIDDEN")


def require_workspace_permission(
    db: Session,
    *,
    actor: ActorContext,
    workspace_id: UUID,
    permission: Permission,
) -> WorkspaceMember:
    """Enforce active workspace membership and role-based permission server-side."""
    require_active_verified_actor(actor)

    workspace = db.scalar(
        select(Workspace).where(Workspace.id == workspace_id, Workspace.deleted_at.is_(None))
    )
    if workspace is None:
        raise ForbiddenError("Workspace access denied.")

    membership = db.scalar(
        select(WorkspaceMember).where(
            WorkspaceMember.workspace_id == workspace_id,
            WorkspaceMember.user_id == actor.user_id,
        )
    )
    if membership is None:
        raise ForbiddenError("Workspace access denied.")

    if not has_workspace_permission(membership.role, permission):
        raise ForbiddenError("You do not have permission to perform this workspace action.")

    return membership


def require_project_access(
    db: Session,
    *,
    actor: ActorContext,
    workspace_id: UUID,
    project_id: UUID,
    permission: Permission,
) -> tuple[WorkspaceMember, Project]:
    """Enforce workspace membership, tenant project scoping, project membership, and RBAC."""
    membership = require_workspace_permission(
        db,
        actor=actor,
        workspace_id=workspace_id,
        permission=permission,
    )

    project = db.scalar(
        select(Project).where(
            Project.id == project_id,
            Project.workspace_id == workspace_id,
            Project.deleted_at.is_(None),
        )
    )
    if project is None:
        raise NotFoundError("Project not found.")

    if membership.role not in _WORKSPACE_WIDE_PROJECT_ROLES:
        project_membership = db.scalar(
            select(ProjectMember).where(
                ProjectMember.project_id == project.id,
                ProjectMember.user_id == actor.user_id,
            )
        )
        if project_membership is None:
            raise ForbiddenError("You do not have access to this project.")

    return membership, project
