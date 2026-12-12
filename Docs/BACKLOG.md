# TaskFlow — Backlog and Delivery Tracker (`TF-003`)

**Document:** `Docs/BACKLOG.md`  
**Task ID:** `TF-003` — Create backlog and delivery tracking  
**Status:** Active delivery tracker (synchronized with `Docs/Task.md`, `Docs/Plan.md`, `Docs/MVP_SCOPE.md`, and `Docs/PROGRESS.md`)  
**Last Updated:** 2026-11-28

---

## 1. Purpose and Tracking Rules

This document is TaskFlow's structured delivery tracker covering all **13 epics** (Epic 0–Epic 12), all **75 tasks** from `Docs/Task.md`, reconciled priorities and release waves from `Docs/MVP_SCOPE.md`, assignable owners, live workflow statuses, explicit task dependencies, and the **10 delivery milestones** (`M0`–`M9`) from `Docs/Plan.md` §16.

### Workflow Statuses (`Docs/Task.md` §2)
`Backlog` → `Ready` → `In Progress` → `Review` → `Testing` → `Done`  
Optional states: `Blocked`, `Canceled`

### Ownership & Update Conventions
- **Assignable Owner Roles:** `Product Owner`, `Engineering Agent`, `Backend Lead`, `Frontend Lead`, `Security Lead`, `QA Lead`, `DevOps Lead` (replaceable with individual names at any time).
- **Ready Rule:** A task moves from `Backlog` to `Ready` only when all of its listed dependencies are `Done` (and for `P2` items, only after explicit scope promotion per `Docs/MVP_SCOPE.md` §7).
- **Synchronization:** When a task is completed, update its `Status` and `Milestone Rollup` here and append a detailed checkpoint entry to `Docs/PROGRESS.md` without rewriting completed history.

---

## 2. Milestone Summary (`M0`–`M9`)

| Milestone | Name | Plan Phases | Included Tasks | Total | Done | Status |
|---|---|---|---|---:|---:|---|
| `M0` | Ready to build | Phase 0 | `TF-001`–`TF-003` | 3 | 3 | Done |
| `M1` | Engineering foundation | Phases 1–2 | `TF-010`–`TF-015`, `TF-020`–`TF-024` | 11 | 10 | Wave 1 Done (`TF-023` P1 Wave 2) |
| `M2` | Workspace ready | Phase 3 | `TF-030`–`TF-034`, `TF-040`–`TF-044` | 10 | 3 | In Progress (`TF-040` next) |
| `M3` | Project ready | Phase 4 | `TF-050`–`TF-054` | 5 | 0 | Backlog |
| `M4` | Task workflow | Phase 5 | `TF-060`–`TF-067` | 8 | 0 | Backlog |
| `M5` | Task productivity | Phase 6 | `TF-070`–`TF-076` | 7 | 0 | Backlog |
| `M6` | Collaboration | Phases 7–8 | `TF-080`–`TF-086`, `TF-090`–`TF-094` | 12 | 0 | Backlog |
| `M7` | Feature complete | Phase 9 | `TF-100`–`TF-104` | 5 | 0 | Backlog |
| `M8` | Release candidate | Phase 10 | `TF-110`–`TF-117` | 8 | 0 | Backlog |
| `M9` | Launch | Phase 11 | `TF-120`–`TF-125` | 6 | 0 | Backlog |
| **Total** | | | **75 Tasks** | **75** | **16** | **21.3% complete** |

---

## 3. Master Backlog by Epic

> **Priority & Wave Reconciliation Note:** Priorities below reflect `Docs/MVP_SCOPE.md` (`TF-076` promoted to `P0` Wave 1; `TF-084`, `TF-085`, `TF-104` aligned to `P1` Wave 2). `TF-044` covers core workspace settings while `TF-101` covers extended workspace settings (archive/restore/delete/ownership transfer/logo).

### Epic 0 — Product Validation and Setup (`M0`)

| ID | Title | Priority | Wave | Milestone | Owner | Status | Dependencies |
|---|---|---|---|---|---|---|---|
| `TF-001` | Confirm MVP scope | P0 | Wave 1 | `M0` | Product Owner / Engineering Agent | Done | None |
| `TF-002` | Resolve critical product decisions | P0 | Wave 1 | `M0` | Product Owner / Engineering Agent | Done | `TF-001` |
| `TF-003` | Create backlog and delivery tracking | P0 | Wave 1 | `M0` | Product Owner / Engineering Agent | Done | `TF-001`, `TF-002` |

### Epic 1 — Engineering Foundation (`M1`)

