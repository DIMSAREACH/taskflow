# TaskFlow — System Architecture & Module Boundaries (`TF-022`)

**Document:** `Docs/Architecture.md`  
**Task ID:** `TF-022` — Establish data access and service boundaries  
**Architecture Style:** Modular Monolith  
**Source References:** `AGENT.md` (§7, §9), `Docs/PRD.md` (§14), `Docs/DECISIONS.md` (`DEC-001`, `DEC-002`, `DEC-022`), `Docs/CONVENTIONS.md`, `Docs/Database.md`

---

## 1. Modular Monolith Overview

TaskFlow is organized as a **modular monolith** with strict internal layer boundaries and domain-oriented packages under `backend/app/modules/` and `frontend/src/features/`.

```mermaid
flowchart TD
    UI["Frontend (React + TypeScript + TanStack Query)"] -->|REST /api/v1 + X-Request-Id| API["HTTP Routers (app/api/v1 & modules/*/router.py)"]
    API --> SVC["Application Services (modules/*/service.py)"]
    SVC --> AUTHZ["Authorization Guard (app/core/authorization.py)"]
    SVC --> AUDIT["Audit Service (modules/audit/service.py)"]
    SVC --> REPO["Repositories (modules/*/repository.py)"]
    AUTHZ --> DB[("PostgreSQL / SQLAlchemy 2.0")]
    AUDIT --> DB
    REPO --> DB
```

---

## 2. Backend Layer Responsibilities & Dependency Rules

| Layer | Location | Responsibilities | Forbidden Actions |
|---|---|---|---|
| **HTTP Router / Transport** | `app/api/v1/`, `app/modules/*/router.py` | Parse/validate Pydantic DTOs, extract authenticated `ActorContext` and `db` session via FastAPI DI, delegate to a service, return response DTOs | Direct SQLAlchemy queries, raw business logic, skipping authorization guards |
| **Application Service** | `app/modules/*/service.py` | Enforce domain invariants, invoke `app/core/authorization.py` checks, coordinate multi-step transactions, emit immutable `AuditLog` records, call other modules via their service layer | Returning raw HTTP responses, bypassing RBAC checks, accessing another module's private repository directly |
| **Authorization Guard** | `app/core/authorization.py` | Default-deny server-side RBAC evaluation (`SystemRole`, `WorkspaceRole`, explicit `ProjectMember` inheritance, cross-workspace isolation) | Trusting client-supplied role flags or UI visibility |
| **Repository / Data Access** | `app/core/repository.py`, `app/modules/*/repository.py` | Encapsulate SQLAlchemy 2.0 queries, enforce mandatory `workspace_id` scoping (`WorkspaceScopedRepository`), filter soft-deleted rows cleanly | Committing transactions implicitly, performing HTTP/auth formatting |
| **Core Infrastructure** | `app/core/` | Settings (`config.py`), DB engine/sessions (`database.py`), declarative `Base` (`db_base.py`), logging (`logging.py`), errors (`errors.py`), middleware (`middleware.py`), pagination (`pagination.py`) | Importing domain-specific business services |

---

## 3. Data Access & Transaction Lifecycle

1. **Engine & Session Management (`backend/app/core/database.py`):**
   - `create_db_engine()` creates a SQLAlchemy 2.0 `Engine` with `pool_pre_ping=True`, automatic `PRAGMA foreign_keys=ON` for SQLite test runs, and `StaticPool` when targeting `sqlite:///:memory:`.
   - `get_db()` yields a request-scoped `Session` (`autoflush=False`, `expire_on_commit=False`). If any exception escapes the route/service, `get_db()` rolls back automatically before closing the session.
2. **Transaction Ownership:**
   - Services own explicit `db.commit()` (or `db.flush()` when composing multiple operations inside a single atomic unit of work) so domain mutations and their corresponding `AuditLog` rows commit or roll back atomically.
3. **Workspace-Scoped Data Access (`backend/app/core/repository.py`):**
   - `BaseRepository[ModelT]` provides consistent `get_by_id`, `add`, `delete`, and `flush` primitives.
   - `WorkspaceScopedRepository[ModelT]` requires `workspace_id` on entity lookups (`get_in_workspace`) and excludes soft-deleted rows (`deleted_at IS NULL`) by default, structurally preventing cross-tenant IDOR/BOLA bugs.

---

## 4. Authorization Enforcement Pattern (`backend/app/core/authorization.py`)

Every protected service entry point follows a **default-deny, server-side** check sequence:

1. **Identity & Account Gate (`require_active_verified_actor`):**
   - Rejects deactivated users (`403 ACCOUNT_INACTIVE`) and unverified accounts (`403 EMAIL_NOT_VERIFIED`, `DEC-009`).
2. **System Role Gate (`require_system_admin`):**
   - Restricts `/api/v1/admin/*` strictly to `SystemRole.SYSTEM_ADMIN`. Workspace roles never grant platform privileges (`DEC-001`).
3. **Workspace Membership & Permission Gate (`require_workspace_permission`):**
   - Verifies an active `WorkspaceMember` record exists for `(workspace_id, actor.user_id)` and that the requested `Permission` is granted by `ROLE_PERMISSIONS[membership.role]`.
   - Rejects non-members and unauthorized roles with `403 FORBIDDEN`.
4. **Project Access Gate (`require_project_access`):**
   - Runs `require_workspace_permission` first.
   - Verifies the target `Project` exists inside the caller's `workspace_id` (and is not soft-deleted); cross-workspace project IDs fail with `404 NOT_FOUND` without leaking existence.
   - Grants implicit workspace-wide project access to `Workspace Owner` and `Workspace Admin`, while requiring an explicit `ProjectMember` row for `Project Manager`, `Member`, and `Guest` (`DEC-022`).

---

## 5. Immutable Audit Trail (`backend/app/modules/audit/service.py`)

Critical security and domain operations call `record_audit_event(db, ...)` inside the same transaction as the state change. It automatically attaches the active `request_id` from `request_id_ctx` and writes an append-only `AuditLog` record containing actor, workspace, action, target, and safe non-sensitive metadata (`AUDIT-001`–`AUDIT-004`).
