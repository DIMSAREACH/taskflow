import logging
from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.core.logging import request_id_ctx

logger = logging.getLogger("taskflow.errors")


class ErrorDetail(BaseModel):
    """Field- or item-level error detail safe for client consumption."""

    field: str | None = None
    message: str


class ErrorBody(BaseModel):
    """Standardized error payload body."""

    code: str
    message: str
    details: list[ErrorDetail] | None = None
    request_id: str | None = None


class ErrorResponse(BaseModel):
    """Top-level JSON error envelope for all 4xx/5xx responses."""

    error: ErrorBody


class AppError(Exception):
    """Base application error carrying a safe client-facing message and machine code."""

    def __init__(
        self,
        message: str,
        *,
        status_code: int = 400,
        code: str = "BAD_REQUEST",
        details: list[ErrorDetail] | None = None,
    ) -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.code = code
        self.details = details


class BadRequestError(AppError):
    def __init__(
        self,
        message: str = "Bad request.",
        *,
        code: str = "BAD_REQUEST",
        details: list[ErrorDetail] | None = None,
    ) -> None:
        super().__init__(message, status_code=400, code=code, details=details)


class UnauthorizedError(AppError):
    def __init__(
        self,
        message: str = "Authentication required.",
        *,
        code: str = "UNAUTHORIZED",
    ) -> None:
        super().__init__(message, status_code=401, code=code)


class ForbiddenError(AppError):
    def __init__(
        self,
        message: str = "You do not have permission to perform this action.",
        *,
        code: str = "FORBIDDEN",
    ) -> None:
        super().__init__(message, status_code=403, code=code)


class NotFoundError(AppError):
    def __init__(
        self,
        message: str = "The requested resource was not found.",
        *,
        code: str = "NOT_FOUND",
    ) -> None:
        super().__init__(message, status_code=404, code=code)


class ConflictError(AppError):
    def __init__(
        self,
        message: str = "The request conflicts with the current resource state.",
        *,
        code: str = "CONFLICT",
    ) -> None:
        super().__init__(message, status_code=409, code=code)


class RateLimitedError(AppError):
    def __init__(
        self,
        message: str = "Too many requests. Please try again later.",
        *,
        code: str = "RATE_LIMITED",
    ) -> None:
        super().__init__(message, status_code=429, code=code)


_HTTP_STATUS_CODES: dict[int, str] = {
    400: "BAD_REQUEST",
    401: "UNAUTHORIZED",
    403: "FORBIDDEN",
    404: "NOT_FOUND",
    405: "METHOD_NOT_ALLOWED",
    409: "CONFLICT",
    422: "VALIDATION_ERROR",
    429: "RATE_LIMITED",
}


def _extract_request_id(request: Request | None) -> str | None:
    ctx_id = request_id_ctx.get()
    if ctx_id is not None:
        return ctx_id
    if request is not None:
        state_id = getattr(request.state, "request_id", None)
        if isinstance(state_id, str):
            return state_id
    return None


def _build_error_json(
    *,
    status_code: int,
    code: str,
    message: str,
    request: Request | None = None,
    details: list[ErrorDetail] | None = None,
    headers: dict[str, str] | None = None,
) -> JSONResponse:
    request_id = _extract_request_id(request)
    response_headers: dict[str, str] = dict(headers) if headers else {}
    if request_id is not None and "x-request-id" not in {k.lower() for k in response_headers}:
        response_headers["X-Request-Id"] = request_id

    envelope = ErrorResponse(
        error=ErrorBody(
            code=code,
            message=message,
            details=details,
            request_id=request_id,
        )
    )
    return JSONResponse(
        status_code=status_code,
        content=envelope.model_dump(exclude_none=True),
        headers=response_headers or None,
    )


def build_error_response(
    *,
    status_code: int,
    code: str,
    message: str,
    request: Request | None = None,
    details: list[ErrorDetail] | None = None,
    headers: dict[str, str] | None = None,
) -> JSONResponse:
    """Build a canonical ErrorResponse JSONResponse with request_id propagation."""
    return _build_error_json(
        status_code=status_code,
        code=code,
        message=message,
        request=request,
        details=details,
        headers=headers,
    )


def register_exception_handlers(app: FastAPI) -> None:
    """Register unified exception handlers so all failures return the ErrorResponse envelope."""

    @app.exception_handler(AppError)
    async def handle_app_error(request: Request, exc: AppError) -> JSONResponse:
        if exc.status_code >= 500:
            logger.error("Application error: %s", exc.message, extra={"error_code": exc.code})
        else:
            logger.warning("Client error: %s", exc.message, extra={"error_code": exc.code})
        return _build_error_json(
            status_code=exc.status_code,
            code=exc.code,
            message=exc.message,
            request=request,
            details=exc.details,
        )

    @app.exception_handler(RequestValidationError)
    async def handle_validation_error(
        request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        details: list[ErrorDetail] = []
        for raw_err in exc.errors():
            err: dict[str, Any] = dict(raw_err)
            loc = err.get("loc", ())
            field = ".".join(str(part) for part in loc) if loc else None
            msg = str(err.get("msg", "Invalid value."))
            details.append(ErrorDetail(field=field, message=msg))
        return _build_error_json(
            status_code=422,
            code="VALIDATION_ERROR",
            message="Request validation failed.",
            request=request,
            details=details,
        )

    @app.exception_handler(StarletteHTTPException)
    async def handle_http_exception(request: Request, exc: StarletteHTTPException) -> JSONResponse:
        code = _HTTP_STATUS_CODES.get(exc.status_code, f"HTTP_{exc.status_code}")
        # pyrefly: ignore[unnecessary-type-conversion]
        message = str(exc.detail) if isinstance(exc.detail, str) else "Request failed."
        response_headers = dict(exc.headers) if exc.headers else None
        return _build_error_json(
            status_code=exc.status_code,
            code=code,
            message=message,
            request=request,
            headers=response_headers,
        )

    @app.exception_handler(Exception)
    async def handle_unexpected_exception(request: Request, exc: Exception) -> JSONResponse:
        request_id = _extract_request_id(request)
        logger.exception(
            "Unhandled server exception: %s",
            type(exc).__name__,
            extra={"request_id": request_id},
        )
        return _build_error_json(
            status_code=500,
            code="INTERNAL_ERROR",
            message="An unexpected error occurred.",
            request=request,
        )