| ID | Title | Priority | Wave | Milestone | Owner | Status | Dependencies |
|---|---|---|---|---|---|---|---|
| `TF-010` | Create repository and project structure | P0 | Wave 1 | `M1` | Engineering Agent | Done | `TF-003` |
| `TF-011` | Configure linting, formatting and type checking | P0 | Wave 1 | `M1` | Engineering Agent | Done | `TF-010` |
| `TF-012` | Configure environment management | P0 | Wave 1 | `M1` | Engineering Agent | Done | `TF-010` |
| `TF-013` | Configure CI pipeline | P0 | Wave 1 | `M1` | DevOps Lead / Engineering Agent | Done | `TF-011`, `TF-012` |
| `TF-014` | Establish application conventions | P0 | Wave 1 | `M1` | Engineering Agent | Done | `TF-010`, `TF-012` |
| `TF-015` | Create base application shell | P0 | Wave 1 | `M1` | Frontend Lead / Engineering Agent | Done | `TF-011`, `TF-014` |

### Epic 2 — Database and Architecture (`M1`)

| ID | Title | Priority | Wave | Milestone | Owner | Status | Dependencies |
|---|---|---|---|---|---|---|---|
| `TF-020` | Define initial database schema | P0 | Wave 1 | `M1` | Backend Lead / Engineering Agent | Done | `TF-002`, `TF-010`, `TF-012` |
| `TF-021` | Configure migrations | P0 | Wave 1 | `M1` | Backend Lead / Engineering Agent | Done | `TF-020` |
| `TF-022` | Establish data access and service boundaries | P0 | Wave 1 | `M1` | Backend Lead / Engineering Agent | Done | `TF-014`, `TF-020`, `TF-021` |
| `TF-023` | Create seed data | P1 | Wave 2 | `M1` | Backend Lead / Engineering Agent | Ready | `TF-021`, `TF-022` |
| `TF-024` | Add baseline backend tests | P0 | Wave 1 | `M1` | QA Lead / Engineering Agent | Done | `TF-013`, `TF-021`, `TF-022` |

### Epic 3 — Authentication and Accounts (`M2`)

| ID | Title | Priority | Wave | Milestone | Owner | Status | Dependencies |
|---|---|---|---|---|---|---|---|
| `TF-030` | Implement registration/onboarding | P0 | Wave 1 | `M2` | Engineering Agent | Done | `TF-015`, `TF-020`, `TF-022`, `TF-024` |
| `TF-031` | Implement login | P0 | Wave 1 | `M2` | Engineering Agent | Done | `TF-030` |
| `TF-032` | Implement logout and session lifecycle | P0 | Wave 1 | `M2` | Security Lead / Engineering Agent | Done | `TF-031` |
| `TF-033` | Implement account recovery | P1 | Wave 2 | `M2` | Engineering Agent | Ready | `TF-030`, `TF-032` |
| `TF-034` | Implement profile settings | P1 | Wave 2 | `M2` | Engineering Agent | Ready | `TF-032` |

### Epic 4 — Workspace Management and Permissions (`M2`)

| ID | Title | Priority | Wave | Milestone | Owner | Status | Dependencies |
|---|---|---|---|---|---|---|---|
| `TF-040` | Implement workspace creation | P0 | Wave 1 | `M2` | Engineering Agent | Ready | `TF-020`, `TF-030`, `TF-032` |
| `TF-041` | Implement workspace navigation and switching | P0 | Wave 1 | `M2` | Frontend Lead / Engineering Agent | Backlog | `TF-015`, `TF-040` |
| `TF-042` | Implement workspace membership | P0 | Wave 1 | `M2` | Backend Lead / Engineering Agent | Backlog | `TF-040` |
| `TF-043` | Implement role and permission enforcement | P0 | Wave 1 | `M2` | Security Lead / Engineering Agent | Backlog | `TF-002`, `TF-042` |
| `TF-044` | Implement workspace settings | P1 | Wave 2 | `M2` | Engineering Agent | Backlog | `TF-041`, `TF-043` |

### Epic 5 — Project Management (`M3`)

| ID | Title | Priority | Wave | Milestone | Owner | Status | Dependencies |
|---|---|---|---|---|---|---|---|
| `TF-050` | Implement project creation | P0 | Wave 1 | `M3` | Engineering Agent | Backlog | `TF-040`, `TF-043` |
| `TF-051` | Implement project listing | P0 | Wave 1 | `M3` | Engineering Agent | Backlog | `TF-041`, `TF-050` |
| `TF-052` | Implement project detail and overview | P0 | Wave 1 | `M3` | Engineering Agent | Backlog | `TF-051` |
| `TF-053` | Implement project editing | P0 | Wave 1 | `M3` | Engineering Agent | Backlog | `TF-052` |
| `TF-054` | Implement project archive/delete behavior | P1 | Wave 2 | `M3` | Engineering Agent | Backlog | `TF-053` |

### Epic 6 — Core Task Lifecycle (`M4`)

