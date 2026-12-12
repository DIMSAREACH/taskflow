from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import check_database_health, get_db
from app.core.errors import AppError
from app.modules.auth.router import auth_router

api_v1_router = APIRouter()
api_v1_router.include_router(auth_router)


@api_v1_router.get("/health", tags=["system"])
def health_check() -> dict[str, str]:
    """Liveness smoke endpoint (no external dependencies)."""
    settings = get_settings()
    return {
        "status": "ok",
        "service": settings.app_name,
        "version": settings.app_version,
    }


@api_v1_router.get("/health/ready", tags=["system"])
def readiness_check(db: Annotated[Session, Depends(get_db)]) -> dict[str, str]:
    """Readiness probe verifying database connectivity."""
    try:
        db_ok = check_database_health(db)
    except SQLAlchemyError as exc:
        raise AppError(
            "Service dependency check failed.",
            status_code=503,
            code="SERVICE_UNAVAILABLE",
        ) from exc

    if not db_ok:
        raise AppError(
            "Service dependency check failed.",
            status_code=503,
            code="SERVICE_UNAVAILABLE",
        )

    return {"status": "ok", "database": "ok"}
