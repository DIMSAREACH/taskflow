# TaskFlow

> **Plan smarter. Work together. Deliver faster.**

TaskFlow is a workspace-based task and project management web application built as a **modular monolith** using **React + TypeScript + Vite + Tailwind CSS + PrimeReact** on the frontend and **Python + FastAPI + SQLAlchemy + Alembic + PostgreSQL + Redis** on the backend.

---

## Project Documentation

Source-of-truth specifications live in the root and `Docs/` directory:

- `AGENT.md` — Engineering and AI agent workflow rules.
- `Docs/PRD.md` — Product Requirements Document (v1.0).
- `Docs/Design.md` — UX/UI design system, screen specs, responsive & accessibility standards.
- `Docs/Plan.md` — Phased delivery roadmap and milestones (`M0`–`M9`).
- `Docs/Task.md` — Actionable task backlog (`TF-001`–`TF-125`).
- `Docs/MVP_SCOPE.md` — Confirmed P0/P1/P2 scope, conflict reconciliation, and scope-change process.
- `Docs/DECISIONS.md` — RBAC permission matrix, task lifecycle, account security, retention, and design baselines.
- `Docs/BACKLOG.md` — Live delivery tracker with owners, statuses, milestones, and dependencies.
- `Docs/CONVENTIONS.md` — API design, error envelope, structured logging, and code-review conventions.
- `Docs/Architecture.md` — Modular-monolith layer boundaries, session/repository patterns, and RBAC enforcement.
- `Docs/Database.md` — Relational database schema, ERD, constraints, and index specification.
- `Docs/PROGRESS.md` — Chronological task completion log.

---

## Repository Structure

```text
TaskFlow/
├── AGENT.md
├── README.md
├── docker-compose.yml          # Local development stack (postgres, redis, backend, frontend)
├── Docs/                       # Product, design, architecture, backlog & progress docs
├── backend/                    # FastAPI modular-monolith backend
│   ├── Dockerfile
│   ├── pyproject.toml
│   ├── app/
│   │   ├── main.py             # FastAPI app factory
│   │   ├── api/v1/             # HTTP v1 routers (/api/v1/health, ...)
│   │   ├── core/               # Config, database, security boundaries
│   │   ├── modules/            # Domain modules (auth, users, workspaces, projects, tasks, collaboration, notifications, audit)
│   │   └── workers/            # Asynchronous worker boundary (Celery)
│   └── tests/                  # Pytest suite
└── frontend/                   # React + TypeScript + Vite frontend
    ├── Dockerfile
    ├── package.json
    ├── index.html
    ├── vite.config.ts
    ├── tailwind.config.ts
    └── src/
        ├── main.tsx
        ├── App.tsx
        ├── app/                # App providers & router boundary
        ├── components/         # Shared UI components
        ├── features/           # Feature modules (auth, dashboard, workspaces, projects, tasks, ...)
        ├── lib/                # API client & shared helpers
        └── types/              # Shared TypeScript domain types
```

---

## Prerequisites

- **Python** `3.12+` (with `venv` or `uv`)
- **Node.js** `20+` and **npm** `10+`
- **Docker** & **Docker Compose** (optional, for running PostgreSQL, Redis, and containerized services together)

---

## Local Development Setup

### Option A — Run Backend and Frontend Directly (Recommended for Local Dev)

#### 1. Backend (`http://localhost:8000`)

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -e ".[dev]"
uvicorn app.main:app --reload --port 8000
```

Verify the backend health endpoint:
- Health check: `GET http://localhost:8000/api/v1/health`
- Interactive OpenAPI docs (non-production): `http://localhost:8000/api/docs`

Run backend database migrations (Alembic):

```powershell
cd backend
.\.venv\Scripts\alembic upgrade head
```

See `Docs/Database.md` §4 for creating, reviewing, and rolling back migrations.

Run backend tests (all, unit-only, or DB integration-only):

```powershell
cd backend
.\.venv\Scripts\pytest -v
.\.venv\Scripts\pytest -m "not integration" -v
.\.venv\Scripts\pytest -m integration -v
```

Run backend linting, formatting check, and strict type checking:

```powershell
cd backend
.\.venv\Scripts\ruff check .
.\.venv\Scripts\ruff format --check .
.\.venv\Scripts\mypy
```

#### 2. Frontend (`http://localhost:5173`)

```powershell
cd frontend
npm install
npm run dev
```

Run frontend linting, formatting check, typecheck, unit tests, and production build:

```powershell
cd frontend
npm run lint
npm run format:check
npm run typecheck
npm run test
npm run build
```

Or run all frontend static checks together:

```powershell
cd frontend
npm run check
```

### Option B — Run Full Stack with Docker Compose

```powershell
docker compose up --build
```

- Frontend: `http://localhost:5173`
- Backend API: `http://localhost:8000/api/v1/health`
- PostgreSQL: `localhost:5432`
- Redis: `localhost:6379`

---

## Environment Configuration & Secret Hygiene

TaskFlow uses validated environment configuration with separate templates for full-stack Docker Compose, backend, and frontend:

- Root Docker Compose template: `.env.example` → copy to `.env`
- Backend template: `backend/.env.example` → copy to `backend/.env`
- Frontend template: `frontend/.env.example` → copy to `frontend/.env`

### Validation Rules
- **Backend (`backend/app/core/config.py`):** Validated at startup via `pydantic-settings`. Secret fields (`SECRET_KEY`, `DATABASE_URL`, `SMTP_PASSWORD`) use `SecretStr` so values are masked in logs/reprs. In `staging` and `production`, startup fails fast if `SECRET_KEY` or `DATABASE_URL` still use development defaults, `SECRET_KEY` is shorter than 32 characters, `COOKIE_SECURE` is `false`, or `CORS_ORIGINS` is empty or contains `*`.
- **Frontend (`frontend/src/lib/env.ts`):** Validated at startup via `zod` (`VITE_API_BASE_URL`, `VITE_APP_NAME`, `VITE_ENVIRONMENT`). Never prefix backend secrets with `VITE_`, as all `VITE_*` values are bundled into client JavaScript.

### Secret Hygiene
- Never commit `.env`, `.env.*` (other than `.env.example`), private keys, or real credentials (`.gitignore` excludes them automatically).
- Generate unique cryptographic secrets for staging/production with:
  ```powershell
  python -c "import secrets; print(secrets.token_urlsafe(48))"
  ```

---

## Continuous Integration (GitHub Actions)

Pull requests and pushes to `main` are validated automatically by `.github/workflows/ci.yml`:

| CI Job | Checks Executed |
|---|---|
| `backend` | `ruff check . --output-format=github`, `ruff format --check --diff .`, `mypy`, `pytest -m "not integration"`, `pytest -m integration` |
| `frontend` | `npm ci`, `npm run lint`, `npm run format:check`, `npm run typecheck`, `npm run test`, `npm run build` |
| `security-and-hygiene` | Guard against tracked `.env` secret files, `docker compose config --quiet`, `npm audit --audit-level=critical`, and `pip-audit` |
| `ci-gate` | Aggregated merge gate (`CI Gate`) that fails if any required job fails |

### Branch Protection Policy (Recommended)
Configure GitHub branch protection on `main` to require pull requests and require the **`CI Gate`** status check to pass before merging so failing lint, type, build, security, or test checks block invalid changes.

---

## Security Notes

- Default credentials in `docker-compose.yml` and `*.env.example` are strictly for local development and are rejected by backend startup validation in `staging` and `production`.
