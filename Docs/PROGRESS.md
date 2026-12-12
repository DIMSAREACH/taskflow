# TaskFlow — Development Progress

This document tracks incremental development progress across TaskFlow tasks defined in `Docs/Task.md`. Completed entries are preserved chronologically and not rewritten.

---

## Completed Tasks

### TF-001 — Confirm MVP scope
- **Status:** Done (pending stakeholder sign-off if any priority overrides are desired)
- **Date:** 2026-11-28
- **What was implemented:**
  - Created `Docs/MVP_SCOPE.md` defining TaskFlow's confirmed **P0 (Core MVP — Wave 1)**, **P1 (Initial Release Enhancements — Wave 2)**, and **P2 (Optional / Deferred)** release tiers.
  - Mapped all 205 functional requirement IDs from `Docs/PRD.md` (101 P0, 88 P1, 16 P2; mutually exclusive) and all 75 task IDs from `Docs/Task.md`.
  - Explicitly reconciled priority discrepancies between `Docs/PRD.md` and `Docs/Plan.md` / `Docs/Task.md` per `AGENT.md` §2 without dropping PRD initial-release requirements.
  - Documented explicitly out-of-scope v1 features (`Docs/PRD.md` §5.2, `Docs/Design.md` §4.2), mapped all 20 screens from `Docs/Design.md` across release waves, and defined the scope-change review process.
  - Initialized `Docs/PROGRESS.md` for task-by-task checkpoint tracking.
- **Files changed:**
  - `Docs/MVP_SCOPE.md` (created)
  - `Docs/PROGRESS.md` (created)
- **Tests executed:**
  - Automated Python consistency verification script checking PRD requirement ID completeness, Task ID validity, and P0/P1/P2 mutual exclusivity.
  - Linting / type checking / build checks: Not applicable yet (no application code, linter, typechecker, or build tooling exists prior to `TF-010` / `TF-011`).
- **Test results:**
  - Passed: 205/205 PRD IDs accounted for (101 P0, 88 P1, 16 P2, 0 missing, 0 unknown, 0 overlaps); 75/75 `Task.md` IDs accounted for (0 missing, 0 unknown).
- **Remaining issues:**
  - Open product policy decisions (RBAC permission matrix, task status transition rules, account lifecycle rules, data retention/deletion rules) remain to be resolved in `TF-002`.
  - Local PostgreSQL (`psql`) and `docker compose` availability remain unverified until engineering foundation / database tasks (`TF-010`, `TF-020`).
  - No Git repository initialized yet (`TF-010`).
- **Next recommended task:** `TF-002 — Resolve critical product decisions`


### TF-002 — Resolve critical product decisions
- **Status:** Done (proposed baseline ready for downstream engineering tasks unless amended)
- **Date:** 2026-11-28
- **What was implemented:**
  - Created `Docs/DECISIONS.md` defining TaskFlow's authoritative product, security, and design policy baseline (`DEC-001`–`DEC-023`, `DES-001`–`DES-012`).
  - Defined the complete 7-role RBAC permission matrix (System Admin, Regular User, Workspace Owner, Workspace Admin, Project Manager, Member, Guest), system vs. workspace role separation, explicit project-membership inheritance, and Guest access boundaries.
  - Defined task status workflow (`todo`, `in_progress`, `in_review`, `completed`) with flexible transitions and automatic `completed_at` handling, priority enum, mandatory project association, multiple assignees via `task_assignees`, max-depth-1 subtasks vs. checklists, project progress formula, and UTC timestamp / calendar `DATE` timezone policy.
  - Defined account lifecycle and security controls: registration & Argon2id password policy, mandatory email verification (24h hashed single-use token, 60s resend cooldown), 15m JWT access + 7d rotating `HttpOnly` refresh token with reuse detection, auth rate limiting, 1h password reset, sole-owner guard on deactivation, and 7-day workspace invitations.
  - Documented archiving (`archived_at`), 30-day soft-delete recovery windows (`deleted_at`), 30-day account erasure grace period, private S3/MinIO 10 MB attachment policy, and immutable 365-day audit log retention.
  - Mapped all 22 Open Product Decisions (`Docs/PRD.md` §22) and all 18 Open Design Decisions (`Docs/Design.md` §21) to explicit decision owners.
- **Files changed:**
  - `Docs/DECISIONS.md` (created)
  - `Docs/PROGRESS.md` (appended `TF-002` entry)
- **Tests executed:**
  - Automated Python verification (`verify_tf002.py`) validating coverage of all 22 PRD §22 open decisions, all 18 Design §21 open decisions, all 7 RBAC roles, all 4 default statuses and priorities, non-empty decision owners, and Task ID validity.
  - Regression check (`verify_tf001.py`) confirming `Docs/MVP_SCOPE.md` remains intact.
  - Linting / type checking / build checks: Not applicable yet (no application code or toolchain configured prior to `TF-010` / `TF-011`).
- **Test results:**
  - Passed: 22/22 PRD §22 decisions covered; 18/18 Design §21 decisions covered; 7/7 RBAC roles covered; 4/4 statuses and 4/4 priorities covered; 24/24 register rows have owners; 42/42 referenced `TF-xxx` IDs valid; `TF-001` regression check passed.
- **Remaining issues:**
  - Baseline defaults in `Docs/DECISIONS.md` can be overridden anytime via the Section 8 / `Docs/MVP_SCOPE.md` §7 change-control process if stakeholder preferences differ (e.g., email verification policy, attachment size limit, or member edit scope).
  - Local PostgreSQL (`psql`) and `docker compose` availability still need verification before Epic 1–2 code/database setup.
- **Next recommended task:** `TF-003 — Create backlog and delivery tracking`


### TF-003 — Create backlog and delivery tracking
- **Status:** Done (completes Epic 0 / Milestone `M0 — Ready to build`)
- **Date:** 2026-11-28
- **What was implemented:**
  - Created `Docs/BACKLOG.md` as TaskFlow's structured delivery tracker containing all 13 epics (`Epic 0`–`Epic 12`) and all 75 tasks from `Docs/Task.md`.
  - Added assignable owner roles, workflow statuses (`Backlog` → `Ready` → `In Progress` → `Review` → `Testing` → `Done`, plus `Blocked`/`Canceled`), reconciled P0/P1/P2 priorities and release waves (`Wave 1`: 49 tasks, `Wave 2`: 22 tasks, `Deferred`: 4 tasks) aligned to `Docs/MVP_SCOPE.md`.
  - Recorded explicit task dependencies across all 75 tasks (preserving all 21 explicit dependency links from `Docs/Task.md` in an acyclic DAG) and documented the Core MVP Wave 1 critical path.
  - Added the 10-milestone (`M0`–`M9`) progress rollup table aligned to `Docs/Plan.md` §16, marking `M0` complete (`3/3` done) and `TF-010` as `Ready`.
- **Files changed:**
  - `Docs/BACKLOG.md` (created)
  - `Docs/PROGRESS.md` (appended `TF-003` entry)
- **Tests executed:**
  - Automated Python verification (`verify_tf003.py`) validating 13/13 epics, 10/10 milestones with exact rollup counts, 75/75 exact Task.md IDs and titles, valid owners/statuses/priorities/waves, preservation of all 21 explicit Task.md dependencies, acyclic DAG check, and Ready-task prerequisite check.
  - Regression checks (`verify_tf002.py`, `verify_tf001.py`) confirming `Docs/DECISIONS.md` and `Docs/MVP_SCOPE.md` remain intact.
  - Linting / type checking / build checks: Not applicable yet (no application code or toolchain exists prior to `TF-010` / `TF-011`).
- **Test results:**
  - Passed: 13/13 epics, 10/10 milestones (exact rollup totals), 75/75 tasks, 21/21 explicit `Task.md` dependencies preserved, 0 cycles, 0 unknown references; `TF-002` and `TF-001` regression checks passed.
- **Remaining issues:**
  - Local `docker compose` plugin / Docker Desktop daemon and PostgreSQL availability should be verified during `TF-010` / `TF-020`.
  - Git repository initialization (`git init`) is deferred until `TF-010` (and will require confirmation on whether you want Git initialized locally, without committing/pushing unless explicitly requested).
