# TaskFlow — Critical Product & Architecture Decisions (`TF-002`)

**Document:** `Docs/DECISIONS.md`  
**Task ID:** `TF-002` — Resolve critical product decisions  
**Status:** Proposed baseline for stakeholder sign-off (authoritative implementation defaults unless amended via `Docs/MVP_SCOPE.md` §7)  
**Source References:** `Docs/PRD.md` (§7.4, §9, §22), `Docs/Design.md` (§21), `Docs/Plan.md` (§4), `Docs/Task.md` (`TF-002`), `Docs/MVP_SCOPE.md`, `AGENT.md`

---

## 1. Purpose and Acceptance Criteria

This document resolves the critical open product and design decisions required before designing the database schema (`TF-020`), implementing RBAC (`TF-043`), defining task validation (`TF-060`), and building authentication (`TF-030`–`TF-032`).

This deliverable satisfies all acceptance criteria for **`TF-002`**:
- Roles and permissions are defined (Section 2).
- Task status and core work-item rules are defined (Section 3).
- Account lifecycle and session security rules are defined (Section 4).
- Data retention, archiving, and deletion expectations are documented (Section 5).
- Critical decisions have explicit owners (Section 7 Decision Register, mapping all 22 items from `PRD.md` §22 and all 18 items from `Design.md` §21).

---

## 2. Roles, Inheritance, and RBAC Permission Matrix

### 2.1 Role Separation and Security Invariants (`DEC-001`)
1. **Strict System vs. Workspace Separation:**
   - **System roles:** `System Administrator`, `Regular User`.
   - **Workspace roles:** `Workspace Owner`, `Workspace Admin`, `Project Manager`, `Member`, `Guest`.
   - Workspace roles **never** grant platform/system privileges.
   - `System Administrator` has platform administration capabilities (user status management, workspace metadata oversight, system health, audit logs) exclusively through dedicated `/api/v1/admin/*` endpoints; all admin actions are audit-logged and do not silently bypass tenant boundaries on ordinary workspace routes.
2. **Default-Deny Server-Side Enforcement:** Every protected API endpoint and service operation checks authentication, workspace membership, and resource-level authorization on the backend. UI visibility is strictly convenience, never a security boundary.
3. **No Self-Escalation:** No user may assign a role higher than their own, change their own workspace role, or remove the sole `Workspace Owner`.
4. **Single Owner Invariant:** Every active workspace has **exactly one** `Workspace Owner` at all times. Ownership changes only via an explicit, confirmed ownership-transfer flow.

### 2.2 Workspace & Project Membership Inheritance (`DEC-002`, `DEC-022`)
- **Workspace boundary first:** Every project participant must hold an active membership in the parent workspace (including `Guest` users, who are workspace members with the restricted `Guest` role). Cross-workspace access is strictly denied (`403` / `404` without resource existence leakage).
- **Implicit project oversight for Workspace leadership:** `Workspace Owner` and `Workspace Admin` have automatic access to all projects within their workspace without requiring explicit rows in `project_members`.
- **Explicit project membership for operational roles:** `Project Manager`, `Member`, and `Guest` only see and access projects to which they are explicitly added in `project_members`.
- **Creator auto-membership:** Creating a project automatically adds the creator to `project_members` and sets them as the initial project owner (`owner_id`), unless an authorized admin specifies another eligible workspace member.
- **Guest boundary (`DEC-002`):** `Guest` users can view only explicitly shared projects and their tasks, post comments (Wave 2), and update the status of tasks assigned to them. Guests **cannot** create projects, create/delete tasks, manage members, change workspace/project settings, or list workspace members outside their shared projects.

### 2.3 Detailed Permission Matrix (`DEC-001`)

Legend: **Allow** = permitted within scope; **Own / Assigned** = limited to own records or explicitly assigned projects/tasks; **Deny** = rejected server-side (`403 Forbidden`).

#### A. Platform (System-Level) Operations

