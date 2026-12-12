# TaskFlow — Database Schema Specification (`TF-020`)

**Document:** `Docs/Database.md`  
**Task ID:** `TF-020` — Define initial database schema  
**Target Engine:** PostgreSQL 16+ (portable SQLAlchemy 2.0 metadata compatible with SQLite in-memory unit tests)  
**Source References:** `Docs/PRD.md` (§15), `Docs/DECISIONS.md` (`DEC-001`–`DEC-022`), `Docs/MVP_SCOPE.md`

---

## 1. Design Principles

1. **UUID Primary Keys:** Every core entity uses a UUID primary key (`sqlalchemy.Uuid`), generated in Python (`uuid.uuid4`) for predictable references and non-enumerable external IDs.
2. **Deterministic Naming Conventions:** All primary keys (`pk_`), foreign keys (`fk_`), unique constraints (`uq_`), check constraints (`ck_`), and indexes (`ix_`) follow a uniform `MetaData` naming convention (`backend/app/core/db_base.py`) so Alembic migrations (`TF-021`) are reproducible and reversible.
3. **Workspace Isolation:** Workspace-scoped resources (`projects`, `tasks`, `task_labels`, `workspace_members`, `workspace_invitations`, `audit_logs`) carry an explicit `workspace_id` foreign key and composite indexes so queries are always tenant-scoped.
4. **UTC Timestamps & Calendar Dates (`DEC-007`):** System timestamps (`created_at`, `updated_at`, `completed_at`, `archived_at`, `deleted_at`, `expires_at`) use `TIMESTAMP WITH TIME ZONE` stored in UTC. Deadlines (`start_date`, `due_date`, `deadline`) use calendar `DATE` values.
5. **Non-Destructive Lifecycle (`DEC-013`, `DEC-014`, `DEC-019`, `DEC-020`):**
   - `archived_at` supports non-destructive archiving for workspaces, projects, and tasks.
   - `deleted_at` supports 30-day soft-delete recovery windows before background purge.
   - `audit_logs` is append-only and uses `ON DELETE SET NULL` for `workspace_id` and `actor_id` so audit records survive ordinary resource deletions for the 365-day retention window.
6. **Portable Constrained Enums:** Domain enums (`system_role`, `workspace_role`, `project_status`, `task_status`, `task_priority`, etc.) use `VARCHAR` columns backed by database `CHECK` constraints (`native_enum=False`) to enforce exact valid values while keeping Alembic migrations straightforward.

---

## 2. Core Entity-Relationship Diagram

```mermaid
erDiagram
    users ||--o{ user_sessions : "has"
    users ||--o{ auth_tokens : "has"
    users ||--o{ workspaces : "owns"
    users ||--o{ workspace_members : "belongs_to"
    workspaces ||--o{ workspace_members : "contains"
    workspaces ||--o{ workspace_invitations : "issues"
    workspaces ||--o{ projects : "contains"
    users ||--o{ projects : "owns"
    projects ||--o{ project_members : "has"
    users ||--o{ project_members : "participates_in"
    workspaces ||--o{ tasks : "scopes"
    projects ||--o{ tasks : "contains"
    tasks ||--o{ tasks : "parent_of"
    tasks ||--o{ task_assignees : "assigned_to"
    users ||--o{ task_assignees : "assigned"
    workspaces ||--o{ task_labels : "defines"
    tasks ||--o{ task_label_links : "tagged_with"
    task_labels ||--o{ task_label_links : "applied_to"
    workspaces ||--o{ audit_logs : "records"
    users ||--o{ audit_logs : "performs"
```

---

## 3. Core Tables, Constraints, and Indexes

### 3.1 Identity & Authentication (`users`, `user_sessions`, `auth_tokens`)