- **Next recommended task:** `TF-010 — Create repository and project structure`


### TF-010 — Create repository and project structure
- **Status:** Done
- **Date:** 2026-11-28
- **What was implemented:**
  - Initialized the local Git repository on `main` (`git init -b main`; no commit/push) and added `.gitignore` and `.gitattributes`.
  - Created the modular-monolith backend skeleton under `backend/` (`pyproject.toml`, `Dockerfile`, `app/main.py` FastAPI factory with CORS and non-prod OpenAPI docs, `app/api/v1/router.py` with `GET /api/v1/health`, `app/core/` config/database/security boundaries, `app/modules/` domain packages for `auth`, `users`, `workspaces`, `projects`, `tasks`, `collaboration`, `notifications`, `audit`, `app/workers/`, and `tests/test_health.py`).
  - Created the React + TypeScript + Vite + Tailwind CSS + PrimeReact frontend skeleton under `frontend/` (`package.json`, `tsconfig*.json`, `vite.config.ts`, `tailwind.config.ts`, `postcss.config.js`, `index.html`, `Dockerfile`, `src/main.tsx`, `src/App.tsx`, `src/index.css`, `src/lib/api.ts`, `src/types/index.ts`, and `src/app/`, `src/components/`, `src/features/` boundaries).
  - Created `docker-compose.yml` for local multi-service development (`postgres`, `redis`, `backend`, `frontend`) with healthchecks and documented setup instructions in `README.md`.
  - Created isolated `backend/.venv` and installed backend and frontend dependencies (`frontend/package-lock.json` generated).
  - Updated `Docs/BACKLOG.md` marking `TF-010` Done and `TF-011` / `TF-012` Ready.
- **Files changed:**
  - `.gitignore`, `.gitattributes`, `docker-compose.yml`, `README.md` (created)
  - `backend/pyproject.toml`, `backend/Dockerfile`, `backend/app/**`, `backend/tests/test_health.py` (created)
  - `frontend/package.json`, `frontend/package-lock.json`, `frontend/tsconfig*.json`, `frontend/vite.config.ts`, `frontend/tailwind.config.ts`, `frontend/postcss.config.js`, `frontend/index.html`, `frontend/Dockerfile`, `frontend/src/**` (created)
  - `Docs/BACKLOG.md` (updated `TF-010` status and `M1` rollup)
  - `Docs/PROGRESS.md` (appended `TF-010` entry)
- **Tests executed:**
  - `backend\.venv\Scripts\pytest.exe backend -v`
  - `npm --prefix frontend run typecheck`
  - `npm --prefix frontend run build`
  - YAML structure verification of `docker-compose.yml`
  - Backlog/doc regression checks (`verify_tf003.py`, `verify_tf002.py`, `verify_tf001.py`) and `git status --short`
- **Test results:**
  - Backend pytest: Passed (`1 passed` — `test_health_endpoint_returns_ok`, 0.79s).
  - Frontend typecheck (`tsc -b --noEmit`): Passed (0 errors; fixed missing `@types/node` during verification).
  - Frontend build (`vite build`): Passed (`dist/` built cleanly in 882ms).
  - `docker-compose.yml` YAML validation: Passed (`['backend', 'frontend', 'postgres', 'redis']`).
  - Linting: Not configured yet (scheduled for `TF-011`).
- **Remaining issues:**
  - `npm audit` reported 3 transitive vulnerabilities (2 moderate, 1 high) in newly installed frontend packages — review/address during `TF-011` / `TF-013` / `TF-114`.
  - Starlette emitted a deprecation warning regarding `httpx` vs `httpx2` in `TestClient` (non-blocking, pytest passed).
  - Local `docker compose` CLI plugin was previously unavailable in the sandboxed shell; container runtime validation remains for environment/CI setup.
- **Next recommended task:** `TF-011 — Configure linting, formatting and type checking`


### TF-011 — Configure linting, formatting and type checking
- **Status:** Done
- **Date:** 2026-11-28
- **What was implemented:**
  - Added root `.editorconfig` defining consistent UTF-8, LF line endings, final newlines, and indentation conventions (4 spaces Python, 2 spaces TS/JS/JSON/YAML/HTML/CSS).
  - Configured backend linting (`ruff check` with `E, F, I, UP, B, SIM, S, ASYNC` security/quality rules), formatting (`ruff format --check`), and strict static type checking (`mypy --strict` with `pydantic.mypy`) in `backend/pyproject.toml`.
  - Configured frontend linting (`eslint` v9 flat config with `@eslint/js`, `typescript-eslint`, `eslint-plugin-react-hooks`, `eslint-plugin-react-refresh`, and `eslint-config-prettier`), formatting (`frontend/.prettierrc.json`, `frontend/.prettierignore`), and npm scripts (`lint`, `lint:fix`, `format`, `format:check`, `typecheck`, `check`) in `frontend/package.json`.
  - Formatted existing frontend files to match Prettier conventions and documented all local/CI quality commands in `README.md`.
  - Updated `Docs/BACKLOG.md` marking `TF-011` Done (`M1`: 2/11, overall: 5/75).
- **Files changed:**
  - `.editorconfig` (created)
  - `backend/pyproject.toml` (updated — added `ruff`, `mypy`, and lint/format/typecheck configs)
  - `frontend/eslint.config.js`, `frontend/.prettierrc.json`, `frontend/.prettierignore` (created)
  - `frontend/package.json`, `frontend/package-lock.json` (updated — added ESLint/Prettier devDependencies and quality scripts)
  - `frontend/src/App.tsx`, `frontend/src/lib/api.ts`, `frontend/src/types/index.ts`, `frontend/tsconfig.json` (formatted via Prettier)
  - `README.md` (updated — added backend & frontend lint/format/typecheck commands)
  - `Docs/BACKLOG.md`, `Docs/PROGRESS.md` (updated)
- **Tests executed:**
  - Backend: `ruff check .`, `ruff format --check .`, `mypy`, `pytest -v`
  - Frontend: `npm --prefix frontend run check` (`eslint .`, `prettier --check .`, `tsc -b --noEmit`), `npm --prefix frontend run build`
  - Backlog validation (`verify_tf003.py`) and `git status --short`
- **Test results:**
  - Backend `ruff check .`: Passed (`All checks passed!`; fixed `src = ["."]` + `known-first-party = ["app"]` isort configuration).
  - Backend `ruff format --check .`: Passed (`21 files already formatted`).
  - Backend `mypy`: Passed (`Success: no issues found in 21 source files`).
  - Backend `pytest -v`: Passed (`1 passed` in 0.47s).
  - Frontend `npm run check`: Passed (`eslint .`, `prettier --check .`, `tsc -b --noEmit` — 0 errors).
  - Frontend `npm run build`: Passed (`dist/` built in 849ms).
  - Backlog consistency check: Passed.
- **Remaining issues:**
  - CI pipeline execution of these checks is scheduled in `TF-013` (after `TF-012`).
  - `npm` warned that `eslint@9.39.5` is nearing/past EOL and 3 transitive frontend vulnerabilities remain to review in `TF-013` / `TF-114`.
- **Next recommended task:** `TF-012 — Configure environment management`


### TF-012 — Configure environment management
- **Status:** Done
- **Date:** 2026-11-28
- **What was implemented:**
  - Added documented environment templates with non-secret local defaults: `.env.example` (Docker Compose), `backend/.env.example`, and `frontend/.env.example`.
  - Implemented strict backend startup environment validation in `backend/app/core/config.py` using `pydantic-settings` + `SecretStr` (`SECRET_KEY`, `DATABASE_URL`, `SMTP_PASSWORD` masked in `repr`), enforcing PostgreSQL/Redis URL schemes, minimum 32-char `SECRET_KEY`, non-default secrets/DB URLs + `COOKIE_SECURE=true` + non-empty `CORS_ORIGINS` in `staging`/`production`, wildcard `*` CORS rejection, `SameSite=none` secure-cookie invariant, and `SMTP_HOST` requirement when `EMAIL_PROVIDER=smtp`.
  - Implemented strict frontend environment validation in `frontend/src/lib/env.ts` using `zod` (`VITE_API_BASE_URL`, `VITE_APP_NAME`, `VITE_ENVIRONMENT`) and wired `frontend/src/lib/api.ts` to use the validated `env`.
  - Updated `docker-compose.yml` backend environment pass-through and documented environment configuration & secret hygiene in `README.md`.
  - Added 11 unit tests in `backend/tests/test_config.py`.
  - Updated `Docs/BACKLOG.md` marking `TF-012` Done and promoting `TF-013`, `TF-014`, and `TF-020` to Ready.
