from fastapi import Response

from app.core.config import Settings, get_settings

REFRESH_COOKIE_NAME = "taskflow_refresh_token"
REFRESH_COOKIE_PATH = "/api/v1/auth"


def set_refresh_cookie(
    response: Response,
    *,
    raw_refresh_token: str,
    settings: Settings | None = None,
) -> None:
    """Attach the HttpOnly refresh-token cookie scoped to /api/v1/auth (DEC-010)."""
    cfg = settings or get_settings()
    response.set_cookie(
        key=REFRESH_COOKIE_NAME,
        value=raw_refresh_token,
        max_age=cfg.refresh_token_expire_days * 86_400,
        path=REFRESH_COOKIE_PATH,
        httponly=True,
        secure=cfg.cookie_secure,
        samesite=cfg.cookie_samesite,
    )


def clear_refresh_cookie(
    response: Response,
    *,
    settings: Settings | None = None,
) -> None:
    """Clear the HttpOnly refresh-token cookie with matching security attributes (DEC-010)."""
    cfg = settings or get_settings()
    response.delete_cookie(
        key=REFRESH_COOKIE_NAME,
        path=REFRESH_COOKIE_PATH,
        httponly=True,
        secure=cfg.cookie_secure,
        samesite=cfg.cookie_samesite,
    )
