"""M0-03: migrations apply cleanly, match the declared schema, and are reversible."""

from __future__ import annotations

from alembic import command
from alembic.autogenerate import compare_metadata
from alembic.migration import MigrationContext
from sqlalchemy import create_engine, inspect

from tests.conftest import alembic_config
from zorvak_api.schema_registry import load_metadata

TABLES = {
    "tasks",
    "task_allocations",
    "task_required_skills",
    "task_assignments",
    "organizations",
    "users",
    "memberships",
    "teams",
    "team_members",
    "auth_sessions",
    "invitations",
    "employee_profiles",
    "skills",
    "employee_skills",
    "weekly_schedules",
    "schedule_change_requests",
    "time_off",
    "holidays",
}


def test_upgrade_downgrade_upgrade_roundtrip(empty_database: str) -> None:
    cfg = alembic_config(empty_database)
    engine = create_engine(empty_database)
    try:
        command.upgrade(cfg, "head")
        assert set(inspect(engine).get_table_names()) >= TABLES

        command.downgrade(cfg, "base")
        assert set(inspect(engine).get_table_names()) <= {"alembic_version"}

        command.upgrade(cfg, "head")
        assert set(inspect(engine).get_table_names()) >= TABLES
    finally:
        engine.dispose()


def test_migrations_match_declared_tables(empty_database: str) -> None:
    command.upgrade(alembic_config(empty_database), "head")
    engine = create_engine(empty_database)
    try:
        with engine.connect() as conn:
            ctx = MigrationContext.configure(conn, opts={"compare_server_default": False})
            diff = compare_metadata(ctx, load_metadata())
    finally:
        engine.dispose()
    assert diff == [], f"Schema drift between migrations and table definitions: {diff}"


def test_every_tenant_table_has_indexed_organization_id(empty_database: str) -> None:
    command.upgrade(alembic_config(empty_database), "head")
    engine = create_engine(empty_database)
    try:
        insp = inspect(engine)
        for table in TABLES - {"organizations", "users", "auth_sessions"}:
            cols = {c["name"]: c for c in insp.get_columns(table)}
            assert "organization_id" in cols, table
            assert cols["organization_id"]["nullable"] is False, table
            indexed = {tuple(ix["column_names"]) for ix in insp.get_indexes(table)}
            assert ("organization_id",) in indexed, f"{table}.organization_id not indexed"
    finally:
        engine.dispose()