- **Files changed:**
  - `.env.example`, `backend/.env.example`, `frontend/.env.example` (created)
  - `backend/app/core/config.py` (updated — strict Pydantic settings validation)
  - `backend/tests/test_config.py` (created — 11 config validation & security unit tests)
  - `frontend/src/lib/env.ts` (created — Zod frontend environment validator)
  - `frontend/src/lib/api.ts` (updated — consume validated `env.VITE_API_BASE_URL`)
  - `docker-compose.yml` (updated — pass validated backend env vars)
  - `README.md` (updated — Environment Configuration & Secret Hygiene section)
  - `Docs/BACKLOG.md`, `Docs/PROGRESS.md` (updated)
- **Tests executed:**
  - Backend: `ruff check .`, `ruff format --check .`, `mypy`, `pytest -v`
  - Frontend: `npm --prefix frontend run check`, `npm --prefix frontend run build`, Node runtime verification of `parseFrontendEnv`
  - Secret hygiene & Compose check: `git check-ignore -v .env backend/.env frontend/.env .env.production`, Compose YAML check, `verify_tf003.py`
- **Test results:**
  - Backend: `ruff check .` passed; `ruff format --check .` passed (`22 files`); `mypy` passed (`0 issues` in 22 files); `pytest -v` passed (`12 passed` in 0.51s).
  - Frontend: `eslint .`, `prettier --check .`, `tsc -b --noEmit` passed (0 errors); `vite build` passed (798ms); `parseFrontendEnv` runtime validation passed.
  - `.gitignore` check: Confirmed `.env`, `backend/.env`, `frontend/.env`, and `.env.production` are ignored while `*.env.example` files remain trackable.
  - Backlog consistency check: Passed (`M1` 3/11, overall 6/75).
- **Remaining issues:**
  - None for `TF-012`.
- **Next recommended task:** `TF-013 — Configure CI pipeline`


### TF-013 — Configure CI pipeline
- **Status:** Done
- **Date:** 2026-11-28
- **What was implemented:**
  - Created `.github/workflows/ci.yml` running on `push` to `main`, `pull_request` to `main`, and `workflow_dispatch` with least-privilege `contents: read` permissions and per-ref concurrency cancellation.
  - Defined 4 CI jobs with actionable output (GitHub annotations, format diffs, concise tracebacks):
    - `backend`: Python 3.12 setup with pip cache, `ruff check . --output-format=github`, `ruff format --check --diff .`, `mypy`, and `pytest -v --tb=short` under `ENVIRONMENT=test`.
    - `frontend`: Node 22 setup with npm cache, `npm ci`, `npm run lint`, `npm run format:check`, `npm run typecheck`, and `npm run build`.
    - `security-and-hygiene`: tracked `.env` secret-file guard, `docker compose config --quiet`, `npm audit --audit-level=critical`, and `pip-audit --desc`.
    - `ci-gate`: aggregated `CI Gate` job requiring all upstream jobs to succeed for GitHub branch protection enforcement.
  - Added an `autouse` `clean_settings_env` fixture to `backend/tests/test_config.py` so config unit tests stay deterministic when CI sets `ENVIRONMENT=test` and `DATABASE_URL=sqlite:///:memory:`.
  - Documented CI jobs and branch protection policy in `README.md`; updated `Docs/BACKLOG.md` (`TF-013` Done; `M1` 4/11, overall 7/75).
  - *(Also resolved IDE diagnostics raised during `TF-012` review: `NoDecode` comma-separated `CORS_ORIGINS` env parsing and Pyrefly empty-container annotation in `backend/app/core/config.py`, plus `pyrightconfig.json` and `[tool.pyright]` in `backend/pyproject.toml`.)*
- **Files changed:**
  - `.github/workflows/ci.yml` (created)
  - `backend/tests/test_config.py` (updated — `clean_settings_env` fixture + `IsolatedSettings` for CI/Pyright determinism)
  - `backend/app/core/config.py`, `backend/pyproject.toml`, `pyrightconfig.json` (updated/created during pre-`TF-013` IDE/env-parsing fixes)
  - `README.md` (updated — Continuous Integration & branch protection section)
  - `Docs/BACKLOG.md`, `Docs/PROGRESS.md` (updated)
- **Tests executed:**
  - YAML structure verification of `.github/workflows/ci.yml` (`yaml.safe_load` + job/needs/permissions assertions)
  - Backend CI parity: `ruff check . --output-format=github`, `ruff format --check --diff .`, `mypy`, `pytest -v --tb=short` (with `ENVIRONMENT=test`, `DATABASE_URL=sqlite:///:memory:`), and `uvx pyright`
  - Frontend CI parity: `npm run lint`, `npm run format:check`, `npm run typecheck`, `npm run build`, `npm audit --audit-level=critical`
  - Backlog validation (`verify_tf003.py`) and `git status -u --short`
- **Test results:**
  - CI YAML validation: Passed (`['backend', 'ci-gate', 'frontend', 'security-and-hygiene']`; caught & fixed unquoted `sqlite:///:memory:` YAML syntax issue).
  - Backend CI parity: All passed (`ruff check`, `ruff format`, `mypy` 0 issues, `uvx pyright` 0 errors, `pytest` 12/12 passed; caught & fixed ambient CI `ENVIRONMENT=test` leak in `test_config.py`).
  - Frontend CI parity: All passed (`eslint`, `prettier`, `tsc`, `vite build` 820ms, `npm audit --audit-level=critical` exit code 0).
  - Backlog consistency check: Passed (`M1` 4/11, overall 7/75).
- **Remaining issues:**
  - `npm audit` reports 3 non-critical vulnerabilities (2 moderate in `react-router-dom@6`, 1 high in `zod@3`) requiring breaking major upgrades (`react-router-dom@7`, `zod@4`) — tracked for review during `TF-114` security hardening.
  - `docker compose config --quiet` and `pip-audit` run in GitHub Actions Ubuntu runners (local shell lacks Docker Compose plugin).
- **Next recommended task:** `TF-014 — Establish application conventions`


### TF-014 — Establish application conventions
- **Status:** Done
- **Date:** 2026-11-28
- **What was implemented:**
  - Created `Docs/CONVENTIONS.md` documenting TaskFlow's API conventions (versioning, URLs, HTTP status codes, pagination envelope, UTC/ISO date serialization), canonical JSON error envelope & error codes, structured JSON logging & `X-Request-Id` tracing with sensitive-data redaction rules, and PR code-review expectations.
  - Implemented matching backend runtime primitives in `backend/app/core/`:
    - `logging.py`: `JsonLogFormatter`, `request_id_ctx` `ContextVar`, and `configure_logging()`.
    - `errors.py`: `AppError` hierarchy (`BadRequestError`, `UnauthorizedError`, `ForbiddenError`, `NotFoundError`, `ConflictError`, `RateLimitedError`), `ErrorResponse` schema, and unified FastAPI exception handlers (`AppError`, `RequestValidationError`, `StarletteHTTPException`, and sanitized `500` catch-all).
    - `middleware.py`: pure-ASGI `RequestContextMiddleware` validating/generating `X-Request-Id`, attaching it to `scope["state"]` and `request_id_ctx`, logging structured HTTP access lines, and echoing `X-Request-Id` on every response (including `500` errors).
    - `pagination.py`: `PaginationParams`, `PaginationMeta`, and PEP 695 generic `PaginatedResponse[T]`.
  - Wired logging, `RequestContextMiddleware`, CORS `X-Request-Id` exposure, and exception handlers in `backend/app/main.py`.
  - Upgraded `frontend/src/lib/api.ts` with typed `ApiError`, `ApiErrorEnvelope`, `PaginatedResponse<T>`, and a shared `apiRequest<T>()` helper used by `fetchHealth()`.
  - Added 7 unit/API tests in `backend/tests/test_conventions.py`, linked `Docs/CONVENTIONS.md` in `README.md`, and updated `Docs/BACKLOG.md` (`TF-014` Done, `TF-015` Ready; `M1` 5/11, overall 8/75).
