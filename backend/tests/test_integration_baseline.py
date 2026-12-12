from collections.abc import Generator
from datetime import date

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session

from app.core.authorization import (
    ROLE_PERMISSIONS,
    ActorContext,
    Permission,
    require_project_access,
)
from app.core.database import get_db
from app.core.models import AuditLog, Task, TaskPriority, TaskStatus, WorkspaceRole
from app.core.repository import WorkspaceScopedRepository
from app.main import create_app
from app.modules.audit.service import record_audit_event
from tests.factories import (
    add_project_member,
    add_workspace_member,
    create_project,
    create_task,
    create_user,
    create_workspace_with_owner,
)


@pytest.mark.unit
def test_rbac_permission_hierarchy_invariants() -> None:
    """Workspace roles are strictly monotonic and never include platform admin access."""
    guest = ROLE_PERMISSIONS[WorkspaceRole.GUEST]
    member = ROLE_PERMISSIONS[WorkspaceRole.MEMBER]
    pm = ROLE_PERMISSIONS[WorkspaceRole.PROJECT_MANAGER]
    admin = ROLE_PERMISSIONS[WorkspaceRole.WORKSPACE_ADMIN]
    owner = ROLE_PERMISSIONS[WorkspaceRole.WORKSPACE_OWNER]

    assert guest < member < pm < admin < owner
    for role, perms in ROLE_PERMISSIONS.items():
        assert Permission.ADMIN_ACCESS not in perms, (
            f"Workspace role {role} must never grant platform ADMIN_ACCESS"
        )


@pytest.mark.integration
def test_health_readiness_endpoint_succeeds_with_migrated_db(api_client: TestClient) -> None:
    response = api_client.get("/api/v1/health/ready", headers={"X-Request-Id": "req-ready-1"})

    assert response.status_code == 200
    assert response.json() == {"status": "ok", "database": "ok"}
    assert response.headers["x-request-id"] == "req-ready-1"


@pytest.mark.integration
def test_health_readiness_returns_503_envelope_when_db_unavailable() -> None:
    app = create_app()

    class _BrokenSession:
        def execute(self, _statement: object) -> object:
            raise OperationalError("SELECT 1", {}, Exception("connection refused"))

    def _broken_db() -> Generator[_BrokenSession, None, None]:
        yield _BrokenSession()

    app.dependency_overrides[get_db] = _broken_db
    client = TestClient(app, raise_server_exceptions=False)
    response = client.get("/api/v1/health/ready", headers={"X-Request-Id": "req-ready-fail"})

    assert response.status_code == 503
    body = response.json()
    assert body["error"]["code"] == "SERVICE_UNAVAILABLE"
    assert body["error"]["request_id"] == "req-ready-fail"
    assert "connection refused" not in response.text


@pytest.mark.integration
def test_migrated_db_workspace_project_task_and_audit_flow(integration_db: Session) -> None:
    """End-to-end integration test combining migrations, factories, repo, RBAC, and audit log."""
    owner = create_user(integration_db, email="lead@taskflow.local", full_name="Lead Owner")
    member = create_user(integration_db, email="dev@taskflow.local", full_name="Developer")
    workspace, _ = create_workspace_with_owner(integration_db, owner=owner, name="Core Team")
    add_workspace_member(
        integration_db,
        workspace_id=workspace.id,
        user_id=member.id,
        role=WorkspaceRole.MEMBER,
    )
    project = create_project(
        integration_db,
        workspace_id=workspace.id,
        owner_id=owner.id,
        name="TaskFlow MVP",
    )
    add_project_member(
        integration_db,
        project_id=project.id,
        user_id=member.id,
        added_by_id=owner.id,
    )
    task = create_task(
        integration_db,
        workspace_id=workspace.id,
        project_id=project.id,
        created_by_id=owner.id,
        title="Verify integration baseline",
        status=TaskStatus.IN_PROGRESS,
        priority=TaskPriority.HIGH,
        due_date=date(2026, 12, 15),
        assignee_ids=[member.id],
    )
    record_audit_event(
        integration_db,
        workspace_id=workspace.id,
        actor_id=owner.id,
        action="task.created",
        target_type="task",
        target_id=task.id,
        metadata={"priority": task.priority.value},
    )
    integration_db.commit()

    # Member authorized on assigned project via server-side guard
    membership, authorized_project = require_project_access(
        integration_db,
        actor=ActorContext.from_user(member),
        workspace_id=workspace.id,
        project_id=project.id,
        permission=Permission.TASK_EDIT,
    )
    assert membership.role == WorkspaceRole.MEMBER
    assert authorized_project.id == project.id

    # Workspace-scoped repository retrieves task within tenant boundary
    task_repo = WorkspaceScopedRepository(integration_db, Task)
    fetched = task_repo.get_in_workspace(workspace_id=workspace.id, entity_id=task.id)
    assert fetched is not None
    assert fetched.title == "Verify integration baseline"
    assert len(fetched.assignees) == 1

    # Audit log persisted atomically
    audit_entry = integration_db.scalar(
        select(AuditLog).where(AuditLog.target_id == task.id, AuditLog.action == "task.created")
    )
    assert audit_entry is not None
    assert audit_entry.workspace_id == workspace.id
