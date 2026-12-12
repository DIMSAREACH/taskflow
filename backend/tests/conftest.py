from collections.abc import Generator
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session

from app.core.database import create_db_engine, get_db
from app.main import create_app

BACKEND_DIR = Path(__file__).resolve().parents[1]
ALEMBIC_INI = BACKEND_DIR / "alembic.ini"


def _alembic_config_for_url(db_url: str) -> Config:
    cfg = Config(str(ALEMBIC_INI))
    cfg.set_main_option("script_location", str(BACKEND_DIR / "alembic"))
    cfg.set_main_option("sqlalchemy.url", db_url)
    return cfg


@pytest.fixture
def migrated_db_url(tmp_path: Path) -> str:
    """Create a fresh SQLite database upgraded to Alembic head for integration tests."""
    db_path = tmp_path / "taskflow_integration.db"
    db_url = f"sqlite:///{db_path.as_posix()}"
    command.upgrade(_alembic_config_for_url(db_url), "head")
    return db_url


@pytest.fixture
def integration_engine(migrated_db_url: str) -> Generator[Engine, None, None]:
    """SQLAlchemy engine bound to the clean Alembic-migrated test database."""
    engine = create_db_engine(migrated_db_url)
    try:
        yield engine
    finally:
        engine.dispose()


@pytest.fixture
def integration_db(integration_engine: Engine) -> Generator[Session, None, None]:
    """Isolated SQLAlchemy session backed by the Alembic-migrated integration database."""
    with Session(integration_engine, autoflush=False, expire_on_commit=False) as session:
        yield session


@pytest.fixture
def api_client(integration_db: Session) -> Generator[TestClient, None, None]:
    """FastAPI TestClient wired to the Alembic-migrated integration database via DI override."""
    app = create_app()

    def _override_get_db() -> Generator[Session, None, None]:
        yield integration_db

    app.dependency_overrides[get_db] = _override_get_db
    with TestClient(app, raise_server_exceptions=False) as client:
        yield client
    app.dependency_overrides.clear()