| ID | Title | Priority | Wave | Milestone | Owner | Status | Dependencies |
|---|---|---|---|---|---|---|---|
| `TF-060` | Define task fields and validation | P0 | Wave 1 | `M4` | Backend Lead / Engineering Agent | Ready | `TF-002`, `TF-020` |
| `TF-061` | Implement task creation | P0 | Wave 1 | `M4` | Engineering Agent | Backlog | `TF-050`, `TF-060` |
| `TF-062` | Implement task detail | P0 | Wave 1 | `M4` | Engineering Agent | Backlog | `TF-061` |
| `TF-063` | Implement task editing | P0 | Wave 1 | `M4` | Engineering Agent | Backlog | `TF-062` |
| `TF-064` | Implement task status and priority | P0 | Wave 1 | `M4` | Engineering Agent | Backlog | `TF-061`, `TF-063` |
| `TF-065` | Implement task assignment | P0 | Wave 1 | `M4` | Engineering Agent | Backlog | `TF-042`, `TF-062` |
| `TF-066` | Implement due dates | P0 | Wave 1 | `M4` | Engineering Agent | Backlog | `TF-062`, `TF-063` |
| `TF-067` | Implement task archive/delete | P1 | Wave 2 | `M4` | Engineering Agent | Backlog | `TF-063` |

### Epic 7 — Task Views, Search and Filters (`M5`)

| ID | Title | Priority | Wave | Milestone | Owner | Status | Dependencies |
|---|---|---|---|---|---|---|---|
| `TF-070` | Implement Kanban board | P0 | Wave 1 | `M5` | Frontend Lead / Engineering Agent | Backlog | `TF-061`, `TF-064`, `TF-065`, `TF-066` |
| `TF-071` | Implement task movement on board | P0 | Wave 1 | `M5` | Engineering Agent | Backlog | `TF-064`, `TF-070` |
| `TF-072` | Implement list view | P0 | Wave 1 | `M5` | Frontend Lead / Engineering Agent | Backlog | `TF-061`, `TF-064`, `TF-065`, `TF-066` |
| `TF-073` | Implement view switching | P0 | Wave 1 | `M5` | Frontend Lead / Engineering Agent | Backlog | `TF-070`, `TF-072` |
| `TF-074` | Implement search | P0 | Wave 1 | `M5` | Engineering Agent | Backlog | `TF-061`, `TF-072` |
| `TF-075` | Implement filtering | P0 | Wave 1 | `M5` | Engineering Agent | Backlog | `TF-073`, `TF-074` |
| `TF-076` | Implement sorting | P0 | Wave 1 | `M5` | Engineering Agent | Backlog | `TF-075` |

### Epic 8 — Collaboration and Activity (`M6`)

| ID | Title | Priority | Wave | Milestone | Owner | Status | Dependencies |
|---|---|---|---|---|---|---|---|
| `TF-080` | Implement comments | P1 | Wave 2 | `M6` | Engineering Agent | Backlog | `TF-043`, `TF-062` |
| `TF-081` | Implement comment editing/deletion rules | P2 | Deferred | `M6` | Engineering Agent | Backlog | `TF-080` |
| `TF-082` | Implement activity history | P1 | Wave 2 | `M6` | Engineering Agent | Backlog | `TF-064`, `TF-080` |
| `TF-083` | Implement subtasks | P1 | Wave 2 | `M6` | Engineering Agent | Backlog | `TF-061`, `TF-062` |
| `TF-084` | Implement checklists | P1 | Wave 2 | `M6` | Engineering Agent | Backlog | `TF-062` |
| `TF-085` | Implement mentions | P1 | Wave 2 | `M6` | Engineering Agent | Backlog | `TF-042`, `TF-080` |
| `TF-086` | Implement attachments | P1 | Wave 2 | `M6` | Security Lead / Engineering Agent | Backlog | `TF-043`, `TF-062` |

### Epic 9 — Notifications (`M6`)

| ID | Title | Priority | Wave | Milestone | Owner | Status | Dependencies |
|---|---|---|---|---|---|---|---|
| `TF-090` | Define notification events | P1 | Wave 2 | `M6` | Product Owner / Backend Lead | Backlog | `TF-065`, `TF-080`, `TF-085` |
| `TF-091` | Implement notification persistence | P1 | Wave 2 | `M6` | Backend Lead / Engineering Agent | Backlog | `TF-090` |
| `TF-092` | Implement notification inbox | P1 | Wave 2 | `M6` | Frontend Lead / Engineering Agent | Backlog | `TF-091` |
| `TF-093` | Implement notification preferences | P2 | Deferred | `M6` | Engineering Agent | Backlog | `TF-092` |
| `TF-094` | Implement external delivery and retry handling | P2 | Deferred | `M6` | Backend Lead / Engineering Agent | Backlog | `TF-091` |