| Operation | System Administrator | Regular User |
|---|---|---|
| Access `/admin` dashboard & health metrics (Wave 2) | Allow | Deny |
| View/manage platform user accounts & active status (Wave 2) | Allow | Deny |
| Grant/revoke `System Administrator` role (Wave 2) | Allow (cannot demote last System Admin) | Deny |
| View platform-wide audit logs (Wave 2) | Allow | Deny |
| Create a new workspace | Allow | Allow |
| Manage own profile, password & sessions | Allow | Allow |

#### B. Workspace & Membership Operations

| Operation | Workspace Owner | Workspace Admin | Project Manager | Member | Guest |
|---|---|---|---|---|---|
| View workspace details & switch into workspace | Allow | Allow | Allow | Allow | Allow (scoped) |
| Edit workspace name, description, settings, logo | Allow | Allow | Deny | Deny | Deny |
| Archive / restore workspace | Allow | Deny | Deny | Deny | Deny |
| Delete workspace (30-day soft delete) | Allow | Deny | Deny | Deny | Deny |
| Transfer workspace ownership | Allow | Deny | Deny | Deny | Deny |
| View workspace member list | Allow | Allow | Allow | Allow | Deny (shared project members only) |
| Invite members / cancel / resend invitations | Allow | Allow (up to `Project Manager` / `Member` / `Guest`) | Deny | Deny | Deny |
| Change workspace member roles | Allow (except self; transfer for Owner) | Allow (cannot promote to Owner/Admin or modify Owner/Admin) | Deny | Deny | Deny |
| Remove workspace members | Allow (except self) | Allow (cannot remove Owner or other Admins) | Deny | Deny | Deny |
| View workspace activity / workspace-scoped audit entries | Allow | Allow | Deny | Deny | Deny |

#### C. Project Operations (Within Active Workspace)

| Operation | Workspace Owner | Workspace Admin | Project Manager | Member | Guest |
|---|---|---|---|---|---|
| Create project | Allow | Allow | Allow | Deny | Deny |
| View project overview & task list/board | Allow (all projects) | Allow (all projects) | Assigned projects | Assigned projects | Assigned projects |
| Edit project metadata (name, description, status, priority, dates, labels) | Allow | Allow | Assigned projects | Deny | Deny |
| Manage project members (add/remove eligible workspace members) | Allow | Allow | Assigned projects | Deny | Deny |
| Archive / restore project | Allow | Allow | Assigned projects (project owner) | Deny | Deny |
| Delete project (30-day soft delete) | Allow | Allow | Deny | Deny | Deny |

#### D. Task, Collaboration & Attachment Operations (Within Authorized Project)

| Operation | Workspace Owner | Workspace Admin | Project Manager | Member | Guest |
|---|---|---|---|---|---|
| Create task (and subtasks/checklists in Wave 2) | Allow | Allow | Assigned projects | Assigned projects | Deny |
| View task details, comments, attachments, activity | Allow | Allow | Assigned projects | Assigned projects | Assigned projects |
| Edit task title, description, priority, due date, labels | Allow | Allow | Assigned projects | Assigned projects (created or assigned tasks; or any task in project if not locked—default: all tasks in assigned project except archive/delete) | Deny |
| Update task status (Kanban / List / Detail) | Allow | Allow | Assigned projects | Assigned projects | Assigned tasks only |
| Assign / unassign eligible project members | Allow | Allow | Assigned projects | Self-assign or assign within assigned project | Deny |
| Archive / restore task | Allow | Allow | Assigned projects | Own created tasks only | Deny |
| Delete task (30-day soft delete) | Allow | Allow | Assigned projects | Deny | Deny |
| Add comment & `@mention` eligible project members (Wave 2) | Allow | Allow | Assigned projects | Assigned projects | Assigned projects |
| Edit / delete own comment (P2 `TF-081`) | Allow (any comment delete; own edit) | Allow (any comment delete; own edit) | Own edit; assigned project delete | Own only | Own only |
| Upload / download task attachment (Wave 2) | Allow | Allow | Assigned projects | Assigned projects | Download only |
| Delete task attachment (Wave 2) | Allow | Allow | Assigned projects | Own uploaded only | Deny |

