# TaskFlow — Confirmed MVP Scope (`TF-001`)

**Document:** `Docs/MVP_SCOPE.md`  
**Task ID:** `TF-001` — Confirm MVP scope  
**Status:** Proposed baseline for stakeholder sign-off (ready for execution unless amended)  
**Source References:** `Docs/PRD.md` (v1.0), `Docs/Design.md` (v1.0), `Docs/Plan.md`, `Docs/Task.md`, `AGENT.md`

---

## 1. Purpose

This document establishes the agreed **P0 / P1 / P2** release scope for TaskFlow, reconciles priority differences between `Docs/PRD.md` and `Docs/Plan.md` / `Docs/Task.md`, documents all deferred and out-of-scope features, and defines the scope-change review process.

This deliverable satisfies the acceptance criteria for **`TF-001`**:
- P0/P1/P2 scope is agreed.
- Deferred features are documented.
- Scope changes have an agreed review process.

> **Boundary note:** Detailed policy decisions (exact RBAC permission matrix, task status transition rules, account lifecycle policies, and retention/deletion rules) are tracked separately under **`TF-002`** and are intentionally not decided here.

---

## 2. Priority Definitions and Release Waves

To honor both `Docs/PRD.md` (full Initial Release v1 requirements) and `Docs/Plan.md` / `Docs/Task.md` (incremental, core-first delivery), release scope is structured into three priority tiers across two Initial Release waves plus Deferred/Post-v1:

| Tier | Delivery Target | Meaning |
|---|---|---|
| **P0 — Core MVP** | **Initial Release — Wave 1 (Core MVP)** | Release-critical foundation and end-to-end work-management loop. Must be complete, tested, secure, accessible, and deployable before expanding scope. |
| **P1 — Initial Release Enhancements** | **Initial Release — Wave 2 (Full v1)** | Important v1 capabilities layered on top of a stable Core MVP (collaboration, notifications, extended dashboards, settings, and administration). Required for full PRD v1 launch unless formally deferred. |
| **P2 — Optional / Deferred** | **Post-v1 or Explicitly Promoted** | Optional or staged capabilities excluded from Wave 1 and Wave 2 unless explicitly promoted through the scope-change review process. |

---

## 3. Agreed P0 / P1 / P2 Scope

### 3.1 P0 — Core MVP (Initial Release — Wave 1)