#### `users` (`backend/app/modules/users/models.py`)
| Column | Type | Constraints | Notes |
|---|---|---|---|
| `id` | `UUID` | PK | Primary identifier |
| `email` | `VARCHAR(255)` | NOT NULL, UNIQUE, INDEX | Lowercase normalized |
| `full_name` | `VARCHAR(100)` | NOT NULL | User display name |
| `password_hash` | `VARCHAR(255)` | NOT NULL | Argon2id hash |
| `system_role` | `VARCHAR(32)` | NOT NULL, CHECK (`system_admin`, `regular_user`) | Default `regular_user` |
| `avatar_url` | `VARCHAR(500)` | NULL | Optional profile image reference |
| `timezone` | `VARCHAR(64)` | NOT NULL | Default `UTC` (`DEC-007`) |
| `is_active` | `BOOLEAN` | NOT NULL | Default `true` |
| `email_verified_at` | `TIMESTAMPTZ` | NULL | Required for workspace access (`DEC-009`) |
| `deactivated_at` | `TIMESTAMPTZ` | NULL | Set on account deactivation (`DEC-019`) |
| `created_at`, `updated_at` | `TIMESTAMPTZ` | NOT NULL | UTC audit timestamps |
| `deleted_at` | `TIMESTAMPTZ` | NULL | Soft-delete grace marker |

#### `user_sessions` (`backend/app/modules/auth/models.py`)
- Tracks opaque rotating refresh tokens (`refresh_token_hash` UNIQUE SHA-256) and `token_family_id` for reuse detection (`DEC-010`).
- Columns: `id` (PK), `user_id` (FK `users.id` ON DELETE CASCADE, INDEX), `token_family_id` (UUID, INDEX), `refresh_token_hash` (`VARCHAR(64)`, UNIQUE, INDEX), `user_agent` (`VARCHAR(255)`), `ip_address` (`VARCHAR(64)`), `expires_at` (`TIMESTAMPTZ`, INDEX), `revoked_at` (`TIMESTAMPTZ`), `replaced_by_session_id` (FK `user_sessions.id` ON DELETE SET NULL), `created_at`, `updated_at`.
- Composite index: `(user_id, revoked_at, expires_at)` for active-session lookup and logout-all-sessions.

#### `auth_tokens` (`backend/app/modules/auth/models.py`)
- Single-use SHA-256 hashed tokens for email verification (24h, `DEC-009`) and password reset (1h, `DEC-011`).
- Columns: `id` (PK), `user_id` (FK `users.id` ON DELETE CASCADE, INDEX), `token_type` (`email_verification` | `password_reset`), `token_hash` (`VARCHAR(64)`, UNIQUE, INDEX), `expires_at` (`TIMESTAMPTZ`, INDEX), `used_at` (`TIMESTAMPTZ`), `created_at`.
- Composite index: `(user_id, token_type, used_at)`.

---

### 3.2 Workspaces & Membership (`workspaces`, `workspace_members`, `workspace_invitations`)

#### `workspaces` (`backend/app/modules/workspaces/models.py`)
- Columns: `id` (PK), `name` (`VARCHAR(120)`, NOT NULL), `slug` (`VARCHAR(120)`, NOT NULL, UNIQUE, INDEX), `description` (`TEXT`), `logo_url` (`VARCHAR(500)`), `owner_id` (FK `users.id` ON DELETE RESTRICT, INDEX — enforces single owner `DEC-001`), `settings_json` (`JSON`, NOT NULL), `archived_at` (`TIMESTAMPTZ`), `created_at`, `updated_at`, `deleted_at`.
- Composite index: `(owner_id, deleted_at)`.

#### `workspace_members` (`backend/app/modules/workspaces/models.py`)
- Columns: `id` (PK), `workspace_id` (FK `workspaces.id` ON DELETE CASCADE, INDEX), `user_id` (FK `users.id` ON DELETE CASCADE, INDEX), `role` (`workspace_owner` | `workspace_admin` | `project_manager` | `member` | `guest`), `joined_at` (`TIMESTAMPTZ`, NOT NULL), `created_at`, `updated_at`.
- Constraints: `UNIQUE(workspace_id, user_id)`.
- Composite indexes: `(workspace_id, role)` and `(user_id, workspace_id)` for fast workspace switching.

