# TaskFlow — Application Conventions (`TF-014`)

**Document:** `Docs/CONVENTIONS.md`  
**Task ID:** `TF-014` — Establish application conventions  
**Status:** Active engineering standard  
**Source References:** `AGENT.md`, `Docs/PRD.md` (§10, §11, §16), `Docs/DECISIONS.md` (`DEC-007`, `DEC-018`)

---

## 1. Purpose

This document defines TaskFlow's mandatory engineering conventions for:
1. **API Design & Contracts** (versioning, URLs, status codes, pagination, timestamps).
2. **Error Handling** (canonical `AppError` hierarchy, JSON error envelope, safe failure rules).
3. **Structured Logging & Tracing** (JSON log format, `X-Request-Id` propagation, redaction policy).
4. **Code Review Expectations** (PR scope, quality/security/accessibility review checklist).

The corresponding runtime implementations live in `backend/app/core/` (`errors.py`, `logging.py`, `middleware.py`, `pagination.py`) and `frontend/src/lib/api.ts`.

---

## 2. API Conventions

### 2.1 Versioning & URL Structure
- All REST endpoints are mounted under **`/api/v1`**.
- Use lowercase plural nouns and kebab-case path segments:
  - `/api/v1/auth/register`, `/api/v1/auth/login`, `/api/v1/auth/logout`, `/api/v1/auth/refresh`
  - `/api/v1/workspaces`, `/api/v1/workspaces/{workspace_id}/members`
  - `/api/v1/workspaces/{workspace_id}/projects`
  - `/api/v1/workspaces/{workspace_id}/projects/{project_id}/tasks`
- Identifiers in paths and payloads are UUID strings.
- Workspace-scoped operations must explicitly scope queries by `workspace_id` and validate workspace membership and RBAC server-side on every request.

### 2.2 HTTP Methods & Status Codes

| Method | Semantics | Success Status |
|---|---|---|
| `GET` | Safe, idempotent read (single resource or paginated list) | `200 OK` |
| `POST` | Create resource or invoke state-changing action | `201 Created` (resource creation) / `200 OK` (action) |
| `PATCH` | Partial update of validated fields | `200 OK` |
| `PUT` | Full replacement where explicitly defined | `200 OK` |
| `DELETE` | Soft-delete or removal according to policy | `204 No Content` or `200 OK` |

Standard client/server error codes:
- `400 Bad Request` — Malformed request or domain precondition failure.
- `401 Unauthorized` — Missing, expired, or invalid authentication credentials.
- `403 Forbidden` — Authenticated user lacks required role/permission (or unverified email where gated).
- `404 Not Found` — Resource does not exist or is inaccessible within the caller's authorized scope.
- `409 Conflict` — Uniqueness collision or invalid state conflict (e.g., editing an archived item).
- `422 Unprocessable Entity` — Schema/field validation failure.
- `429 Too Many Requests` — Rate limit exceeded.
- `500 Internal Server Error` — Unexpected server failure (sanitized response only).

### 2.3 Pagination Convention (`DEC-018`)
All collection endpoints returning unbounded lists support query parameters:
- `page`: integer `>= 1` (default `1`)
- `page_size`: integer `1..100` (default `25`)

Paginated responses use the standard envelope (`backend/app/core/pagination.py`):

```json
{
  "items": [],
  "meta": {
    "page": 1,
    "page_size": 25,
    "total": 0,
    "total_pages": 0
  }
}
```

### 2.4 Dates, Timestamps & Field Naming
- JSON payload keys use `snake_case` consistently across backend schemas and frontend API DTOs.
- System timestamps (`created_at`, `updated_at`, `completed_at`, `archived_at`, `deleted_at`) serialize in **ISO-8601 UTC** (`YYYY-MM-DDTHH:MM:SSZ`).
- Calendar dates (`start_date`, `due_date`) serialize as ISO calendar dates (`YYYY-MM-DD`) per `DEC-007`.

---

## 3. Error Handling Conventions

### 3.1 Canonical JSON Error Envelope
Every `4xx` and `5xx` API response returns the exact envelope (`backend/app/core/errors.py`):

```json
{
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "Request validation failed.",
    "details": [
      {
        "field": "body.email",
        "message": "value is not a valid email address"
      }
    ],
    "request_id": "9f2f7b2c-8b3d-4c8d-9b3a-1e7f4f9c2a11"
  }
}
```

### 3.2 Standard Machine-Readable Error Codes

