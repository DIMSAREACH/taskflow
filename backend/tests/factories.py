from datetime import date
from uuid import UUID, uuid4

from sqlalchemy.orm import Session

from app.core.db_base import utc_now
from app.core.models import (
    Project,
    ProjectMember,
    ProjectPriority,
    ProjectStatus,
    SystemRole,
    Task,
    TaskAssignee,
    TaskPriority,
    TaskStatus,
    User,
    Workspace,
    WorkspaceMember,
    WorkspaceRole,
)


def create_user(
    db: Session,
    *,
    email: str | None = None,
    full_name: str = "TaskFlow User",
    password_hash: str = "argon2id-test-hash",
    system_role: SystemRole = SystemRole.REGULAR_USER,
    verified: bool = True,
    is_active: bool = True,
) -> User:
    """Persist and flush a test User record."""
    resolved_email = email or f"user-{uuid4().hex[:8]}@taskflow.local"
    user = User(
        email=resolved_email,
        full_name=full_name,
        password_hash=password_hash,
        system_role=system_role,
        is_active=is_active,
        email_verified_at=utc_now() if verified else None,
    )
    db.add(user)
    db.flush()
    return user


def create_workspace_with_owner(
    db: Session,
    *,
    owner: User,
    name: str = "Test Workspace",
    slug: str | None = None,
) -> tuple[Workspace, WorkspaceMember]:
    """Persist a Workspace and its required WorkspaceOwner membership."""
    resolved_slug = slug or f"ws-{uuid4().hex[:8]}"
    workspace = Workspace(name=name, slug=resolved_slug, owner_id=owner.id)
    db.add(workspace)
    db.flush()

    owner_member = WorkspaceMember(
        workspace_id=workspace.id,
        user_id=owner.id,
        role=WorkspaceRole.WORKSPACE_OWNER,
    )
    db.add(owner_member)
    db.flush()
    return workspace, owner_member


def add_workspace_member(
    db: Session,
    *,
    workspace_id: UUID,
    user_id: UUID,
    role: WorkspaceRole = WorkspaceRole.MEMBER,
) -> WorkspaceMember:
    """Persist a WorkspaceMember link."""
    membership = WorkspaceMember(workspace_id=workspace_id, user_id=user_id, role=role)
    db.add(membership)
    db.flush()
    return membership


def create_project(
    db: Session,
    *,
    workspace_id: UUID,
    owner_id: UUID,
    name: str = "Test Project",
    status: ProjectStatus = ProjectStatus.ACTIVE,
    priority: ProjectPriority = ProjectPriority.MEDIUM,
) -> Project:
    """Persist a workspace-scoped Project."""
    project = Project(
        workspace_id=workspace_id,
        owner_id=owner_id,
        name=name,
        status=status,
        priority=priority,
    )
    db.add(project)
    db.flush()
    return project


def add_project_member(
    db: Session,
    *,
    project_id: UUID,
    user_id: UUID,
    added_by_id: UUID | None = None,
) -> ProjectMember:
    """Persist an explicit ProjectMember link."""
    link = ProjectMember(project_id=project_id, user_id=user_id, added_by_id=added_by_id)
    db.add(link)
    db.flush()
    return link


def create_task(
    db: Session,
    *,
    workspace_id: UUID,
    project_id: UUID,
    created_by_id: UUID,
    title: str = "Test Task",
    status: TaskStatus = TaskStatus.TODO,
    priority: TaskPriority = TaskPriority.MEDIUM,
    due_date: date | None = None,
    assignee_ids: list[UUID] | None = None,
) -> Task:
    """Persist a Task (and optional TaskAssignee links)."""
    task = Task(
        workspace_id=workspace_id,
        project_id=project_id,
        created_by_id=created_by_id,
        title=title,
        status=status,
        priority=priority,
        due_date=due_date,
    )
    db.add(task)
    db.flush()

    for assignee_id in assignee_ids or []:
        db.add(
            TaskAssignee(
                task_id=task.id,
                user_id=assignee_id,
                assigned_by_id=created_by_id,
            )
        )
    db.flush()
    return task