#### `workspace_invitations` (`backend/app/modules/workspaces/models.py`)
- Columns: `id` (PK), `workspace_id` (FK `workspaces.id` ON DELETE CASCADE, INDEX), `invited_by_id` (FK `users.id` ON DELETE SET NULL), `email` (`VARCHAR(255)`, NOT NULL, INDEX), `role` (`WorkspaceRole`), `token_hash` (`VARCHAR(64)`, UNIQUE, INDEX), `status` (`pending` | `accepted` | `rejected` | `canceled` | `expired`), `expires_at` (`TIMESTAMPTZ`, NOT NULL, INDEX), `accepted_at` (`TIMESTAMPTZ`), `created_at`, `updated_at`.
- Constraints: `CHECK(role != 'workspace_owner')` (ownership can only be transferred explicitly, never invited directly).
- Composite index: `(workspace_id, email, status)`.

---

### 3.3 Projects & Membership (`projects`, `project_members`)

#### `projects` (`backend/app/modules/projects/models.py`)
- Columns: `id` (PK), `workspace_id` (FK `workspaces.id` ON DELETE CASCADE, INDEX), `owner_id` (FK `users.id` ON DELETE RESTRICT, INDEX), `name` (`VARCHAR(160)`, NOT NULL), `description` (`TEXT`), `status` (`active` | `on_hold` | `completed` | `archived`), `priority` (`urgent` | `high` | `medium` | `low`), `start_date` (`DATE`), `deadline` (`DATE`), `archived_at` (`TIMESTAMPTZ`), `created_at`, `updated_at`, `deleted_at`.
- Constraints: `CHECK(deadline IS NULL OR start_date IS NULL OR deadline >= start_date)`.
- Composite index: `(workspace_id, status, archived_at, deleted_at)`.

#### `project_members` (`backend/app/modules/projects/models.py`)
- Enforces explicit project-level access for `Project Manager`, `Member`, and `Guest` (`DEC-022`).
- Columns: `id` (PK), `project_id` (FK `projects.id` ON DELETE CASCADE, INDEX), `user_id` (FK `users.id` ON DELETE CASCADE, INDEX), `added_by_id` (FK `users.id` ON DELETE SET NULL), `created_at` (`TIMESTAMPTZ`, NOT NULL).
- Constraints: `UNIQUE(project_id, user_id)`.
- Composite index: `(user_id, project_id)`.

---

### 3.4 Tasks, Assignees & Labels (`tasks`, `task_assignees`, `task_labels`, `task_label_links`)

#### `tasks` (`backend/app/modules/tasks/models.py`)
- Columns: `id` (PK), `workspace_id` (FK `workspaces.id` ON DELETE CASCADE, NOT NULL, INDEX), `project_id` (FK `projects.id` ON DELETE CASCADE, NOT NULL per `DEC-004`, INDEX), `parent_task_id` (FK `tasks.id` ON DELETE CASCADE, NULL — Wave 2 max-depth-1 subtasks), `created_by_id` (FK `users.id` ON DELETE RESTRICT, INDEX), `title` (`VARCHAR(240)`, NOT NULL), `description` (`TEXT`), `status` (`todo` | `in_progress` | `in_review` | `completed`, default `todo`), `priority` (`urgent` | `high` | `medium` | `low`, default `medium`), `start_date` (`DATE`), `due_date` (`DATE`), `position` (`INTEGER`, NOT NULL, default `0`), `completed_at` (`TIMESTAMPTZ`), `archived_at` (`TIMESTAMPTZ`), `created_at`, `updated_at`, `deleted_at`.
- Constraints:
  - `CHECK(due_date IS NULL OR start_date IS NULL OR due_date >= start_date)`
  - `CHECK(parent_task_id IS NULL OR parent_task_id != id)`
  - `CHECK(position >= 0)`
- Composite indexes:
  - `(project_id, status, position)` — Kanban column ordering and movement
  - `(workspace_id, due_date, status)` — Dashboard / My Tasks due-today & overdue queries
  - `(workspace_id, archived_at, deleted_at)` — Active workspace task scoping
  - `(project_id, priority)` — Priority filtering and sorting
  - `(parent_task_id)` — Subtask lookups

