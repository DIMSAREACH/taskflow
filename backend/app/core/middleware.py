import logging
import re
import time
import uuid

from starlette.types import ASGIApp, Message, Receive, Scope, Send

from app.core.logging import request_id_ctx

logger = logging.getLogger("taskflow.http")

_SAFE_REQUEST_ID_RE = re.compile(r"^[A-Za-z0-9._-]{1,64}$")


def _resolve_request_id(raw_value: str | None) -> str:
    if raw_value is not None and _SAFE_REQUEST_ID_RE.fullmatch(raw_value):
        return raw_value
    return str(uuid.uuid4())


class RequestContextMiddleware:
    """Pure ASGI middleware that manages X-Request-Id correlation and structured access logs."""

    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        raw_headers: list[tuple[bytes, bytes]] = list(scope.get("headers", []))
        incoming_id: str | None = None
        for name, value in raw_headers:
            if name.lower() == b"x-request-id":
                incoming_id = value.decode("latin-1", errors="ignore").strip()
                break

        request_id = _resolve_request_id(incoming_id)
        existing_state = scope.get("state")
        if isinstance(existing_state, dict):
            existing_state["request_id"] = request_id
        else:
            scope["state"] = {"request_id": request_id}
        token = request_id_ctx.set(request_id)
        start_time = time.perf_counter()
        status_code = 500

        async def send_with_request_id(message: Message) -> None:
            nonlocal status_code
            if message["type"] == "http.response.start":
                status_code = int(message["status"])
                headers: list[tuple[bytes, bytes]] = list(message.get("headers", []))
                if not any(name.lower() == b"x-request-id" for name, _ in headers):
                    headers.append((b"x-request-id", request_id.encode("ascii")))
                message = {**message, "headers": headers}
            await send(message)

        try:
            await self.app(scope, receive, send_with_request_id)
        finally:
            duration_ms = round((time.perf_counter() - start_time) * 1000, 2)
            logger.info(
                "HTTP request completed",
                extra={
                    "method": scope.get("method", ""),
                    "path": scope.get("path", ""),
                    "status_code": status_code,
                    "duration_ms": duration_ms,
                },
            )
            request_id_ctx.reset(token)
