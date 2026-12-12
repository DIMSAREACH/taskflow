from collections.abc import Generator

import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.authorization import (
    ActorContext,
    Permission,
    has_workspace_permission,
    require_active_verified_actor,
    require_project_access,
    require_system_admin,
    require_workspace_permission,
)
from app.core.config import get_settings
from app.core.database import (
    check_database_health,
    create_db_engine,
    get_db,
    get_engine,
    reset_engine_cache,
)
from app.core.db_base import utc_now
from app.core.errors import ForbiddenError, NotFoundError
from app.core.logging import request_id_ctx
from app.core.models import (
    AuditLog,
    Base,
    Project,
    ProjectMember,
    SystemRole,
    User,
    Workspace,
    WorkspaceMember,
    WorkspaceRole,
)
from app.core.repository import WorkspaceScopedRepository
from app.modules.audit.service import record_audit_event


@pytest.fixture
def db_session() -> Generator[Session, None, None]:
    engine = create_db_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        yield session
    Base.metadata.drop_all(engine)
    engine.dispose()


def _create_user(
    db: Session,
    email: str,
    *,
    system_role: SystemRole = SystemRole.REGULAR_USER,
    verified: bool = True,
    active: bool = True,
) -> User:
    user = User(
        email=email,
        full_name=email.split("@")[0],
        password_hash="argon2id-test-hash",
        system_role=system_role,
        is_active=active,
        email_verified_at=utc_now() if verified else None,
    )
    db.add(user)
    db.flush()
    return user