| HTTP Status | Default `error.code` | Backend Exception Class |
|---|---|---|
| `400` | `BAD_REQUEST` | `BadRequestError` |
| `401` | `UNAUTHORIZED` | `UnauthorizedError` |
| `403` | `FORBIDDEN` | `ForbiddenError` |
| `404` | `NOT_FOUND` | `NotFoundError` |
| `409` | `CONFLICT` | `ConflictError` |
| `422` | `VALIDATION_ERROR` | FastAPI `RequestValidationError` / `ValidationAppError` |
| `429` | `RATE_LIMITED` | `RateLimitedError` |
| `500` | `INTERNAL_ERROR` | Unhandled `Exception` fallback handler |

Feature modules may supply more specific uppercase `snake_case` codes (such as `EMAIL_NOT_VERIFIED` or `AUTH_INVALID_CREDENTIALS`) when subclasses of `AppError` are raised.

### 3.3 Security & Safety Rules for Errors
- **Never** include stack traces, SQL queries, table names, internal file paths, or environment values in API responses.
- Authentication endpoints must return non-revealing messages (e.g., generic invalid-credentials and password-reset responses per `DEC-008` / `DEC-011`).
- Unhandled `500` errors log the full traceback server-side tagged with `request_id` and return only `"An unexpected error occurred."` to the client.
- Frontend code parses API errors through `ApiError` in `frontend/src/lib/api.ts` and displays actionable, user-safe feedback.

---

## 4. Logging & Request-Tracing Conventions

### 4.1 Structured JSON Format
Backend logs emit single-line JSON to `stdout` (`backend/app/core/logging.py`) containing:
- `timestamp`: ISO-8601 UTC timestamp
- `level`: `DEBUG | INFO | WARNING | ERROR | CRITICAL`
- `logger`: module logger name
- `message`: concise event summary
- `request_id`: correlation ID bound via `ContextVar` (when inside an HTTP request)
- Optional structured fields (`method`, `path`, `status_code`, `duration_ms`, `user_id`, `workspace_id`)

### 4.2 Request Correlation (`X-Request-Id`)
- `RequestContextMiddleware` (`backend/app/core/middleware.py`) inspects incoming `X-Request-Id`.
- If the header matches a safe character set (`[A-Za-z0-9._-]`, length `1..64`), it is reused; otherwise a fresh UUID4 is generated.
- The resolved `request_id` is stored in `request_id_ctx`, attached to every structured log line, included in all JSON error responses, and returned in the `X-Request-Id` response header.

### 4.3 Log Level Guidelines
- `DEBUG`: Detailed local diagnostic trace (disabled in production).
- `INFO`: Lifecycle events, HTTP access summary, domain state transitions.
- `WARNING`: Expected failure paths worth observing (auth failures, rate limits, permission denials, validation spikes).
- `ERROR`: Unexpected exceptions, database/external service failures.

### 4.4 Sensitive Data Redaction Policy
Logs must **never** record:
- Plaintext passwords or password hashes.
- `Authorization` headers, cookies, JWTs, refresh tokens, verification tokens, or password-reset tokens.
- `SECRET_KEY`, `DATABASE_URL` credentials, or SMTP/storage credentials.
- Full uploaded file contents or excessive personal data beyond actor/target UUIDs.

---

## 5. Code Review Expectations

Every change/PR must meet the following review standards before approval or merge:

1. **Scope & Traceability:** Tied to a specific `TF-xxx` task ID; no unrelated refactors, dead code, or unapproved scope changes.
2. **Correctness & Boundaries:** Clear modular-monolith separation (routers delegate business rules to services; services enforce invariants and persistence cleanly).
3. **Security & Isolation:** Server-side authentication, RBAC checks, and workspace scoping enforced on every protected operation; input validated with Pydantic/Zod; no hardcoded secrets or sensitive log leaks.
4. **UX & Accessibility (Frontend):** Reuses design tokens and shared components; handles loading, empty, error, validation, and permission-denied states; preserves keyboard navigation, visible focus, and semantic ARIA labels.
5. **Automated Verification:**
   - Backend: `ruff check .`, `ruff format --check .`, `mypy`, `pytest` all pass with zero regressions.
   - Frontend: `npm run lint`, `npm run format:check`, `npm run typecheck`, `npm run build` (and unit/UI tests once added) all pass.
   - CI: `CI Gate` check passes cleanly.
6. **Documentation & Tracking:** Schema, API, or workflow changes update relevant docs (`README.md`, `Docs/BACKLOG.md`, `Docs/PROGRESS.md`).