- **Files changed:**
  - `Docs/CONVENTIONS.md` (created)
  - `backend/app/core/logging.py`, `backend/app/core/errors.py`, `backend/app/core/middleware.py`, `backend/app/core/pagination.py` (created)
  - `backend/app/main.py` (updated — wired logging, middleware, exception handlers)
  - `backend/tests/test_conventions.py` (created — 7 convention & safety tests)
  - `frontend/src/lib/api.ts` (updated — typed `ApiError`, `PaginatedResponse<T>`, `apiRequest<T>()`)
  - `README.md`, `Docs/BACKLOG.md`, `Docs/PROGRESS.md` (updated)
- **Tests executed:**
  - Backend: `ruff check .`, `ruff format --check --diff .`, `mypy`, `uvx pyright`, `pytest -v` (with `ENVIRONMENT=test`, `DATABASE_URL=sqlite:///:memory:`)
  - Frontend: `npm --prefix frontend run check` (`eslint`, `prettier --check`, `tsc -b --noEmit`), `npm --prefix frontend run build`
  - Backlog validation (`verify_tf003.py`) and `git status -u --short`
- **Test results:**
  - Backend: `ruff check .` passed; `ruff format --check` passed (`27 files`); `mypy` passed (`0 issues` in 27 files); `uvx pyright` passed (`0 errors, 0 warnings`); `pytest -v` passed (**`19 passed`** in 0.58s; caught & fixed Starlette `ServerErrorMiddleware` `request_id` reset order on unhandled `500`s).
  - Frontend: `eslint`, `prettier --check`, `tsc -b --noEmit`, and `vite build` (`869ms`) all passed.
  - Backlog consistency check: Passed (`M1` 5/11, overall 8/75).
- **Remaining issues:**
  - None for `TF-014`.
- **Next recommended task:** `TF-015 — Create base application shell`


### TF-015 — Create base application shell
- **Status:** Done (completes Epic 1 — Engineering Foundation)
- **Date:** 2026-11-28
- **What was implemented:**
  - Defined semantic CSS custom-property design tokens (`--color-primary` Indigo `#4F46E5`, slate surfaces, semantic status/priority tokens, accessible `:focus-visible` ring, `Inter` typography stack, and `prefers-reduced-motion` support) in `frontend/src/index.css` and mapped them in `frontend/tailwind.config.ts` per `Docs/Design.md` §7 and `Docs/DECISIONS.md` (`DES-001`–`DES-004`).
  - Built reusable shared UI primitives in `frontend/src/components/ui/`: `Button` (4 variants, 3 sizes, loading/disabled states), `Badge` (6 semantic tones with icon support), `Card` (`Card`, `CardHeader`, `CardTitle`, `CardDescription`, `CardContent`), and `StateViews` (`EmptyState`, `ErrorState` with retry, `LoadingSkeleton`).
  - Built the responsive, accessible `AppShell` (`frontend/src/components/layout/AppShell.tsx`) with skip-to-main-content link, persistent/collapsible desktop sidebar (`256px` / `64px`), mobile/tablet slide-over drawer (`Escape` + backdrop close), Wave 1 navigation (`Dashboard`, `My Tasks`, `Projects`, `Team`, `Settings`), and top bar displaying live backend `/api/v1/health` status via TanStack Query.
  - Wired `AppProviders` (`PrimeReactProvider`, `QueryClientProvider`, `BrowserRouter`), `createAppQueryClient`, and `AppRoutes` under `frontend/src/app/`, and updated `frontend/src/App.tsx` and `frontend/src/main.tsx`.
  - Configured Vitest (`v5.1.2`) + React Testing Library (`jsdom`) in `frontend/package.json` and `frontend/vite.config.ts`, added 4 shell/UI tests in `frontend/src/components/__tests__/AppShell.test.tsx`, and added `npm run test` to `.github/workflows/ci.yml` and `README.md`.
  - Updated `Docs/BACKLOG.md` marking `TF-015` Done (`M1` 6/11, overall 9/75; Epic 1 complete).
- **Files changed:**
  - `frontend/tailwind.config.ts`, `frontend/src/index.css` (updated — semantic design tokens)
  - `frontend/src/components/ui/Button.tsx`, `Badge.tsx`, `Card.tsx`, `StateViews.tsx`, `index.ts` (created)
  - `frontend/src/components/layout/AppShell.tsx`, `frontend/src/components/index.ts` (created/updated)
  - `frontend/src/app/queryClient.ts`, `providers.tsx`, `router.tsx`, `index.ts` (created/updated)
  - `frontend/src/App.tsx`, `frontend/src/main.tsx` (updated)
  - `frontend/package.json`, `frontend/package-lock.json`, `frontend/vite.config.ts`, `frontend/src/test/setup.ts`, `frontend/src/components/__tests__/AppShell.test.tsx` (created/updated — Vitest + RTL)
  - `.github/workflows/ci.yml`, `README.md`, `Docs/BACKLOG.md`, `Docs/PROGRESS.md` (updated)
- **Tests executed:**
  - Frontend: `npm --prefix frontend run check` (`eslint .`, `prettier --check .`, `tsc -b --noEmit`), `npm --prefix frontend run test` (`vitest run`), `npm --prefix frontend run build` (`vite build`)
  - Backend & CI regression: `pytest -q`, CI YAML verification, `verify_tf003.py`, `git status --short`
- **Test results:**
  - Frontend `eslint .`: Passed (0 errors, 0 warnings; resolved `react-refresh/only-export-components` by extracting `queryClient.ts`).
  - Frontend `prettier --check .`: Passed (`All matched files use Prettier code style!`).
  - Frontend `tsc -b --noEmit`: Passed (0 errors; resolved Windows case-insensitive `@/app` vs `App.tsx` collision and upgraded `vitest` to `^5.1.2` to share `vite@6` and eliminate 2 critical `tinypool` transitive vulnerabilities).
  - Frontend `vitest run`: Passed (**`4 passed`** in `AppShell.test.tsx`, 2.41s).
  - Frontend `vite build`: Passed (`dist/` built in 2.33s).
  - Backend regression: Passed (`19 passed` in 0.55s); CI YAML & backlog consistency checks passed.
- **Remaining issues:**
  - React Router v6 emits informational v7 future-flag warnings in Vitest stderr (non-blocking).
  - Pre-existing 3 non-critical frontend vulnerabilities (`react-router-dom@6`, `zod@3`) remain tracked for `TF-114`.
- **Next recommended task:** `TF-020 — Define initial database schema`


