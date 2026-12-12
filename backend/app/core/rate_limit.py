import threading
import time
from collections import deque
from typing import Protocol

from fastapi import Request

from app.core.errors import RateLimitedError


class RateLimiter(Protocol):
    """Sliding-window rate limiter boundary for sensitive auth endpoints (AUTH-016)."""

    def check(self, *, key: str, limit: int, window_seconds: int) -> None: ...


class InMemoryRateLimiter:
    """Thread-safe in-memory sliding-window rate limiter (used in tests and single-node dev)."""

    def __init__(self) -> None:
        self._buckets: dict[str, deque[float]] = {}
        self._lock = threading.Lock()

    def check(self, *, key: str, limit: int, window_seconds: int) -> None:
        now = time.monotonic()
        cutoff = now - window_seconds
        with self._lock:
            bucket = self._buckets.get(key)
            if bucket is None:
                bucket = deque()
                self._buckets[key] = bucket
            while bucket and bucket[0] <= cutoff:
                bucket.popleft()
            if len(bucket) >= limit:
                raise RateLimitedError("Too many authentication attempts. Please try again later.")
            bucket.append(now)

    def reset(self) -> None:
        with self._lock:
            self._buckets.clear()


_default_rate_limiter = InMemoryRateLimiter()


def get_rate_limiter() -> RateLimiter:
    """FastAPI dependency providing the active RateLimiter."""
    return _default_rate_limiter


def reset_rate_limiter() -> None:
    """Reset in-memory rate-limit counters (intended for isolated tests)."""
    _default_rate_limiter.reset()


def get_client_ip(request: Request) -> str:
    """Extract a safe client IP string for rate limiting and audit logging."""
    forwarded_for = request.headers.get("x-forwarded-for")
    if forwarded_for:
        first_hop = forwarded_for.split(",")[0].strip()
        if first_hop:
            return first_hop[:64]
    if request.client and request.client.host:
        return request.client.host[:64]
    return "unknown"
