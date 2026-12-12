import json
import logging

from fastapi import APIRouter
from fastapi.testclient import TestClient
from pydantic import BaseModel, Field

from app.core.errors import ConflictError, ErrorDetail, ForbiddenError
from app.core.logging import JsonLogFormatter, request_id_ctx
from app.core.pagination import PaginatedResponse, PaginationMeta, PaginationParams
from app.main import create_app


class _SamplePayload(BaseModel):
    title: str = Field(min_length=3)


def _build_test_client() -> TestClient:
    app = create_app()
    test_router = APIRouter(prefix="/api/v1/_test")

    @test_router.get("/forbidden")
    def trigger_forbidden() -> dict[str, str]:
        raise ForbiddenError("Workspace access denied.", code="WORKSPACE_FORBIDDEN")

    @test_router.get("/conflict")
    def trigger_conflict() -> dict[str, str]:
        raise ConflictError("Duplicate workspace slug.")

    @test_router.post("/validate")
    def trigger_validation(payload: _SamplePayload) -> dict[str, str]:
        return {"title": payload.title}

    @test_router.get("/boom")
    def trigger_unhandled() -> dict[str, str]:
        raise RuntimeError("sensitive internal db connection failure")

    app.include_router(test_router)
    return TestClient(app, raise_server_exceptions=False)


def test_request_id_generated_and_echoed_safely() -> None:
    client = _build_test_client()

    generated = client.get("/api/v1/health")
    assert generated.status_code == 200
    assert "x-request-id" in generated.headers
    assert len(generated.headers["x-request-id"]) >= 8

    custom = client.get("/api/v1/health", headers={"X-Request-Id": "req-abc_123.test"})
    assert custom.headers["x-request-id"] == "req-abc_123.test"

    unsafe = client.get("/api/v1/health", headers={"X-Request-Id": "bad header with spaces\n"})
    assert unsafe.headers["x-request-id"] != "bad header with spaces\n"


def test_app_error_returns_standard_envelope() -> None:
    client = _build_test_client()
    response = client.get("/api/v1/_test/forbidden", headers={"X-Request-Id": "req-403"})

    assert response.status_code == 403
    body = response.json()
    assert body["error"]["code"] == "WORKSPACE_FORBIDDEN"
    assert body["error"]["message"] == "Workspace access denied."
    assert body["error"]["request_id"] == "req-403"


def test_validation_error_returns_422_with_field_details() -> None:
    client = _build_test_client()
    response = client.post("/api/v1/_test/validate", json={"title": "x"})

    assert response.status_code == 422
    body = response.json()
    assert body["error"]["code"] == "VALIDATION_ERROR"
    assert body["error"]["message"] == "Request validation failed."
    assert body["error"]["request_id"] == response.headers["x-request-id"]
    assert len(body["error"]["details"]) == 1
    assert body["error"]["details"][0]["field"] == "body.title"


def test_http_404_uses_standard_envelope() -> None:
    client = _build_test_client()
    response = client.get("/api/v1/does-not-exist")

    assert response.status_code == 404
    body = response.json()
    assert body["error"]["code"] == "NOT_FOUND"
    assert body["error"]["request_id"] == response.headers["x-request-id"]


def test_unhandled_exception_returns_sanitized_500() -> None:
    client = _build_test_client()
    response = client.get("/api/v1/_test/boom", headers={"X-Request-Id": "req-500"})

    assert response.status_code == 500
    body = response.json()
    assert body["error"]["code"] == "INTERNAL_ERROR"
    assert body["error"]["message"] == "An unexpected error occurred."
    assert body["error"]["request_id"] == "req-500"
    assert response.headers["x-request-id"] == "req-500"
    assert "sensitive" not in response.text
    assert "RuntimeError" not in response.text


def test_json_log_formatter_includes_request_id_and_extras() -> None:
    formatter = JsonLogFormatter()
    token = request_id_ctx.set("req-log-42")
    try:
        record = logging.LogRecord(
            name="taskflow.test",
            level=logging.INFO,
            pathname=__file__,
            lineno=1,
            msg="Event %s",
            args=("created",),
            exc_info=None,
        )
        record.workspace_id = "ws-1"
        formatted = formatter.format(record)
    finally:
        request_id_ctx.reset(token)

    parsed = json.loads(formatted)
    assert parsed["level"] == "INFO"
    assert parsed["logger"] == "taskflow.test"
    assert parsed["message"] == "Event created"
    assert parsed["request_id"] == "req-log-42"
    assert parsed["workspace_id"] == "ws-1"
    assert "timestamp" in parsed


def test_pagination_meta_and_params() -> None:
    params = PaginationParams(page=3, page_size=25)
    assert params.offset == 50

    empty_meta = PaginationMeta.build(page=1, page_size=25, total=0)
    assert empty_meta.total_pages == 0

    exact_meta = PaginationMeta.build(page=1, page_size=25, total=50)
    assert exact_meta.total_pages == 2

    partial_meta = PaginationMeta.build(page=1, page_size=25, total=51)
    assert partial_meta.total_pages == 3

    page_response = PaginatedResponse[ErrorDetail](
        items=[ErrorDetail(field="title", message="required")],
        meta=partial_meta,
    )
    assert len(page_response.items) == 1
    assert page_response.meta.total == 51