### Epic 10 — Settings and Additional Features (`M7`)

| ID | Title | Priority | Wave | Milestone | Owner | Status | Dependencies |
|---|---|---|---|---|---|---|---|
| `TF-100` | Implement user settings | P1 | Wave 2 | `M7` | Engineering Agent | Backlog | `TF-034` |
| `TF-101` | Implement workspace settings | P1 | Wave 2 | `M7` | Engineering Agent | Backlog | `TF-044` |
| `TF-102` | Implement member management | P1 | Wave 2 | `M7` | Engineering Agent | Backlog | `TF-042`, `TF-043` |
| `TF-103` | Implement calendar view | P2 | Deferred | `M7` | Frontend Lead / Engineering Agent | Backlog | `TF-066`, `TF-073` |
| `TF-104` | Implement audit log | P1 | Wave 2 | `M7` | Security Lead / Engineering Agent | Backlog | `TF-043`, `TF-082` |

### Epic 11 — Quality, Accessibility and Security (`M8`)

| ID | Title | Priority | Wave | Milestone | Owner | Status | Dependencies |
|---|---|---|---|---|---|---|---|
| `TF-110` | Establish unit test coverage for core logic | P0 | Wave 1 | `M8` | QA Lead / Engineering Agent | Backlog | `TF-024`, `TF-076` |
| `TF-111` | Add integration tests for core flows | P0 | Wave 1 | `M8` | QA Lead / Engineering Agent | Backlog | `TF-024`, `TF-076` |
| `TF-112` | Add end-to-end tests for MVP journeys | P0 | Wave 1 | `M8` | QA Lead / Engineering Agent | Backlog | `TF-076`, `TF-111` |
| `TF-113` | Accessibility review | P0 | Wave 1 | `M8` | QA Lead / Frontend Lead | Backlog | `TF-076` |
| `TF-114` | Security review | P0 | Wave 1 | `M8` | Security Lead / QA Lead | Backlog | `TF-043`, `TF-076`, `TF-111` |
| `TF-115` | Performance review | P1 | Wave 2 | `M8` | QA Lead / Backend Lead | Backlog | `TF-076`, `TF-111` |
| `TF-116` | Responsive and cross-browser testing | P0 | Wave 1 | `M8` | QA Lead / Frontend Lead | Backlog | `TF-076`, `TF-113` |
| `TF-117` | Backup and recovery validation | P1 | Wave 2 | `M8` | DevOps Lead / Backend Lead | Backlog | `TF-021`, `TF-120` |

### Epic 12 — Deployment and Operations (`M9`)

| ID | Title | Priority | Wave | Milestone | Owner | Status | Dependencies |
|---|---|---|---|---|---|---|---|
| `TF-120` | Configure staging environment | P0 | Wave 1 | `M9` | DevOps Lead / Engineering Agent | Ready | `TF-013`, `TF-021` |
| `TF-121` | Configure production environment | P0 | Wave 1 | `M9` | DevOps Lead / Engineering Agent | Backlog | `TF-114`, `TF-120` |
| `TF-122` | Implement deployment pipeline | P0 | Wave 1 | `M9` | DevOps Lead / Engineering Agent | Backlog | `TF-112`, `TF-120`, `TF-121` |
| `TF-123` | Configure logging and monitoring | P0 | Wave 1 | `M9` | DevOps Lead / Backend Lead | Backlog | `TF-014`, `TF-120`, `TF-121` |
| `TF-124` | Production smoke tests | P0 | Wave 1 | `M9` | QA Lead / DevOps Lead | Backlog | `TF-116`, `TF-122`, `TF-123` |
| `TF-125` | Prepare release notes and launch communication | P1 | Wave 2 | `M9` | Product Owner / DevOps Lead | Backlog | `TF-124` |

---

## 4. Critical Path for Core MVP (Wave 1)

```text
M0 (Done): TF-001 -> TF-002 -> TF-003
M1 (Next): TF-010 -> [TF-011, TF-012] -> [TF-013, TF-014, TF-020] -> TF-021 -> TF-022 -> [TF-015, TF-024]
M2:        TF-030 -> TF-031 -> TF-032 -> TF-040 -> [TF-041, TF-042] -> TF-043
M3:        TF-050 -> TF-051 -> TF-052 -> TF-053
M4:        TF-060 -> TF-061 -> TF-062 -> TF-063 -> [TF-064, TF-065, TF-066]
M5:        [TF-070, TF-072] -> [TF-071, TF-073, TF-074] -> TF-075 -> TF-076
M8:        [TF-110, TF-111, TF-113] -> [TF-112, TF-114, TF-116]
M9:        TF-120 -> TF-121 -> [TF-122, TF-123] -> TF-124
```