### TF-020 — Define initial database schema
- **Status:** Done
- **Date:** 2026-11-28
- **What was implemented:**
  - Created `Docs/Database.md` documenting TaskFlow's core ERD, all 13 relational tables, UUID primary keys, deterministic Alembic naming conventions, workspace-isolation design, UTC timestamp / calendar `DATE` policy (`DEC-007`), soft-delete/archival columns, constraints, and composite indexes.
  - Created `backend/app/core/db_base.py` (declarative `Base` with deterministic `NAMING_CONVENTION`, `utc_now()`, `UUIDPrimaryKeyMixin`, `TimestampMixin`, `SoftDeleteMixin`) and central model registry `backend/app/core/models.py`.
  - Implemented SQLAlchemy 2.0 ORM models across modular-monolith packages:
    - `users`: `User`, `SystemRole`
    - `auth`: `UserSession`, `AuthToken`, `AuthTokenType`
    - `workspaces`: `Workspace`, `WorkspaceMember`, `WorkspaceInvitation`, `WorkspaceRole`, `InvitationStatus`
    - `projects`: `Project`, `ProjectMember`, `ProjectStatus`, `ProjectPriority`
    - `tasks`: `Task`, `TaskAssignee`, `TaskLabel`, `TaskLabelLink`, `TaskStatus`, `TaskPriority`
    - `audit`: `AuditLog` (append-only, `ON DELETE SET NULL` preserving history on workspace/user deletion)
  - Added 3 schema/constraint test suites in `backend/tests/test_schema.py` covering metadata completeness, end-to-end persistence & relationships with `PRAGMA foreign_keys=ON`, audit-log survival on workspace delete, and database unique/check constraint rejections.
  - Updated `README.md` and `Docs/BACKLOG.md` (`TF-020` Done; `TF-021` & `TF-060` Ready; `M1` 7/11, overall 10/75).
- **Files changed:**
  - `Docs/Database.md` (created)
  - `backend/app/core/db_base.py`, `backend/app/core/models.py` (created)
  - `backend/app/modules/users/models.py`, `auth/models.py`, `workspaces/models.py`, `projects/models.py`, `tasks/models.py`, `audit/models.py` (created)
  - `backend/tests/test_schema.py` (created)
  - `backend/pyproject.toml` (updated — `tests/**/*.py` per-file-ignores for Bandit `S105`/`S106` test fixture strings)
  - `README.md`, `Docs/BACKLOG.md`, `Docs/PROGRESS.md` (updated)
- **Tests executed:**
  - Backend: `ruff check .`, `ruff format --check --diff .`, `mypy`, `uvx pyright`, `pytest -v` (with `ENVIRONMENT=test`, `DATABASE_URL=sqlite:///:memory:`)
  - Backlog validation (`verify_tf003.py`) and `git status --short`
- **Test results:**
  - Backend: `ruff check .` passed; `ruff format --check` passed (`36 files`); `mypy` passed (`0 issues` in 36 files); `uvx pyright` passed (`0 errors, 0 warnings`); `pytest -v` passed (**`22 passed`** in 1.40s).
  - Backlog consistency check: Passed (`M1` 7/11, overall 10/75).
- **Remaining issues:**
  - Schema tests ran against SQLite in-memory with `PRAGMA foreign_keys=ON`; PostgreSQL migration application will be validated with Alembic in `TF-021`.
- **Next recommended task:** `TF-021 — Configure migrations`


### TF-021 — Configure migrations
- **Status:** Done
- **Date:** 2026-11-28
- **What was implemented:**
  - Configured Alembic under `backend/` (`backend/alembic.ini` with `path_separator = os` and no hardcoded DB URL, `backend/alembic/script.py.mako` typed migration template, and `backend/alembic/env.py` loading `DATABASE_URL` from `app.core.config.get_settings()` and importing `app.core.models` onto `Base.metadata`).
  - Autogenerated and verified initial versioned migration `backend/alembic/versions/20261128_1805_0001_initial_core_schema.py` (`revision = "0001"`) creating all 13 core tables, foreign keys, unique/check constraints, and composite indexes with clean reverse `downgrade()`.
  - Updated `backend/Dockerfile` to copy `alembic.ini` and `alembic/` into backend container images.
  - Added migration round-trip and drift tests in `backend/tests/test_migrations.py` validating clean `upgrade head`, zero `compare_metadata` drift, `downgrade base`, re-`upgrade head`, and PostgreSQL offline DDL generation (`upgrade head --sql`).
  - Documented the migration workflow and safety rules in `Docs/Database.md` §4 and `README.md`; updated `Docs/BACKLOG.md` (`TF-021` Done; `TF-022` & `TF-120` Ready; `M1` 8/11, overall 11/75).
  - *(Also resolved 9 Pyrefly `implicit-any-lambda` diagnostics across `backend/app/modules/*/models.py` by extracting typed `enum_values()` in `backend/app/core/db_base.py` prior to starting `TF-021`.)*
- **Files changed:**
  - `backend/alembic.ini`, `backend/alembic/env.py`, `backend/alembic/script.py.mako` (created)
  - `backend/alembic/versions/20261128_1805_0001_initial_core_schema.py` (created)
  - `backend/tests/test_migrations.py` (created)
  - `backend/Dockerfile`, `backend/pyproject.toml` (`known-third-party = ["alembic"]`) (updated)
  - `Docs/Database.md`, `README.md`, `Docs/BACKLOG.md`, `Docs/PROGRESS.md` (updated)
- **Tests executed:**
  - Backend: `ruff check .`, `ruff format --check --diff .`, `mypy`, `uvx pyrefly check`, `uvx pyright`, `pytest -v` (24 tests)
  - Alembic CLI: `alembic upgrade head` & `alembic current` against a clean SQLite file
  - Backlog validation (`verify_tf003.py`) and `git status --short`
- **Test results:**
  - `ruff check .`: Passed (`All checks passed!`)
  - `ruff format --check --diff .`: Passed (`39 files already formatted`)
  - `mypy`: Passed (`Success: no issues found in 37 source files`)
  - `uvx pyrefly check`: Passed (`0 errors`)
  - `uvx pyright`: Passed (`0 errors, 0 warnings, 0 informations`)
  - `pytest -v`: Passed (**`24 passed`** in 1.89s — zero schema drift verified via `compare_metadata`, clean `upgrade`/`downgrade`/`upgrade`, and PostgreSQL offline DDL verified)
  - Alembic CLI: Passed (`Running upgrade -> 0001, initial_core_schema`, `0001 (head)`).
  - Backlog consistency check: Passed (`M1` 8/11, overall 11/75).
- **Remaining issues:**
  - Live PostgreSQL server migration execution will be exercised once PostgreSQL container/service is started locally or in staging (`TF-120`); PostgreSQL DDL generation is already verified via `alembic upgrade head --sql`.
- **Next recommended task:** `TF-022 — Establish data access and service boundaries`


### TF-022 — Establish data access and service boundaries
- **Status:** Done
- **Date:** 2026-11-28
- **What was implemented:**
  - Created `Docs/Architecture.md` documenting TaskFlow's modular-monolith 4-layer architecture (`HTTP Router` → `Application Service` → `Authorization Guard` / `Audit Service` → `Repository`), strict dependency direction, transaction/session lifecycle, and default-deny RBAC enforcement pattern.
  - Implemented SQLAlchemy 2.0 database engine & session management in `backend/app/core/database.py` (`create_db_engine` with `pool_pre_ping=True`, SQLite `PRAGMA foreign_keys=ON`, `StaticPool` for `:memory:`, `get_engine`, `get_session_factory`, `get_db` with automatic rollback on exception, `reset_engine_cache`, and `check_database_health`).
  - Created consistent data-access abstractions in `backend/app/core/repository.py` (`BaseRepository[ModelT]` and `WorkspaceScopedRepository[ModelT]` enforcing `workspace_id` scoping and soft-delete filtering) and transactional audit helper `record_audit_event()` in `backend/app/modules/audit/service.py`.
  - Implemented the default-deny server-side authorization enforcement pattern in `backend/app/core/authorization.py` (`ActorContext`, `Permission`, `ROLE_PERMISSIONS`, `require_active_verified_actor`, `require_system_admin`, `require_workspace_permission`, and `require_project_access`) matching `Docs/DECISIONS.md` (`DEC-001`, `DEC-002`, `DEC-022`).
  - Added 5 comprehensive boundary, tenant-isolation, audit, and RBAC tests in `backend/tests/test_boundaries.py`.
  - Updated `README.md` and `Docs/BACKLOG.md` (`TF-022` Done; `TF-023` & `TF-024` Ready; `M1` 9/11, overall 12/75).
- **Files changed:**
  - `Docs/Architecture.md` (created)
  - `backend/app/core/database.py` (updated — engine/session factory, `get_db`, health check)
  - `backend/app/core/repository.py`, `backend/app/core/authorization.py`, `backend/app/modules/audit/service.py` (created)
  - `backend/tests/test_boundaries.py` (created)
  - `README.md`, `Docs/BACKLOG.md`, `Docs/PROGRESS.md` (updated)