| Domain | Included Capabilities | PRD Requirements | Task.md IDs |
|---|---|---|---|
| **Product Validation & Setup** | Confirmed MVP scope, critical product decisions (RBAC, statuses, account lifecycle, retention), and delivery/backlog tracking | §5, §22 | `TF-001`–`TF-003` |
| **Engineering Foundation** | Repository & modular-monolith layout (`frontend/` React+TS+Vite, `backend/` FastAPI+SQLAlchemy+Alembic, Docker Compose), lint/format/typecheck, env validation, CI pipeline, API/error/logging conventions, responsive base app shell & design tokens | §13, §14, §18.1, §18.3 | `TF-010`–`TF-015` |
| **Database & Core Architecture** | PostgreSQL schema, versioned Alembic migrations, UUIDs/constraints/indexes, service & repository boundaries, authorization enforcement pattern, baseline unit & DB integration tests | §10.8, §15 | `TF-020`–`TF-022`, `TF-024` |
| **Authentication & Accounts (Core)** | User registration, email verification flow, login, logout, secure password hashing, password reset & change, secure session & refresh-token lifecycle, auth rate limiting, basic profile editing | `AUTH-001`–`AUTH-010`, `AUTH-012`, `AUTH-016`, `SET-001`, `SET-002`, `SET-005` | `TF-030`–`TF-032` |
| **Workspaces, Membership & RBAC (Core)** | Create & edit workspaces (name, description, settings), workspace switcher, invite members by email, accept/cancel invitations with expiry, remove members, assign/change roles, view members, default-deny server-side RBAC, strict cross-workspace isolation | `WS-001`, `WS-002`, `WS-006`, `WS-008`–`WS-010`, `WS-013`, `MEM-001`, `MEM-002`, `MEM-004`, `MEM-006`–`MEM-009`, `MEM-011`, §7.4 | `TF-040`–`TF-043` |
| **Project Management (Core)** | Create, edit, archive, list, and view projects within workspaces; name, status, priority, owner, project members, progress indicator, and project overview screen | `PROJ-001`, `PROJ-002`, `PROJ-004`, `PROJ-006`, `PROJ-008`, `PROJ-009`, `PROJ-011`, `PROJ-012`, `PROJ-014`, `PROJ-015` | `TF-050`–`TF-053` |
| **Core Task Lifecycle** | Create, view, edit, and archive tasks inside authorized projects; title, description, default statuses (`To Do`, `In Progress`, `In Review`, `Completed`), default priorities (`Urgent`, `High`, `Medium`, `Low`), assignment to eligible members, due dates, completion tracking | `TASK-001`, `TASK-002`, `TASK-004`, `TASK-006`, `TASK-008`, `TASK-009`, `TASK-011`, `TASK-012`, `TASK-015`, `STATUS-001`–`STATUS-005`, `PRIORITY-001`–`PRIORITY-004` | `TF-060`–`TF-066` |
| **Task Views, Search, Filters & Sorting** | Kanban board grouped by status with drag-and-drop and keyboard-accessible status transitions, structured List view with inline permitted edits, view switching, permission-scoped task & project search, combinable filters (status, priority, assignee, deadline, project, labels when available), stable sorting | `VIEW-001`–`VIEW-015`, `TASK-017`–`TASK-019`, `SEARCH-001`, `SEARCH-002`, `SEARCH-004`–`SEARCH-010` | `TF-070`–`TF-076` |
| **Core Dashboards (User & Project)** | Permission-scoped user dashboard (user tasks, due today, upcoming, overdue, completed, assigned projects) and project overview metrics (progress, total/completed/pending/overdue counts, project members) | `DASH-001`–`DASH-005`, `DASH-008`, `DASH-010`–`DASH-014`, `DASH-017` | Integrated in `TF-052` / core dashboard milestone |
| **Core Security & Activity Recording** | Immutable backend recording of critical security and domain events (auth, membership/role changes, workspace/project/task mutations) with actor, event, target, timestamp, and safe context | `AUDIT-001`–`AUDIT-004` | Integrated across `TF-022`, `TF-030`–`TF-032`, `TF-040`–`TF-043`, `TF-050`–`TF-053`, `TF-060`–`TF-066` |
| **Quality, Accessibility, Security & Launch Readiness** | Unit, integration, and MVP E2E tests; RBAC & isolation security verification; responsive desktop/tablet/mobile & keyboard/WCAG accessibility baseline; staging/prod configuration, CI/CD deployment pipeline, structured logging, health checks, smoke tests | §10.1, §10.6, §11, §17, §18 | `TF-110`–`TF-114`, `TF-116`, `TF-120`–`TF-124` |

### 3.2 P1 — Initial Release Enhancements (Initial Release — Wave 2)

| Domain | Included Capabilities | PRD Requirements | Task.md IDs |
|---|---|---|---|
| **Development Seed Data** | Deterministic local development and test seed data without real user secrets | §17 | `TF-023` |
| **Extended Account & Settings** | Account recovery UX polish, logout from all sessions, profile avatar upload, login history, theme preference, account deactivation | `AUTH-011`, `AUTH-013`–`AUTH-015`, `SET-003`, `SET-004`, `SET-006`, `SET-008` | `TF-033`, `TF-034`, `TF-100` |
| **Extended Workspace, Membership & Project Lifecycle** | Workspace settings UI, logo management, archive/restore/delete policies, ownership transfer, invitation reject/resend, role permission boundaries, project description/dates/labels/delete/restore/activity, task delete/restore/start date/labels/duplication | `WS-003`–`WS-005`, `WS-007`, `WS-011`, `WS-012`, `MEM-003`, `MEM-005`, `MEM-010`, `PROJ-003`, `PROJ-005`, `PROJ-007`, `PROJ-010`, `PROJ-013`, `PROJ-016`, `TASK-003`, `TASK-005`, `TASK-007`, `TASK-010`, `TASK-013`, `TASK-016` | `TF-044`, `TF-054`, `TF-067`, `TF-101`, `TF-102` |
| **Collaboration, Breakdown & Attachments** | Task comments (add comments in context), member `@mentions`, chronological task activity timeline UI, subtasks (parent-child task records), lightweight checklists with progress display, validated & permission-controlled private file attachments | `COLLAB-001`, `COLLAB-005`–`COLLAB-008`, `SUB-001`–`SUB-009`, `FILE-001`–`FILE-009`, `TASK-020` | `TF-080`, `TF-082`, `TF-083`, `TF-084`, `TF-085`, `TF-086` |
| **Notifications** | Notification event taxonomy, persistent in-app notifications, read/unread & mark-all-read, notification inbox UI, email notifications & scheduled deadline reminders via Redis/Celery, WebSocket real-time delivery | `NOTIF-001`–`NOTIF-004`, `NOTIF-006`–`NOTIF-009` | `TF-090`–`TF-092` |
| **Extended Dashboards, Member Search & Administration** | Dashboard charts (status/priority distribution, productivity summary, recent activity), member search, System Admin dashboard, user administration, workspace monitoring, security & audit log viewer UI | `DASH-006`, `DASH-007`, `DASH-009`, `DASH-015`, `DASH-016`, `DASH-018`–`DASH-027`, `SEARCH-003`, `ADMIN-001`–`ADMIN-009`, `AUDIT-005`, `AUDIT-006` | `TF-104` (viewer UI) + Admin tasks |
| **Operational Hardening** | Performance benchmarking & query tuning, backup & restore validation, release notes & launch communication | §10.2, §18.5 | `TF-115`, `TF-117`, `TF-125` |