def test_get_db_health_and_rollback_on_exception(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("ENVIRONMENT", "test")
    monkeypatch.setenv("DATABASE_URL", "sqlite:///:memory:")
    get_settings.cache_clear()
    reset_engine_cache()

    try:
        Base.metadata.create_all(get_engine())

        gen = get_db()
        db = next(gen)
        assert check_database_health(db) is True

        # Add uncommitted user, then simulate unhandled exception to verify rollback
        db.add(
            User(
                email="rolledback@taskflow.local",
                full_name="Rolled Back",
                password_hash="hash",
            )
        )
        db.flush()

        with pytest.raises(RuntimeError):
            gen.throw(RuntimeError("boom"))

        # Fresh session must not see rolled-back user
        gen2 = get_db()
        db2 = next(gen2)
        assert db2.scalar(select(User).where(User.email == "rolledback@taskflow.local")) is None
        gen2.close()
    finally:
        reset_engine_cache()
        get_settings.cache_clear()


def test_workspace_scoped_repository_isolates_tenants_and_soft_deletes(
    db_session: Session,
) -> None:
    owner = _create_user(db_session, "repo-owner@taskflow.local")
    ws_a = Workspace(name="Workspace A", slug="ws-a", owner_id=owner.id)
    ws_b = Workspace(name="Workspace B", slug="ws-b", owner_id=owner.id)
    db_session.add_all([ws_a, ws_b])
    db_session.flush()

    proj_a = Project(workspace_id=ws_a.id, owner_id=owner.id, name="Project A")
    proj_deleted = Project(
        workspace_id=ws_a.id,
        owner_id=owner.id,
        name="Deleted Project",
        deleted_at=utc_now(),
    )
    db_session.add_all([proj_a, proj_deleted])
    db_session.commit()

    repo = WorkspaceScopedRepository(db_session, Project)
    assert repo.get_in_workspace(workspace_id=ws_a.id, entity_id=proj_a.id) is not None
    # Cross-workspace fetch strictly blocked
    assert repo.get_in_workspace(workspace_id=ws_b.id, entity_id=proj_a.id) is None
    # Soft-deleted excluded by default, available when explicitly requested
    assert repo.get_in_workspace(workspace_id=ws_a.id, entity_id=proj_deleted.id) is None
    assert (
        repo.get_in_workspace(workspace_id=ws_a.id, entity_id=proj_deleted.id, include_deleted=True)
        is not None
    )


def test_record_audit_event_attaches_request_id(db_session: Session) -> None:
    actor = _create_user(db_session, "auditor@taskflow.local")
    token = request_id_ctx.set("req-audit-99")
    try:
        record_audit_event(
            db_session,
            action="auth.login",
            target_type="user",
            actor_id=actor.id,
            target_id=actor.id,
            metadata={"method": "password"},
        )
        db_session.commit()
    finally:
        request_id_ctx.reset(token)

    stored = db_session.scalar(select(AuditLog).where(AuditLog.action == "auth.login"))
    assert stored is not None
    assert stored.request_id == "req-audit-99"
    assert stored.metadata_json == {"method": "password"}


def test_actor_verification_and_system_role_separation(db_session: Session) -> None:
    unverified = _create_user(db_session, "unverified@taskflow.local", verified=False)
    inactive = _create_user(db_session, "inactive@taskflow.local", active=False)
    regular = _create_user(db_session, "regular@taskflow.local")
    sys_admin = _create_user(
        db_session, "sysadmin@taskflow.local", system_role=SystemRole.SYSTEM_ADMIN
    )

    with pytest.raises(ForbiddenError) as exc_unverified:
        require_active_verified_actor(ActorContext.from_user(unverified))
    assert exc_unverified.value.code == "EMAIL_NOT_VERIFIED"

    with pytest.raises(ForbiddenError) as exc_inactive:
        require_active_verified_actor(ActorContext.from_user(inactive))
    assert exc_inactive.value.code == "ACCOUNT_INACTIVE"

    with pytest.raises(ForbiddenError) as exc_non_admin:
        require_system_admin(ActorContext.from_user(regular))
    assert exc_non_admin.value.code == "ADMIN_FORBIDDEN"

    # System admin passes platform gate
    require_system_admin(ActorContext.from_user(sys_admin))


def test_rbac_workspace_isolation_and_project_membership_inheritance(db_session: Session) -> None:
    owner = _create_user(db_session, "owner@taskflow.local")
    admin = _create_user(db_session, "admin@taskflow.local")
    pm = _create_user(db_session, "pm@taskflow.local")
    member = _create_user(db_session, "member@taskflow.local")
    guest = _create_user(db_session, "guest@taskflow.local")
    outsider = _create_user(db_session, "outsider@taskflow.local")

    ws_a = Workspace(name="Alpha", slug="alpha", owner_id=owner.id)
    ws_b = Workspace(name="Beta", slug="beta", owner_id=outsider.id)
    db_session.add_all([ws_a, ws_b])
    db_session.flush()

    db_session.add_all(
        [
            WorkspaceMember(
                workspace_id=ws_a.id, user_id=owner.id, role=WorkspaceRole.WORKSPACE_OWNER
            ),
            WorkspaceMember(
                workspace_id=ws_a.id, user_id=admin.id, role=WorkspaceRole.WORKSPACE_ADMIN
            ),
            WorkspaceMember(
                workspace_id=ws_a.id, user_id=pm.id, role=WorkspaceRole.PROJECT_MANAGER
            ),
            WorkspaceMember(workspace_id=ws_a.id, user_id=member.id, role=WorkspaceRole.MEMBER),
            WorkspaceMember(workspace_id=ws_a.id, user_id=guest.id, role=WorkspaceRole.GUEST),
            WorkspaceMember(
                workspace_id=ws_b.id, user_id=outsider.id, role=WorkspaceRole.WORKSPACE_OWNER
            ),
        ]
    )
    project_a = Project(workspace_id=ws_a.id, owner_id=owner.id, name="Alpha Core")
    project_b = Project(workspace_id=ws_b.id, owner_id=outsider.id, name="Beta Secret")
    db_session.add_all([project_a, project_b])
    db_session.flush()

    # Assign member and guest explicitly to project_a; leave pm unassigned initially
    db_session.add_all(
        [
            ProjectMember(project_id=project_a.id, user_id=member.id, added_by_id=owner.id),
            ProjectMember(project_id=project_a.id, user_id=guest.id, added_by_id=owner.id),
        ]
    )
    db_session.commit()

    owner_ctx = ActorContext.from_user(owner)
    admin_ctx = ActorContext.from_user(admin)
    pm_ctx = ActorContext.from_user(pm)
    member_ctx = ActorContext.from_user(member)
    guest_ctx = ActorContext.from_user(guest)
    outsider_ctx = ActorContext.from_user(outsider)

    # 1. Cross-workspace access strictly denied
    with pytest.raises(ForbiddenError):
        require_workspace_permission(
            db_session,
            actor=outsider_ctx,
            workspace_id=ws_a.id,
            permission=Permission.WORKSPACE_READ,
        )

    # 2. Cross-workspace project probe returns 404 without leaking existence
    with pytest.raises(NotFoundError):
        require_project_access(
            db_session,
            actor=owner_ctx,
            workspace_id=ws_a.id,
            project_id=project_b.id,
            permission=Permission.PROJECT_READ,
        )

    # 3. Owner and Admin have implicit project access without ProjectMember row (DEC-022)
    _, loaded_for_owner = require_project_access(
        db_session,
        actor=owner_ctx,
        workspace_id=ws_a.id,
        project_id=project_a.id,
        permission=Permission.PROJECT_DELETE,
    )
    assert loaded_for_owner.id == project_a.id

    require_project_access(
        db_session,
        actor=admin_ctx,
        workspace_id=ws_a.id,
        project_id=project_a.id,
        permission=Permission.PROJECT_EDIT,
    )

    # Admin cannot delete workspace or transfer ownership (Owner only)
    assert not has_workspace_permission(WorkspaceRole.WORKSPACE_ADMIN, Permission.WORKSPACE_DELETE)
    assert not has_workspace_permission(
        WorkspaceRole.WORKSPACE_ADMIN, Permission.WORKSPACE_TRANSFER_OWNERSHIP
    )

    # 4. Unassigned PM is blocked from project_a until explicitly added (DEC-022)
    with pytest.raises(ForbiddenError):
        require_project_access(
            db_session,
            actor=pm_ctx,
            workspace_id=ws_a.id,
            project_id=project_a.id,
            permission=Permission.PROJECT_READ,
        )

    # 5. Assigned Member can create tasks, but cannot delete tasks or create projects
    require_project_access(
        db_session,
        actor=member_ctx,
        workspace_id=ws_a.id,
        project_id=project_a.id,
        permission=Permission.TASK_CREATE,
    )
    with pytest.raises(ForbiddenError):
        require_project_access(
            db_session,
            actor=member_ctx,
            workspace_id=ws_a.id,
            project_id=project_a.id,
            permission=Permission.TASK_DELETE,
        )
    with pytest.raises(ForbiddenError):
        require_workspace_permission(
            db_session,
            actor=member_ctx,
            workspace_id=ws_a.id,
            permission=Permission.PROJECT_CREATE,
        )

    # 6. Assigned Guest can read project/tasks & update assigned status,
    #    but cannot create tasks or list workspace members
    require_project_access(
        db_session,
        actor=guest_ctx,
        workspace_id=ws_a.id,
        project_id=project_a.id,
        permission=Permission.TASK_READ,
    )
    with pytest.raises(ForbiddenError):
        require_project_access(
            db_session,
            actor=guest_ctx,
            workspace_id=ws_a.id,
            project_id=project_a.id,
            permission=Permission.TASK_CREATE,
        )
    with pytest.raises(ForbiddenError):
        require_workspace_permission(
            db_session,
            actor=guest_ctx,
            workspace_id=ws_a.id,
            permission=Permission.MEMBER_LIST,
        )