- **Tests executed:**
  - Backend: `ruff check .`, `ruff format --check --diff .`, `mypy`, `uvx pyrefly check`, `uvx pyright`, `pytest -v` (with `ENVIRONMENT=test`, `DATABASE_URL=sqlite:///:memory:`)
  - Backlog validation (`verify_tf003.py`) and `git status --short`
- **Test results:**
  - `ruff check .`: Passed (`All checks passed!`)
  - `ruff format --check --diff .`: Passed (`43 files already formatted`)
  - `mypy`: Passed (`Success: no issues found in 41 source files`)
  - `uvx pyrefly check`: Passed (`0 errors`)
  - `uvx pyright`: Passed (`0 errors, 0 warnings, 0 informations`)
  - `pytest -v`: Passed (**`29 passed`** in 1.98s — DB rollback, workspace-scoped isolation, audit `request_id` capture, email verification/inactive guards, system/workspace role separation, and explicit vs. implicit project-membership RBAC verified)
  - Backlog consistency check: Passed (`M1` 9/11, overall 12/75).
- **Remaining issues:**
  - None for `TF-022`.
- **Next recommended task:** `TF-024 — Add baseline backend tests` (P0 Wave 1; completes all P0 tasks of Milestone `M1` and unblocks `TF-030` authentication; `TF-023` seed data is P1 Wave 2 and can run after or whenever convenient).


### TF-024 — Add baseline backend tests
- **Status:** Done (completes all P0 Wave 1 tasks of Milestone `M1 — Engineering foundation`)
- **Date:** 2026-11-28
- **What was implemented:**
  - Configured strict pytest markers (`unit`, `integration`, `--strict-markers`) in `backend/pyproject.toml`.
  - Added `GET /api/v1/health/ready` in `backend/app/api/v1/router.py` injecting `get_db()` and verifying live database connectivity via `check_database_health()`, returning a sanitized `503 SERVICE_UNAVAILABLE` error envelope on DB error.
  - Created reusable pytest integration fixtures in `backend/tests/conftest.py` (`migrated_db_url` running `alembic upgrade head`, `integration_engine`, `integration_db`, and `api_client` with `get_db` DI override) and deterministic entity factories in `backend/tests/factories.py` (`create_user`, `create_workspace_with_owner`, `add_workspace_member`, `create_project`, `add_project_member`, `create_task`).
  - Added `backend/tests/test_integration_baseline.py` covering RBAC monotonicity & system-separation unit invariants, `/api/v1/health/ready` success & 503 failure paths, and full migrated-DB workspace/project/task/RBAC/audit composition; marked `backend/tests/test_migrations.py` with `@pytest.mark.integration`.
  - Split backend CI testing in `.github/workflows/ci.yml` into explicit unit (`pytest -m "not integration"`) and integration (`pytest -m integration`) steps; updated `README.md` and `Docs/BACKLOG.md` (`TF-024` Done; `TF-030` Ready; `M1` Wave 1 P0 10/10 Done; overall 13/75).
- **Files changed:**
  - `backend/pyproject.toml` (updated — pytest `--strict-markers`, `unit`/`integration` markers, `S107` test ignore)
  - `backend/app/api/v1/router.py` (updated — `GET /api/v1/health/ready` DB readiness endpoint)
  - `backend/tests/conftest.py`, `backend/tests/factories.py`, `backend/tests/test_integration_baseline.py` (created)
  - `backend/tests/test_migrations.py` (updated — `@pytest.mark.integration`)
  - `.github/workflows/ci.yml`, `README.md`, `Docs/BACKLOG.md`, `Docs/PROGRESS.md` (updated)
- **Tests executed:**
  - `ruff check .`, `ruff format --check --diff .`, `mypy`, `uvx pyrefly check`, `uvx pyright`
  - `pytest -m "not integration" -v --tb=short` (unit suite)
  - `pytest -m integration -v --tb=short` (DB + Alembic + API integration suite)
  - CI YAML verification, `verify_tf003.py`, `git status --short`
- **Test results:**
  - `ruff check .`: Passed (`All checks passed!`)
  - `ruff format --check --diff .`: Passed (`46 files already formatted`)
  - `mypy`: Passed (`Success: no issues found in 44 source files`)
  - `uvx pyrefly check`: Passed (`0 errors`)
  - `uvx pyright`: Passed (`0 errors, 0 warnings, 0 informations`)
  - Unit suite (`-m "not integration"`): Passed (**`28 passed`** in 0.33s)
  - Integration suite (`-m integration`): Passed (**`5 passed`** in 1.02s; **33 total backend tests passed**)
  - CI YAML & backlog consistency checks: Passed (`M1` 10/11, overall 13/75).
- **Remaining issues:**
  - `TF-023` (`Create seed data`, P1 Wave 2) remains Ready whenever seed data is desired; all P0 Wave 1 foundation tasks (`M0` and `M1`) are complete.
- **Next recommended task:** `TF-030 — Implement registration/onboarding`



### TF-030 — Implement registration/onboarding
- **Status:** Done
- **Date:** 2026-11-28
- **What was implemented:**
  - Added backend password & token security utilities (`backend/app/core/security.py`) enforcing `DEC-008` password policy (12–128 chars, uppercase, lowercase, number/symbol), Argon2id password hashing/verification (`argon2-cffi`), cryptographically secure random tokens, SHA-256 token hashing, and privacy-conscious email masking (`Design.md` §9.3).
  - Added provider-agnostic transactional email delivery boundary (`backend/app/core/email.py`: `EmailSender` protocol, `ConsoleEmailSender`, `SmtpEmailSender`, `get_email_sender`) per `DEC-017` and a sliding-window IP rate limiter (`backend/app/core/rate_limit.py`: `RateLimiter`, `InMemoryRateLimiter`, `get_rate_limiter`, `get_client_ip`).
  - Implemented the `auth` registration/verification module slice:
    - `backend/app/modules/auth/schemas.py`: `RegisterRequest`/`RegisterResponse`, `VerifyEmailRequest`/`VerifyEmailResponse`, `ResendVerificationRequest`/`ResendVerificationResponse` with Pydantic + `email-validator` normalization and policy checks.
    - `backend/app/modules/auth/repository.py`: `UserAccountRepository` (case-insensitive email lookup) and `AuthTokenRepository` (token hash lookup, latest-token lookup, unused-token invalidation).
    - `backend/app/modules/auth/service.py`: `register_user` (creates unverified `REGULAR_USER`, stores Argon2id hash + 24h SHA-256 hashed verification token, writes `auth.registered` audit log, dispatches verification email, rejects duplicates with `409 EMAIL_ALREADY_REGISTERED`), `verify_email` (single-use + 24h expiry check, marks `email_verified_at` & `used_at`, writes `auth.email_verified` audit log), and `resend_verification_email` (non-revealing `200` for unknown/already-verified emails, enforces 60s per-account cooldown `429 RESEND_COOLDOWN_ACTIVE`, rotates token and invalidates prior unused tokens, writes `auth.verification_resent` audit log).
    - `backend/app/modules/auth/router.py` & `backend/app/api/v1/router.py`: mounted `POST /api/v1/auth/register` (`201`, 5/min/IP), `POST /api/v1/auth/verify-email` (`200`, 10/min/IP), and `POST /api/v1/auth/resend-verification` (`200`, 3/min/IP).
  - Built accessible frontend registration & email verification onboarding UI:
    - Reusable `Input` primitive (`frontend/src/components/ui/Input.tsx`) with labels, required indicators, help text, `role="alert"` inline errors, `aria-invalid`/`aria-describedby`, and password visibility toggle.
    - Centered `AuthLayout` (`frontend/src/components/layout/AuthLayout.tsx`) matching `Design.md` §9.1.
    - Typed auth API client & Zod validation schemas (`frontend/src/features/auth/{api.ts,schemas.ts}`), `RegisterPage` (`/register`), and `VerifyEmailPage` (`/verify-email` supporting post-registration check-email with 60s resend cooldown and `?token=...` auto-verification success/expired-token recovery flows), mounted in `frontend/src/app/router.tsx`.
  - Added comprehensive backend unit + migrated-DB integration tests (`backend/tests/test_auth_registration.py`) and frontend Vitest/RTL tests (`frontend/src/features/auth/__tests__/AuthOnboarding.test.tsx`).
  - Updated `Docs/BACKLOG.md` (`TF-030` Done; `TF-031` Ready; `M2` 1/10 In Progress; overall 14/75).
