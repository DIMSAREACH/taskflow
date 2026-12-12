from collections.abc import Generator
from datetime import date, timedelta
from typing import Any
from uuid import uuid4

import pytest
from sqlalchemy import create_engine, event, select
from sqlalchemy.engine import Engine
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.db_base import utc_now
from app.core.models import (
    AuditLog,
    AuthToken,
    AuthTokenType,
    Base,
    InvitationStatus,
    Project,
    ProjectMember,
    ProjectPriority,
    ProjectStatus,
    SystemRole,
    Task,
    TaskAssignee,
    TaskLabel,
    TaskLabelLink,
    TaskPriority,
    TaskStatus,
    User,
    UserSession,
    Workspace,
    WorkspaceInvitation,
    WorkspaceMember,
    WorkspaceRole,
)


def _enable_sqlite_fks(dbapi_connection: Any, _connection_record: Any) -> None:
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()


@pytest.fixture
def db_engine() -> Generator[Engine, None, None]:
    engine = create_engine("sqlite:///:memory:", future=True)
    event.listen(engine, "connect", _enable_sqlite_fks)
    Base.metadata.create_all(engine)
    yield engine
    Base.metadata.drop_all(engine)
    engine.dispose()


@pytest.fixture
def db_session(db_engine: Engine) -> Generator[Session, None, None]:
    with Session(db_engine) as session:
        yield session


def test_metadata_contains_all_core_tables_and_indexes() -> None:
    expected_tables = {
        "users",
        "user_sessions",
        "auth_tokens",
        "workspaces",
        "workspace_members",
        "workspace_invitations",
        "projects",
        "project_members",
        "tasks",
        "task_assignees",
        "task_labels",
        "task_label_links",
        "audit_logs",
    }
    assert expected_tables.issubset(set(Base.metadata.tables.keys()))

    task_index_names = {idx.name for idx in Base.metadata.tables["tasks"].indexes}
    assert "ix_tasks_project_board" in task_index_names
    assert "ix_tasks_workspace_due_status" in task_index_names
    assert "ix_tasks_workspace_active" in task_index_names


def test_core_entities_persist_and_link_end_to_end(db_session: Session) -> None:
    now = utc_now()
    owner = User(
        email="owner@taskflow.local",
        full_name="Workspace Owner",
        password_hash="argon2id-hash-placeholder",
        system_role=SystemRole.REGULAR_USER,
        email_verified_at=now,
    )
    member = User(
        email="member@taskflow.local",
        full_name="Team Member",
        password_hash="argon2id-hash-placeholder",
        email_verified_at=now,
    )
    db_session.add_all([owner, member])
    db_session.flush()

    user_session = UserSession(
        user_id=owner.id,
        token_family_id=uuid4(),
        refresh_token_hash="a" * 64,
        expires_at=now + timedelta(days=7),
    )
    verify_token = AuthToken(
        user_id=member.id,
        token_type=AuthTokenType.EMAIL_VERIFICATION,
        token_hash="b" * 64,
        expires_at=now + timedelta(hours=24),
    )
    workspace = Workspace(
        name="Acme Engineering",
        slug="acme-engineering",
        owner_id=owner.id,
    )
    db_session.add_all([user_session, verify_token, workspace])
    db_session.flush()

    ws_owner = WorkspaceMember(
        workspace_id=workspace.id,
        user_id=owner.id,
        role=WorkspaceRole.WORKSPACE_OWNER,
    )
    ws_member = WorkspaceMember(
        workspace_id=workspace.id,
        user_id=member.id,
        role=WorkspaceRole.MEMBER,
    )
    invite = WorkspaceInvitation(
        workspace_id=workspace.id,
        invited_by_id=owner.id,
        email="invitee@taskflow.local",
        role=WorkspaceRole.MEMBER,
        token_hash="c" * 64,
        status=InvitationStatus.PENDING,
        expires_at=now + timedelta(days=7),
    )
    project = Project(
        workspace_id=workspace.id,
        owner_id=owner.id,
        name="Core Platform",
        status=ProjectStatus.ACTIVE,
        priority=ProjectPriority.HIGH,
        start_date=date(2026, 12, 1),
        deadline=date(2026, 12, 31),
    )
    label = TaskLabel(workspace_id=workspace.id, name="Backend", color="indigo")
    db_session.add_all([ws_owner, ws_member, invite, project, label])
    db_session.flush()

    proj_member = ProjectMember(project_id=project.id, user_id=member.id, added_by_id=owner.id)
    task = Task(
        workspace_id=workspace.id,
        project_id=project.id,
        created_by_id=owner.id,
        title="Build database schema",
        status=TaskStatus.IN_PROGRESS,
        priority=TaskPriority.URGENT,
        start_date=date(2026, 12, 1),
        due_date=date(2026, 12, 10),
        position=0,
    )
    db_session.add_all([proj_member, task])
    db_session.flush()

    assignee = TaskAssignee(task_id=task.id, user_id=member.id, assigned_by_id=owner.id)
    label_link = TaskLabelLink(task_id=task.id, label_id=label.id)
    audit = AuditLog(
        workspace_id=workspace.id,
        actor_id=owner.id,
        action="task.created",
        target_type="task",
        target_id=task.id,
        metadata_json={"status": "in_progress"},
        request_id="req-schema-1",
    )
    db_session.add_all([assignee, label_link, audit])
    db_session.commit()

    loaded_task = db_session.scalar(select(Task).where(Task.id == task.id))
    assert loaded_task is not None
    assert loaded_task.status == TaskStatus.IN_PROGRESS
    assert len(loaded_task.assignees) == 1
    assert loaded_task.assignees[0].user_id == member.id
    assert len(loaded_task.label_links) == 1

    # Audit logs must survive workspace deletion (ON DELETE SET NULL per DEC-020)
    db_session.delete(workspace)
    db_session.commit()
    surviving_audit = db_session.scalar(select(AuditLog).where(AuditLog.id == audit.id))
    assert surviving_audit is not None
    assert surviving_audit.workspace_id is None