### 3.3 P2 — Optional / Confirm or Defer

The following capabilities are **excluded from Core MVP (Wave 1)** and **not committed for Wave 2** unless promoted via Section 6:

| Capability | PRD Reference | Task.md ID | Current Disposition |
|---|---|---|---|
| **Calendar view** | `VIEW-016`–`VIEW-020`, §5.1 | `TF-103` | Deferred to P2; omit from primary navigation until explicitly approved. |
| **Comment editing/deletion advanced rules** | `COLLAB-002`, `COLLAB-003` | `TF-081` | Basic comment creation in Wave 2; edit/delete policy details staged as P2. |
| **Threaded comment replies** | `COLLAB-004` | — | Deferred to Post-v1. |
| **Notification preferences UI** | `NOTIF-005` | `TF-093` | Deferred to P2; sensible defaults applied in Wave 2. |
| **External delivery retry tuning & extra channels** | §7.13 (extends email delivery) | `TF-094` | Core async email notifications live in Wave 2 (P1); advanced retry tuning and additional external delivery channels are deferred to P2. |
| **Two-factor authentication (2FA)** | `AUTH-017` | — | Deferred to Post-v1. |
| **Google OAuth sign-in** | `AUTH-018` | — | Deferred to Post-v1. |
| **Custom task statuses** | `STATUS-006` | — | Deferred to Post-v1; fixed 4-status workflow in v1. |
| **Estimated effort field** | `TASK-014` | — | Deferred to Post-v1. |
| **Project templates** | `PROJ-017` | — | Deferred to Post-v1. |
| **Saved filters** | `SEARCH-011` | — | Deferred to Post-v1 (`Design.md` §11.4). |
| **Language / i18n preferences** | `SET-007` | — | Deferred to Post-v1. |

---

## 4. Reconciliation of Document Conflicts (`PRD.md` vs. `Plan.md` / `Task.md`)

Per `AGENT.md` §2, conflicts between source documents must be surfaced explicitly rather than resolved silently:

| Area | `PRD.md` Priority | `Plan.md` / `Task.md` Priority | Agreed Resolution |
|---|---|---|---|
| **Subtasks & Checklists** (`SUB-001`–`SUB-009`) | P0 (create/edit/status/checklist) / P1 (delete/assign/due) | `TF-083` P1 (subtasks), `TF-084` P2 (checklists) | **Sequence in Wave 2 (P1):** Keep Core MVP focused on top-level task lifecycle first; deliver both subtasks and checklists together in Wave 2 before full v1 launch so PRD v1 scope is preserved without delaying Wave 1. |
| **Comments & Mentions** (`COLLAB-001`, `005`, `007`, `008`) | P0 (add/mention/display) / P1 (`COLLAB-002`, `003` edit/delete) | `TF-080` P1 (comments), `TF-085` P2 (mentions), `TF-081` P2 (edit/delete) | **Sequence in Wave 2 (P1) & P2:** Build comment creation + mentions (`COLLAB-001`, `005`–`008`) in Wave 2 once tasks and RBAC are stable; stage comment editing/deletion rules (`COLLAB-002`, `003`, `TF-081`) in P2 unless promoted. |
| **File Attachments** (`FILE-001`–`FILE-009`) | P0 (upload/download/validate/RBAC) / P1 (delete) | `TF-086` P1 (subject to storage & security design) | **Sequence in Wave 2 (P1):** Requires object storage setup and security validation; build after core task management is verified. |
| **In-App Notifications** (`NOTIF-001`–`004`, `008`) | P0 | `TF-090`–`TF-092` P1 | **Sequence in Wave 2 (P1):** Deliver after collaboration events exist so notification triggers cover assignments, comments, mentions, and invitations cohesively. |
| **Sorting** (`SEARCH-010`, `TASK-017`) | P0 | `TF-076` P1 (though `Plan.md` §3 lists basic sorting as P0) | **Promote to P0 (Wave 1):** Basic task sorting (due date, priority, status, created/updated date, title) is included in Core MVP List/Board views to match `PRD.md` and `Plan.md` §3. |
| **Audit Logs** (`AUDIT-001`–`006`) | P0 (recording & protection) / P1 (viewer UI) | `TF-104` P2 | **Split across Wave 1 & Wave 2:** Immutable backend recording of critical security/domain events (`AUDIT-001`–`004`) is **P0 (Wave 1)**; the System Admin audit log viewer/filter UI (`AUDIT-005`–`006`, `TF-104`) is **P1 (Wave 2)**. |
| **User & Project Dashboards** (`DASH-001`–`018`) | P0 (core summaries & counts) / P1 (charts & activity) | Included under `TF-052` (project overview) and Phase 9 | **Split across Wave 1 & Wave 2:** Core task/project summary metrics (`DASH-001`–`005`, `008`, `010`–`014`, `017`) are **P0 (Wave 1)**; analytical charts and activity feeds (`DASH-006`, `007`, `009`, `015`, `016`, `018`) are **P1 (Wave 2)**. |
| **Calendar View** (`VIEW-016`–`020`) | P1 (explicitly marked "scope to be confirmed") | `TF-103` P2 | **Confirm as P2 (Deferred):** Excluded from Wave 1 and Wave 2 unless explicitly promoted via scope review. |