- **Files changed:**
  - `backend/pyproject.toml` (updated — added `argon2-cffi`, `email-validator`)
  - `backend/app/core/security.py`, `backend/app/core/email.py`, `backend/app/core/rate_limit.py` (created)
  - `backend/app/modules/auth/schemas.py`, `repository.py`, `service.py`, `router.py` (created)
  - `backend/app/api/v1/router.py` (updated — mounted `auth_router`)
  - `backend/tests/test_auth_registration.py` (created — 8 unit + 8 integration tests)
  - `frontend/src/components/ui/Input.tsx`, `frontend/src/components/ui/index.ts` (created/updated)
  - `frontend/src/components/layout/AuthLayout.tsx`, `frontend/src/components/index.ts` (created/updated)
  - `frontend/src/features/auth/api.ts`, `schemas.ts`, `RegisterPage.tsx`, `VerifyEmailPage.tsx` (created)
  - `frontend/src/features/auth/__tests__/AuthOnboarding.test.tsx` (created — 6 tests)
  - `frontend/src/app/router.tsx` (updated — mounted `/register` and `/verify-email` outside `AppShell`)
  - `Docs/BACKLOG.md`, `Docs/PROGRESS.md` (updated)
- **Tests executed:**
  - Backend: `ruff check .`, `ruff format --check --diff .`, `mypy app tests alembic`, `uvx pyrefly check`, `uvx pyright`, `pytest -m "not integration" -v --tb=short`, `pytest -m integration -v --tb=short`
  - Frontend: `npm --prefix frontend run check` (`eslint`, `prettier --check`, `tsc -b --noEmit`), `npm --prefix frontend run test` (`vitest run`), `npm --prefix frontend run build` (`vite build`)
  - Backlog validation (`verify_tf003.py`) and `git status --short`
- **Test results:**
  - Backend `ruff check .` & `ruff format --check --diff .`: Passed (`53 files already formatted`, 0 issues).
  - Backend `mypy`: Passed (`0 issues` in 53 source files).
  - Backend `uvx pyrefly check`: Passed (`0 errors, 0 warnings`).
  - Backend `uvx pyright`: Passed (`0 errors, 0 warnings, 0 informations`).
  - Backend unit suite (`-m "not integration"`): Passed (**`36 passed`**).
  - Backend integration suite (`-m integration`): Passed (**`13 passed`**; **49 total backend tests passed**).
  - Frontend `eslint`, `prettier --check`, `tsc -b --noEmit`, `vite build`: All passed (0 errors).
  - Frontend `vitest run`: Passed (**`10 passed`** across 2 files: 4 `AppShell` + 6 `AuthOnboarding`).
  - Backlog consistency check (`verify_tf003.py`): Passed (`M2` 1/10, overall 14/75).
- **Remaining issues:**
  - Rate limiter uses in-memory sliding windows for local/single-instance MVP; Redis-backed limiter can be swapped behind the `RateLimiter` protocol in production/scaling (`TF-114`/`TF-121`).
  - Login route (`/login`) is intentionally deferred to the next task (`TF-031`).
- **Next recommended task:** `TF-031 — Implement login`



### TF-031 — Implement login
- **Status:** Done
- **Date:** 2026-11-28
- **What was implemented:**
  - Added `PyJWT` (`>=2.9.0,<3.0.0`) to `backend/pyproject.toml` and implemented HS256 JWT access-token signing/verification (`create_access_token`, `decode_access_token`, `AccessTokenClaims` with `sub`, `sys_role`, `sid`, `iat`, `exp` per `DEC-010`) plus constant-time unknown-account timing equalization (`verify_dummy_password`) in `backend/app/core/security.py`.
  - Added `UserSessionRepository` (`backend/app/modules/auth/repository.py`), `HttpOnly` refresh-cookie helpers scoped to `/api/v1/auth` (`backend/app/modules/auth/cookies.py`), and FastAPI Bearer authentication dependencies (`get_current_session_user`, `get_current_user`, `get_current_actor` in `backend/app/modules/auth/dependencies.py`) that validate both the JWT signature/claims and server-side active `UserSession` state.
  - Implemented `authenticate_user` (`backend/app/modules/auth/service.py`) and mounted `POST /api/v1/auth/login` (enforcing `10/min` per IP + `5/min` per normalized email rate limits per `DEC-010`) and `GET /api/v1/auth/me` in `backend/app/modules/auth/router.py`:
    - Returns identical generic `401 INVALID_CREDENTIALS` (`"Invalid email or password."`) for unknown, soft-deleted, or wrong-password logins without leaking account existence or setting cookies.
    - Returns structured `403 EMAIL_NOT_VERIFIED` only after verifying credentials (`DEC-009`) and `403 ACCOUNT_INACTIVE` for deactivated accounts.
    - Persists `UserSession` with SHA-256 hashed refresh token (`token_family_id`, `user_agent`, `ip_address`, 7-day expiry), delivers raw refresh token in an `HttpOnly`, `SameSite=Lax`, `Path=/api/v1/auth` cookie, returns 15-minute Bearer access token + user summary, and audits `auth.login_succeeded` / `auth.login_failed`.
  - Built frontend login flow and in-memory auth session state:
    - Added in-memory access-token attachment (`setAccessTokenGetter`) in `frontend/src/lib/api.ts` (no JWT storage in `localStorage`).
    - Added `AuthProvider` / `useAuth` (`frontend/src/features/auth/{AuthContext.tsx,authContextValue.ts,useAuth.ts}`) wired in `frontend/src/app/providers.tsx` and surfaced signed-in user status in `AppShell` and `DashboardShellPage`.
    - Built accessible `LoginPage` (`/login`, `Design.md` §9.2) with Zod validation, password visibility toggle, generic invalid-credentials alert, `EMAIL_NOT_VERIFIED` banner linking to `/verify-email`, rate-limit feedback, safe redirect handling, and recovery guidance; linked `/login` from `RegisterPage`, `VerifyEmailPage`, and `AppShell`.
  - Added backend unit + migrated-DB integration tests (`backend/tests/test_auth_login.py`) and frontend Vitest/RTL tests (`frontend/src/features/auth/__tests__/AuthLogin.test.tsx`).
  - Updated `Docs/BACKLOG.md` (`TF-031` Done; `TF-032` Ready; `M2` 2/10 In Progress; overall 15/75).
- **Files changed:**
  - `backend/pyproject.toml` (updated — added `PyJWT`)
  - `backend/app/core/security.py` (updated — JWT helpers + `verify_dummy_password`)
  - `backend/app/modules/auth/cookies.py`, `dependencies.py` (created)
  - `backend/app/modules/auth/repository.py`, `schemas.py`, `service.py`, `router.py` (updated)
  - `backend/tests/test_auth_login.py` (created — 2 unit + 6 integration tests)
  - `frontend/src/lib/api.ts` (updated — in-memory Bearer token attachment)
  - `frontend/src/features/auth/api.ts`, `schemas.ts`, `RegisterPage.tsx`, `VerifyEmailPage.tsx` (updated)
  - `frontend/src/features/auth/authContextValue.ts`, `AuthContext.tsx`, `useAuth.ts`, `LoginPage.tsx` (created)
  - `frontend/src/features/auth/__tests__/AuthLogin.test.tsx` (created — 6 tests)
  - `frontend/src/features/auth/__tests__/AuthOnboarding.test.tsx` (updated — verified CTA link check)
  - `frontend/src/app/providers.tsx`, `frontend/src/app/router.tsx`, `frontend/src/components/layout/AppShell.tsx` (updated)
  - `Docs/BACKLOG.md`, `Docs/PROGRESS.md` (updated)