def test_unique_and_check_constraints_reject_invalid_data(db_session: Session) -> None:
    now = utc_now()
    user = User(
        email="unique@taskflow.local",
        full_name="Unique User",
        password_hash="argon2id-hash",
    )
    db_session.add(user)
    db_session.commit()

    # Duplicate email rejected
    db_session.add(User(email="unique@taskflow.local", full_name="Dup", password_hash="hash"))
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()

    workspace = Workspace(name="Beta", slug="beta", owner_id=user.id)
    db_session.add(workspace)
    db_session.commit()

    # Inviting as workspace_owner rejected by CheckConstraint
    db_session.add(
        WorkspaceInvitation(
            workspace_id=workspace.id,
            invited_by_id=user.id,
            email="bad@taskflow.local",
            role=WorkspaceRole.WORKSPACE_OWNER,
            token_hash="d" * 64,
            expires_at=now + timedelta(days=7),
        )
    )
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()

    # Duplicate workspace membership rejected
    db_session.add(
        WorkspaceMember(workspace_id=workspace.id, user_id=user.id, role=WorkspaceRole.MEMBER)
    )
    db_session.commit()
    db_session.add(
        WorkspaceMember(
            workspace_id=workspace.id,
            user_id=user.id,
            role=WorkspaceRole.WORKSPACE_ADMIN,
        )
    )
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()

    # Task due_date before start_date rejected
    project = Project(workspace_id=workspace.id, owner_id=user.id, name="Proj")
    db_session.add(project)
    db_session.commit()

    db_session.add(
        Task(
            workspace_id=workspace.id,
            project_id=project.id,
            created_by_id=user.id,
            title="Invalid dates",
            start_date=date(2026, 12, 15),
            due_date=date(2026, 12, 10),
        )
    )
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()

    # Self-parent task rejected
    self_id = uuid4()
    db_session.add(
        Task(
            id=self_id,
            workspace_id=workspace.id,
            project_id=project.id,
            parent_task_id=self_id,
            created_by_id=user.id,
            title="Self parent",
        )
    )
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()

    # Negative position rejected
    db_session.add(
        Task(
            workspace_id=workspace.id,
            project_id=project.id,
            created_by_id=user.id,
            title="Negative position",
            position=-1,
        )
    )
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()