#### `task_assignees` (`backend/app/modules/tasks/models.py`)
- Supports multiple eligible assignees per task (`DEC-005`).
- Columns: `id` (PK), `task_id` (FK `tasks.id` ON DELETE CASCADE, INDEX), `user_id` (FK `users.id` ON DELETE CASCADE, INDEX), `assigned_by_id` (FK `users.id` ON DELETE SET NULL), `assigned_at` (`TIMESTAMPTZ`, NOT NULL).
- Constraints: `UNIQUE(task_id, user_id)`.
- Composite index: `(user_id, task_id)` for fast My Tasks lookups.

#### `task_labels` & `task_label_links` (`backend/app/modules/tasks/models.py`)
- `task_labels`: `id` (PK), `workspace_id` (FK `workspaces.id` ON DELETE CASCADE, INDEX), `name` (`VARCHAR(60)`, NOT NULL), `color` (`VARCHAR(20)`, NOT NULL, default `slate`), `created_at` (`TIMESTAMPTZ`). Constraint: `UNIQUE(workspace_id, name)`.
- `task_label_links`: composite PK `(task_id, label_id)` with `ON DELETE CASCADE` FKs and index on `label_id` for label-based filtering (`SEARCH-008`).

---

### 3.5 Security & Activity Audit (`audit_logs`)

#### `audit_logs` (`backend/app/modules/audit/models.py`)
- Append-only immutable event log (`AUDIT-001`–`AUDIT-004`, `DEC-020`).
- Columns: `id` (PK), `workspace_id` (FK `workspaces.id` ON DELETE SET NULL, NULL, INDEX), `actor_id` (FK `users.id` ON DELETE SET NULL, NULL, INDEX), `action` (`VARCHAR(100)`, NOT NULL, INDEX), `target_type` (`VARCHAR(60)`, NOT NULL, INDEX), `target_id` (`UUID`, NULL, INDEX), `metadata_json` (`JSON`, NOT NULL), `ip_address` (`VARCHAR(64)`), `request_id` (`VARCHAR(64)`, INDEX), `created_at` (`TIMESTAMPTZ`, NOT NULL, INDEX).
- Composite indexes: `(workspace_id, created_at)` and `(target_type, target_id, created_at)`.

---

## 4. Migration Workflow & Conventions (`TF-021`)

Schema evolution is managed exclusively through **Alembic** (`backend/alembic.ini`, `backend/alembic/env.py`, `backend/alembic/versions/`).

### 4.1 Applying Migrations
From `backend/` (with `DATABASE_URL` configured via environment or `backend/.env`):

```powershell
# Apply all pending migrations to latest revision
.\.venv\Scripts\alembic upgrade head

# Inspect current applied revision and history
.\.venv\Scripts\alembic current
.\.venv\Scripts\alembic history

# Preview generated SQL without touching the database
.\.venv\Scripts\alembic upgrade head --sql
```

### 4.2 Creating a New Versioned Migration
1. Update the SQLAlchemy model(s) under `backend/app/modules/<module>/models.py` and ensure any new model is imported in `backend/app/core/models.py`.
2. Generate a timestamped migration script:
   ```powershell
   .\.venv\Scripts\alembic revision --autogenerate -m "short_snake_case_description"
   ```
3. **Review the generated file manually** (check `upgrade()` and `downgrade()`, data backfill needs, index locks, and foreign keys).
4. Validate cleanly: run `pytest tests/test_migrations.py` (verifies clean `upgrade head`, zero `compare_metadata` drift, `downgrade base`, and PostgreSQL SQL generation) plus `ruff`, `mypy`, `pyright`, and `pyrefly`.

### 4.3 Safety Rules (`AGENT.md` §10)
- Never edit or delete a migration that has already been applied to shared/staging/production environments—create a new forward migration instead.
- Never hardcode database credentials in `alembic.ini`; `env.py` always reads `DATABASE_URL` from `app.core.config.get_settings()`.
- Destructive column/table drops require an explicit expand-and-contract plan and stakeholder approval.

---

## 5. Wave 2 Schema Extensions (Planned)

Tables for Wave 2 features (`comments`, `attachments`, `task_checklists`, `notifications`) will be added incrementally via versioned Alembic migrations (`TF-021`) when their respective epics (`Epic 8`, `Epic 9`) begin, preserving clean separation and zero unused tables in Wave 1.
