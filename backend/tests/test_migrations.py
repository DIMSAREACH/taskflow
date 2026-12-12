from pathlib import Path

import pytest
from alembic import command
from alembic.autogenerate import compare_metadata
from alembic.config import Config
from alembic.runtime.migration import MigrationContext
from sqlalchemy import create_engine, inspect

import app.core.models  # noqa: F401
from app.core.db_base import Base

BACKEND_DIR = Path(__file__).resolve().parents[1]
ALEMBIC_INI = BACKEND_DIR / "alembic.ini"


def _make_alembic_config(db_url: str) -> Config:
    cfg = Config(str(ALEMBIC_INI))
    cfg.set_main_option("script_location", str(BACKEND_DIR / "alembic"))
    cfg.set_main_option("sqlalchemy.url", db_url)
    return cfg


@pytest.mark.integration
def test_alembic_upgrade_downgrade_and_zero_schema_drift(tmp_path: Path) -> None:
    db_file = tmp_path / "clean_migration_test.db"
    db_url = f"sqlite:///{db_file.as_posix()}"
    cfg = _make_alembic_config(db_url)

    # 1. Clean upgrade to head
    command.upgrade(cfg, "head")

    engine = create_engine(db_url, future=True)
    try:
        migrated_tables = set(inspect(engine).get_table_names())
        expected_tables = set(Base.metadata.tables.keys())
        assert expected_tables.issubset(migrated_tables)
        assert "alembic_version" in migrated_tables

        # 2. Verify zero schema drift between migrated DB and SQLAlchemy Base.metadata
        with engine.connect() as conn:
            mc = MigrationContext.configure(
                conn,
                opts={"compare_type": True, "compare_server_default": True},
            )
            diffs = compare_metadata(mc, Base.metadata)
        assert diffs == [], f"Unexpected schema drift after upgrade head: {diffs}"
    finally:
        engine.dispose()

    # 3. Clean downgrade to base removes all domain tables
    command.downgrade(cfg, "base")
    engine_after_down = create_engine(db_url, future=True)
    try:
        remaining_domain_tables = set(inspect(engine_after_down).get_table_names()) & set(
            Base.metadata.tables.keys()
        )
        assert remaining_domain_tables == set()
    finally:
        engine_after_down.dispose()

    # 4. Re-upgrade cleanly to head
    command.upgrade(cfg, "head")
    engine_reup = create_engine(db_url, future=True)
    try:
        assert set(Base.metadata.tables.keys()).issubset(
            set(inspect(engine_reup).get_table_names())
        )
    finally:
        engine_reup.dispose()


@pytest.mark.integration
def test_alembic_generates_postgresql_offline_sql(capsys: pytest.CaptureFixture[str]) -> None:
    cfg = _make_alembic_config("postgresql+psycopg://taskflow:placeholder@localhost:5432/taskflow")
    command.upgrade(cfg, "head", sql=True)
    sql_output = capsys.readouterr().out

    assert "CREATE TABLE users" in sql_output
    assert "CREATE TABLE workspaces" in sql_output
    assert "CREATE TABLE projects" in sql_output
    assert "CREATE TABLE tasks" in sql_output
    assert "CREATE TABLE audit_logs" in sql_output
    assert "INSERT INTO alembic_version" in sql_output