> **Member edit clarification:** Within an assigned project, `Member` users can collaboratively update task details, statuses, and assignments for tasks in their assigned projects, while destructive lifecycle actions (`archive` others' tasks, `delete` any task) remain restricted to `Project Manager`, `Workspace Admin`, and `Workspace Owner`.

---

## 3. Task Status, Field, and Project Rules

### 3.1 Task Status Workflow (`DEC-003`)
- **Fixed v1 Statuses:**
  1. `todo` — **To Do** (default on creation)
  2. `in_progress` — **In Progress**
  3. `in_review` — **In Review**
  4. `completed` — **Completed**
- **Transition Rules:**
  - All 4 statuses support **flexible transitions** (forward and backward, including reopening `completed` → `in_progress` or `todo`) so teams can work naturally on the Kanban board and List view.
  - Transitioning into `completed` sets `completed_at = now(UTC)`; transitioning out of `completed` clears `completed_at = NULL`.
  - Unknown or invalid status values are rejected with `422 Unprocessable Entity`.
  - Moving a task into an archived project or modifying an archived task's status is rejected with `409 Conflict` until restored.
  - Every status change writes an immutable activity/audit event.
- **Custom Statuses:** Deferred to Post-v1 (`STATUS-006`, P2).

### 3.2 Task Priority, Project Association, Assignment & Progress (`DEC-004`–`DEC-007`)
- **Priority Enum:** `urgent`, `high`, `medium` (default on creation), `low`.
- **Project Association (`DEC-004` / PRD #4):** Tasks **must** belong to a project (`project_id` required, non-null). Standalone project-less tasks are not supported in v1.
- **Multiple Assignees (`DEC-005` / PRD #3):** Supported via a `task_assignees` join table (`task_id`, `user_id`, `assigned_at`, `assigned_by`). Only active members authorized on the task's project (or Workspace Owner/Admin of the parent workspace) may be assigned. Removing a user from a workspace/project unassigns them from affected active tasks and logs the change.
- **Subtasks & Checklists (Wave 2):**
  - **Subtasks** are child `tasks` referencing `parent_task_id` inside the same project. Maximum nesting depth is **1** (a subtask cannot have child subtasks) to prevent cycles and keep UI predictable.
  - **Checklists** are lightweight ordered items (`task_checklists`) attached to a task with boolean completion state and `completed / total` progress display.
- **Project Progress Calculation (`DEC-006` / PRD #5):**
  - Formula: `progress_percent = round((completed_count / total_count) * 100)` over non-archived, non-deleted **top-level tasks** in the project (`0` when `total_count == 0`).
  - Subtasks and checklist items contribute to their parent task's detail progress, not double-counted in project totals.
- **Dates & Timezones (`DEC-007` / PRD #14):**
  - All audit/system timestamps (`created_at`, `updated_at`, `completed_at`, `archived_at`, `deleted_at`) are stored in **UTC** (`TIMESTAMPTZ`) and serialized in ISO-8601 UTC (`Z`).
  - Calendar dates (`start_date`, `due_date`) are stored as calendar **`DATE`** values (YYYY-MM-DD) so deadlines do not shift across timezones. Validation requires `due_date >= start_date` when both are provided.
  - "Due Today" and "Overdue" dashboard/filter computations evaluate against the authenticated user's timezone preference (defaulting to `UTC` if unset).

---

## 4. Account Lifecycle, Authentication, and Invitation Rules

### 4.1 Registration & Password Policy (`DEC-008`)
- **Required fields:** `full_name` (2–100 chars), `email` (RFC-valid, normalized lowercase, unique), `password` (12–128 characters, must include at least one uppercase letter, one lowercase letter, and one digit or symbol).
- **Password hashing:** Argon2id (`pwdlib` / `argon2-cffi`) with OWASP-recommended parameters; plaintext passwords are never logged or stored.
- **Enumeration resistance:** Registration, login, and password reset avoid leaking sensitive account state where required (login returns generic `"Invalid email or password"`; forgot-password always returns generic `"If an account exists for that email, reset instructions have been sent"`).

### 4.2 Email Verification Policy (`DEC-009`)
- **Verification required:** Newly registered accounts have `email_verified_at = NULL`. Unverified users **cannot** create/access workspaces, projects, or tasks; attempting to sign in returns a structured `403 EMAIL_NOT_VERIFIED` code prompting verification with a resend action.
- **Verification tokens:** Cryptographically random 32-byte URL-safe tokens, stored only as **SHA-256 hashes**, single-use, expiring after **24 hours**.
- **Resend cooldown:** Maximum 1 resend per **60 seconds** per account, subject to auth rate limiting.

### 4.3 Sessions, Tokens & Logout (`DEC-010`)
- **Access token:** Signed JWT (HS256/EdDSA via server secret), **15-minute** lifetime, containing `sub` (user UUID), `sys_role`, `sid` (session UUID), `iat`, `exp`.
- **Refresh token:** Cryptographically random opaque token stored hashed in `user_sessions`, **7-day** sliding/absolute lifetime, delivered in an `HttpOnly`, `SameSite=Lax`, `Secure` (when HTTPS/prod) cookie on `/api/v1/auth`.
- **Token rotation & reuse detection:** Each refresh rotates the refresh token and invalidates the prior token. Presenting an already-rotated token immediately revokes the entire session family and records a security audit event.
- **Logout:** Revokes the active `user_sessions` record and clears the refresh cookie. Changing or resetting a password revokes **all** active sessions for that user (except the initiating session on voluntary password change if re-authenticated).
- **Rate limiting (`AUTH-016`):** Enforced via Redis sliding window (with clean in-memory test adapter) on login (`10/min` per IP + `5/min` per email), registration (`5/min` per IP), password reset request (`5/min` per IP), and verification resend (`3/min` per IP).

### 4.4 Password Reset & Account Deactivation (`DEC-011`, `DEC-019`)
- **Password reset tokens:** Single-use, SHA-256 hashed in DB, **1-hour** expiry; requesting a new reset invalidates prior unused reset tokens.
- **Account deactivation (`SET-008` / PRD #19):**
  - Users can self-deactivate only if they are **not** the sole `Workspace Owner` of any active workspace (they must transfer ownership or archive/delete the workspace first).
  - Deactivation sets `is_active = false`, `deactivated_at = now(UTC)`, revokes all active sessions, and blocks login.
  - System Administrators can suspend/reactivate accounts (Wave 2), with mandatory audit logging.

### 4.5 Workspace Invitations (`DEC-012` / PRD #8)
- **Expiration:** Invitations expire after **7 days**.
- **Token security:** Single-use random token stored as SHA-256 hash; acceptance requires an authenticated, verified account matching the invited email address (or directs a new user through registration + verification linked to that email).
- **Resend & Cancel:** Resending generates a new token, invalidates the previous token, and resets the 7-day expiry. Canceling sets `status = canceled` and immediately blocks acceptance.

---

## 5. Data Retention, Archiving, and Deletion Policy

| Entity | Archiving Behavior | Soft Deletion & Recovery Window | Permanent Purge / Retention Expectation |
|---|---|---|---|
| **Tasks** (`DEC-013` / PRD #6) | Sets `archived_at`; hidden from default Kanban/List/Search views unless `include_archived=true`; restorable by authorized roles. | Sets `deleted_at`; immediately hidden from all active views; **30-day recovery window** (admin/owner restore in Wave 2). | Permanently purged after 30 days via background job; associated attachments queued for object-storage deletion. |
| **Projects** (`DEC-013`) | Sets `archived_at`; project and its tasks become read-only and excluded from active lists/dashboards; restorable by Owner/Admin/Project Owner. | Sets `deleted_at` (Owner/Admin only, explicit confirmation); **30-day recovery window**. | Permanently purged after 30 days along with child tasks and attachment objects. |
| **Workspaces** (`DEC-014` / PRD #7) | Sets `archived_at` (Owner only); workspace becomes read-only for members; restorable by Owner. | Sets `deleted_at` (Owner only, requires typing workspace name to confirm); **30-day recovery window**. | Permanently purged after 30 days; cascades to memberships, invitations, projects, tasks, and attachments. |
| **User Accounts** (`DEC-019` / PRD #19) | Deactivation sets `is_active = false`, `deactivated_at` set, sessions revoked. | Formal deletion request enters **30-day grace period** before PII erasure. | After 30 days, PII (email, name, avatar, password hash) is anonymized while preserving referential integrity on shared workspace history/audit logs. |
| **Attachments** (`DEC-015` / PRD #9) | Inherits parent task archival visibility. | Deleting an attachment removes its DB record (or marks deleted) and schedules storage object removal. | Max **10 MB** per file; allowlisted types (`pdf`, `png`, `jpg`, `jpeg`, `webp`, `txt`, `md`, `csv`, `docx`, `xlsx`, `pptx`, `zip`) validated by MIME + magic bytes; private S3-compatible bucket (MinIO local / S3 prod); zero public URLs. |
| **Audit Logs** (`DEC-020` / PRD #20) | Append-only; never archived or editable through application APIs. | Cannot be deleted by workspace/project/task deletion or standard user workflows. | Retained for **365 days** minimum in PostgreSQL (with automated archival/rotation policy configurable for production operations). |

---

## 6. Operational, Notification, and Design Baselines

### 6.1 Notifications & External Providers (`DEC-016`, `DEC-017` / PRD #10–11)
- **Notification defaults (Wave 2):** In-app notifications enabled by default for task assignment/reassignment, `@mentions`, comments on assigned/authored tasks, workspace invitations, task completion (for task creator/PM), and due-soon/overdue reminders.
- **Email & opt-out rules:** Security/transactional emails (email verification, password reset, workspace invitation, role/ownership changes) are mandatory and cannot be opted out of. Activity digest/mention/assignment emails default to enabled and become user-configurable in P2 (`TF-093`).
- **Email provider abstraction (`DEC-017`):** Implemented behind a clean `EmailSender` interface: **SMTP / Mailpit** (or console logger) for local development and tests; production provider configured via environment variables (standard SMTP or transactional API such as Resend/Postmark/AWS SES).

### 6.2 Non-Functional Targets (`DEC-018`, `DEC-021` / PRD #15–18)
- **Performance baseline (`DEC-018` / PRD #15):** Target p95 latency **< 300 ms** for paginated read APIs and **< 500 ms** for write APIs under expected initial workload (up to 100 concurrent active users, 10k tasks/workspace); default pagination `25` items, max `100`.
- **Availability, Backup, RPO & RTO (`DEC-021` / PRD #16–17):** Initial production target **99.5% uptime**, automated daily PostgreSQL backups encrypted at rest, **RPO ≤ 24 hours**, **RTO ≤ 4 hours**, with restore verification required in `TF-117`.
- **Accessibility target (`DEC-018` / PRD #18 & Design #16):** **WCAG 2.1 Level AA** across all core workflows (semantic landmarks/headings, keyboard-only navigation, visible focus ring, contrast ≥ 4.5:1 normal text / ≥ 3:1 UI components, accessible status/priority labels beyond color, keyboard-accessible status transitions on Kanban cards, `prefers-reduced-motion` support).

### 6.3 Design System & UX Baseline (`DES-001`–`DES-012` / `Design.md` §21)
- **Brand Palette & Theme (`DES-001`, `DES-010` / Design #1, #15):** Clean neutral slate canvas/surfaces with **Indigo (`#4F46E5`)** primary accent, semantic status/priority tokens (`To Do` slate, `In Progress` blue, `In Review` amber, `Completed` emerald; `Urgent` red, `High` orange, `Medium` amber, `Low` slate). Light mode in Wave 1; Light/Dark theme preference toggle in Wave 2 (`SET-006`).
- **Typography (`DES-002` / Design #2):** `Inter` (loaded with system sans-serif fallback stack) on a 4 px spacing grid.
- **Responsive Layout & Breakpoints (`DES-003`, `DES-009` / Design #3, #14):**
  - Desktop (`≥ 1024px`): Persistent left sidebar (`256px` expanded, `64px` collapsed rail) + `60px` top bar.
  - Tablet (`768px–1023px`): Collapsible rail/drawer sidebar; horizontal-scroll Kanban; reduced List columns.
  - Mobile (`< 768px`): Compact top bar with slide-over navigation drawer (no secondary bottom tab bar in Wave 1 to keep navigation consistent); stacked task cards for List view; full-screen Task Detail view.
- **Task Detail Pattern (`DES-004` / Design #4):** Right-hand slide-over drawer (`520px` wide) on Desktop/Tablet for rapid list/board editing with a direct shareable URL (`/workspaces/:wsId/projects/:projectId/tasks/:taskId`), rendering full-page on Mobile or direct navigation.
- **Kanban Columns & Task Defaults (`DES-005`, `DES-006` / Design #6, #8):** Fixed 4 status columns (`To Do`, `In Progress`, `In Review`, `Completed`) in v1; Quick Create defaults to `status = To Do` (or target column), `priority = Medium`.
- **Attachment Preview (`DES-007` / Design #10):** Metadata list + authorized download in Wave 2; inline image thumbnail preview only for allowlisted image types (`png`, `jpg`, `webp`) via authorized fetch/signed URL; no inline HTML/SVG rendering (XSS prevention).
- **Role-Based UI & Bulk Actions (`DES-008`, `DES-012` / Design #13, #18):** Hide/disable unauthorized controls in UI based on returned capability flags while always enforcing permissions server-side; **bulk task actions** are excluded from Wave 1 and Wave 2 unless explicitly promoted via scope review.

---

## 7. Critical Decision Register and Ownership

All 22 Open Product Decisions (`Docs/PRD.md` §22) and all 18 Open Design Decisions (`Docs/Design.md` §21) are mapped below with explicit owners:

| Decision ID | Topic | Source Ref | Resolution Summary | Owner Role | Downstream Impact |
|---|---|---|---|---|---|
| `DEC-001` | Exact workspace & project RBAC permission matrix | PRD §22 #1 | 7-role matrix (§2.3), strict system/workspace separation, default-deny server-side checks | Security / Backend Lead | `TF-022`, `TF-043`, `TF-050`, `TF-061` |
| `DEC-002` | Guest access boundaries | PRD §22 #2, Design §21 #12 | Guests see only explicitly assigned projects; read + comment (W2) + update assigned task status only | Product Owner & Security Lead | `TF-042`, `TF-043`, `TF-051`, `TF-064` |
| `DEC-003` | Task status workflow & transitions | Task `TF-002`, Design §21 #6 | Fixed 4 statuses (`todo`, `in_progress`, `in_review`, `completed`); flexible transitions; auto `completed_at` | Product Owner | `TF-020`, `TF-060`, `TF-064`, `TF-070` |
| `DEC-004` | Tasks inside projects requirement | PRD §22 #4 | Tasks must belong to a project (`project_id` NOT NULL) | Product Owner | `TF-020`, `TF-060`, `TF-061` |
| `DEC-005` | Multiple assignees per task | PRD §22 #3, Design §21 #7 | Supported via `task_assignees` join table; restricted to eligible project/workspace members | Product Owner & Backend Lead | `TF-020`, `TF-065`, `TF-070`, `TF-072` |
| `DEC-006` | Project progress calculation | PRD §22 #5, Design §21 #9 | `round(completed / total * 100)` across non-archived/non-deleted top-level project tasks | Product Owner | `TF-052`, dashboards |
| `DEC-007` | Timezone & date-handling policy | PRD §22 #14 | UTC `TIMESTAMPTZ` for system times; calendar `DATE` for `start_date`/`due_date`; user-TZ due-today/overdue evaluation | Backend Lead | `TF-020`, `TF-066`, `TF-075` |
| `DEC-008` | Registration & password policy | Task `TF-002` | Email normalized unique; 12–128 char strong password; Argon2id hashing | Security / Backend Lead | `TF-030`, `TF-031` |
| `DEC-009` | Email verification enforcement | Task `TF-002` | Verification required before workspace/project access; 24h single-use hashed token; 60s resend cooldown | Security / Backend Lead | `TF-030`, `TF-031` |
| `DEC-010` | Session, JWT & refresh-token lifecycle | Task `TF-002` | 15m JWT access + 7d rotating HttpOnly refresh token with reuse detection; Redis auth rate limiting | Security / Backend Lead | `TF-031`, `TF-032`, `TF-114` |
| `DEC-011` | Account recovery (password reset) | Task `TF-002` | 1h single-use hashed reset token; non-revealing forgot-password; revokes all sessions on reset | Security / Backend Lead | `TF-033` |
| `DEC-012` | Invitation expiration & lifecycle | PRD §22 #8 | 7-day expiry; single-use hashed token; resend rotates token; cancel invalidates immediately | Product Owner & Backend Lead | `TF-042` |
| `DEC-013` | Task & project archiving/deletion retention | PRD §22 #6 | Non-destructive archive (`archived_at`); 30-day soft-delete recovery window (`deleted_at`) before purge | Product Owner & Operations Lead | `TF-020`, `TF-054`, `TF-067` |
| `DEC-014` | Workspace deletion & retention policy | PRD §22 #7 | Owner-only; name confirmation; 30-day soft-delete grace window before cascade purge | Product Owner & Operations Lead | `TF-020`, `TF-044`, `TF-101` |
| `DEC-015` | Attachment types, size limits & storage | PRD §22 #9, Design §21 #10 | 10 MB max; allowlisted MIME + magic-byte validation; private S3/MinIO storage; no public URLs | Security / Backend Lead | `TF-086`, `TF-114` |
| `DEC-016` | Notification defaults & opt-out rules | PRD §22 #10 | In-app + email defaults on in W2; security/invite emails non-opt-outable; preferences UI in P2 (`TF-093`) | Product Owner | `TF-090`–`TF-093` |
| `DEC-017` | Email notification provider strategy | PRD §22 #11 | Provider-agnostic `EmailSender` interface; SMTP/Mailpit locally, env-configured provider in prod | Operations / Backend Lead | `TF-030`, `TF-094`, `TF-121` |
| `DEC-018` | Performance & accessibility verification targets | PRD §22 #15, #18; Design §21 #16 | p95 API `< 300 ms` read / `< 500 ms` write; pagination 25/100; **WCAG 2.1 AA** compliance | QA / Frontend / Backend Leads | `TF-113`, `TF-115`, `TF-116` |
| `DEC-019` | Account deactivation & deletion policy | PRD §22 #19 | Block deactivation if sole workspace owner; revoke sessions; 30-day grace before PII anonymization | Product Owner & Security Lead | `TF-034`, `TF-100` |
| `DEC-020` | Audit-log retention & immutability | PRD §22 #20 | Append-only immutable storage; minimum **365-day** retention; protected from ordinary deletion | Security & Operations Lead | `TF-020`, `TF-104`, `TF-114` |
| `DEC-021` | Availability, backup, RPO & RTO targets | PRD §22 #16–17 | 99.5% uptime target; daily encrypted DB backups; RPO ≤ 24h; RTO ≤ 4h | Operations / DevOps Lead | `TF-117`, `TF-121`, `TF-123` |
| `DEC-022` | Project vs. workspace membership inheritance | PRD §22 #22 | Explicit `project_members` for PM/Member/Guest; implicit workspace-wide access for Owner/Admin | Product Owner & Security Lead | `TF-020`, `TF-042`, `TF-043`, `TF-050` |
| `DEC-023` | Phased scope items (Calendar, effort, saved filters, comment edit/delete, bulk actions) | PRD §22 #12, #13, #21; Design §21 #5, #11, #17, #18 | Calendar (`TF-103`) & comment edit/delete (`TF-081`) in P2; estimated effort, saved filters, bulk actions deferred to Post-v1 (aligned with `Docs/MVP_SCOPE.md`) | Product Owner | `TF-081`, `TF-103`, `Docs/MVP_SCOPE.md` |
| `DES-001`–`DES-012` | Visual tokens, typography, layout, task drawer, theme, role-aware UI | Design §21 #1–4, #8, #13–15 | Indigo/Slate tokens, Inter font, 256/64px sidebar, desktop task drawer + mobile full page, light default + W2 dark theme, capability-driven UI | Frontend / Design Lead | `TF-015`, `TF-062`, `TF-070`, `TF-072`, `TF-100` |

---

## 8. Change Control

Any modification to a decision in this document follows the governance workflow in `Docs/MVP_SCOPE.md` §7: record the proposed change, assess schema/security/UX impact, obtain Product/Repository Owner approval, and update `Docs/DECISIONS.md` before altering implementation.