---

## 5. Explicitly Out-of-Scope Features (Initial Release v1)

Per `PRD.md` §5.2 and `Design.md` §4.2, the following capabilities are **out of scope** for Initial Release v1 and must **not** be implemented or exposed as non-functional/placeholder UI controls:

1. AI task assistant, AI-generated tasks/breakdowns, and AI project summaries.
2. Advanced workflow automation and custom workflow engines.
3. Recurring task automation.
4. Advanced Gantt charts and dependency-driven critical-path scheduling.
5. Time tracking and timesheets.
6. Advanced resource planning / capacity management.
7. Native mobile applications (iOS/Android).
8. Third-party integrations (Slack, Google Calendar, Google Drive, webhooks, external APIs).
9. Enterprise billing, subscriptions, and payment processing.
10. Complex enterprise reporting and custom BI exports.
11. Advanced project templates and custom fields.
12. Saved filter presets (`Design.md` §11.4).
13. Bulk task actions (unless explicitly promoted in `TF-002` / scope review).

---

## 6. Screen Scope Mapping (`Design.md` Alignment)

| Release Wave | Screens Included |
|---|---|
| **Wave 1 — Core MVP (P0)** | Registration, Login, Email Verification, Forgot Password, Password Reset, Dashboard (core summaries), My Tasks, Project List, Project Overview (core metrics), Project Kanban Board, Project Task List, Task Detail (core fields), Team / Member Management (core invites & roles), Workspace Settings (core details), User Profile & Settings (core profile & password) |
| **Wave 2 — Full v1 (P1)** | Task Detail extensions (subtasks, checklists, comments, mentions, attachments, activity timeline), Notification Center, Extended Workspace Settings (archive/delete/ownership transfer), Extended User Settings (avatar, sessions, theme, deactivation), Admin Dashboard, User Administration, Audit Log Viewer |
| **Deferred (P2)** | Calendar |

---

## 7. Scope-Change Review Process

To prevent silent scope creep or unauthorized feature removal (`AGENT.md` §2, §14; `Plan.md` §20):

1. **Change Proposal:** Any addition, removal, or P0/P1/P2 reprioritization must be proposed explicitly with:
   - Affected requirement IDs (`PRD.md`) and task IDs (`Task.md`).
   - Rationale and user value.
   - Impact on database schema, RBAC/security, UI screens, dependencies, and delivery wave.
2. **Trade-Off & Risk Assessment:**
   - Promoting a feature into **P0 (Wave 1)** requires confirming either an explicit milestone extension or deferring an equivalent non-blocking item.
   - Deferring a **P0** item requires confirming that security, workspace isolation, and core user journeys remain intact.
3. **Approval Gate:**
   - The **Product Owner / Repository Owner** must explicitly approve the change before implementation begins.
   - Coding agents must **not** silently expand scope, drop requirements, or change task priorities without recorded approval.
4. **Documentation Synchronization:**
   - Once approved, update `Docs/MVP_SCOPE.md`, `Docs/PROGRESS.md`, and any impacted sections of `Docs/PRD.md`, `Docs/Design.md`, `Docs/Plan.md`, or `Docs/Task.md` prior to implementing the changed scope.