- **Tests executed:**
  - Backend: `ruff check .`, `ruff format --check --diff .`, `mypy app tests alembic`, `uvx pyrefly check`, `uvx pyright`, `pytest -m "not integration" -v --tb=short`, `pytest -m integration -v --tb=short`
  - Frontend: `npm --prefix frontend run check` (`eslint`, `prettier --check`, `tsc -b --noEmit`), `npm --prefix frontend run test` (`vitest run`), `npm --prefix frontend run build` (`vite build`)
  - Backlog validation (`verify_tf003.py`) and `git status --short`
- **Test results:**
  - Backend `ruff check .` & `ruff format --check --diff .`: Passed (`56 files already formatted`, 0 issues).
  - Backend `mypy`: Passed (`0 issues` in 56 source files).
  - Backend `uvx pyrefly check`: Passed (`0 errors, 0 warnings`).
  - Backend `uvx pyright`: Passed (`0 errors, 0 warnings, 0 informations`).
  - Backend unit suite (`-m "not integration"`): Passed (**`38 passed`**).
  - Backend integration suite (`-m integration`): Passed (**`19 passed`**; **57 total backend tests passed**).
  - Frontend `eslint`, `prettier --check`, `tsc -b --noEmit`, `vite build`: All passed (0 errors).
  - Frontend `vitest run`: Passed (**`16 passed`** across 3 files: 4 `AppShell` + 6 `AuthOnboarding` + 6 `AuthLogin`).
  - Backlog consistency check (`verify_tf003.py`): Passed (`M2` 2/10, overall 15/75).
- **Remaining issues:**
  - Logout (`/auth/logout`), refresh-token rotation + reuse detection (`/auth/refresh`), and frontend silent session refresh on reload are intentionally scoped to the next task (`TF-032`).
- **Next recommended task:** `TF-032 — Implement logout and session lifecycle`



### TF-032 — Implement logout and session lifecycle
- **Status:** Done (completes all P0 Wave 1 tasks of Epic 3 — Authentication and Accounts)
- **Date:** 2026-11-28
- **What was implemented:**
  - Extended `backend/app/modules/auth/cookies.py` (`clear_refresh_cookie` clearing `taskflow_refresh_token` with matching `Path=/api/v1/auth`, `HttpOnly`, `Secure`, `SameSite` flags), `backend/app/core/errors.py` (`build_error_response`), `backend/app/modules/auth/repository.py` (`list_non_revoked_for_user`, `revoke_family`, `revoke_all_for_user`), and `backend/app/modules/auth/dependencies.py` (`get_optional_session_user`).
  - Implemented full `DEC-010` session lifecycle services in `backend/app/modules/auth/service.py` and mounted endpoints in `backend/app/modules/auth/router.py`:
    - `POST /api/v1/auth/refresh` (`30/min` per IP): validates `HttpOnly` refresh cookie, rotates refresh token into a new `UserSession` sharing `token_family_id`, marks the prior session revoked with `replaced_by_session_id`, issues a fresh 15m JWT access token, audits `auth.session_refreshed`, and enforces **reuse detection** (replaying any rotated/revoked token revokes the entire `token_family_id`, audits `auth.refresh_reuse_detected`, clears the cookie, and returns `401 REFRESH_TOKEN_REUSED`).
    - `POST /api/v1/auth/logout`: idempotently revokes the active session via Bearer token and/or refresh cookie (works even after access-token expiration), audits `auth.logout`, and clears the refresh cookie.
    - `POST /api/v1/auth/logout-all` & reusable `revoke_all_user_sessions(..., except_session_id=...)`: revokes all active sessions for the user (ready for password reset/change/deactivation in `TF-033`/`TF-034`), audits `auth.logout_all`, and clears the refresh cookie.
    - `GET /api/v1/auth/sessions`: lists active non-expired sessions for the current user with `is_current` indicator.
  - Upgraded frontend session lifecycle management:
    - Added single-retry 401 refresh interceptor (`setSessionRefreshHandler`, `skipAuthRefresh`) in `frontend/src/lib/api.ts` and auth lifecycle API helpers (`refreshSession`, `logoutAccount`, `logoutAllSessions`, `listActiveSessions`) in `frontend/src/features/auth/api.ts`.
    - Upgraded `AuthProvider` (`frontend/src/features/auth/AuthContext.tsx`) with silent session restoration on mount, single-flight refresh deduplication (preventing parallel 401s from colliding on rotating refresh tokens), session-version race guards, and `logout()`.
    - Added accessible `"Sign out"` control in `frontend/src/components/layout/AppShell.tsx` revoking the session and redirecting to `/login`.
  - Added 7 backend migrated-DB session lifecycle integration tests (`backend/tests/test_auth_sessions.py`) and 3 frontend Vitest/RTL lifecycle tests (`frontend/src/features/auth/__tests__/AuthSessionLifecycle.test.tsx`).
  - Updated `Docs/BACKLOG.md` (`TF-032` Done; `TF-033`, `TF-034`, and `TF-040` Ready; `M2` 3/10 In Progress; overall 16/75).
- **Files changed:**
  - `backend/app/core/errors.py` (updated — `build_error_response`)
  - `backend/app/modules/auth/cookies.py`, `repository.py`, `schemas.py`, `dependencies.py`, `service.py`, `router.py` (updated)
  - `backend/tests/test_auth_sessions.py` (created — 7 integration tests)
  - `frontend/src/lib/api.ts`, `frontend/src/features/auth/api.ts`, `authContextValue.ts`, `AuthContext.tsx`, `frontend/src/components/layout/AppShell.tsx` (updated)
  - `frontend/src/features/auth/__tests__/AuthSessionLifecycle.test.tsx` (created — 3 tests), `AuthLogin.test.tsx` (updated — `restoreOnMount={false}`)
  - `Docs/BACKLOG.md`, `Docs/PROGRESS.md` (updated)
- **Tests executed:**
  - Backend: `ruff check .`, `ruff format --check --diff .`, `mypy app tests alembic`, `uvx pyrefly check`, `uvx pyright`, `pytest -m "not integration" -v --tb=short`, `pytest -m integration -v --tb=short`
  - Frontend: `npm --prefix frontend run check` (`eslint`, `prettier --check`, `tsc -b --noEmit`), `npm --prefix frontend run test` (`vitest run`), `npm --prefix frontend run build` (`vite build`)
  - Backlog validation (`verify_tf003.py`) and `git status --short`
- **Test results:**
  - Backend `ruff check .` & `ruff format --check --diff .`: Passed (`57 files already formatted`, 0 issues).
  - Backend `mypy`: Passed (`0 issues` in 57 source files).
  - Backend `uvx pyrefly check`: Passed (`0 errors, 0 warnings`).
  - Backend `uvx pyright`: Passed (`0 errors, 0 warnings, 0 informations`).
  - Backend unit suite (`-m "not integration"`): Passed (**`38 passed`**).
  - Backend integration suite (`-m integration`): Passed (**`26 passed`**; **64 total backend tests passed**).
  - Frontend `eslint`, `prettier --check`, `tsc -b --noEmit`, `vite build`: All passed (0 errors).
  - Frontend `vitest run`: Passed (**`19 passed`** across 4 files: 4 `AppShell` + 6 `AuthOnboarding` + 6 `AuthLogin` + 3 `AuthSessionLifecycle`).
  - Backlog consistency check (`verify_tf003.py`): Passed (`M2` 3/10, overall 16/75).
- **Remaining issues:**
  - None for `TF-032`.
  - Note: `TF-033` (Account recovery) and `TF-034` (Profile settings) are now `Ready` (P1 Wave 2); the next P0 Wave 1 critical-path task in `M2` is `TF-040` (Implement workspace creation).
- **Next recommended task:** `TF-040 — Implement workspace creation` (P0 Wave 1 critical path for `M2`; or `TF-033 — Implement account recovery` if you prefer completing Epic 3 Wave 2 tasks before Epic 4)