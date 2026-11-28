"""Shared fixtures. Database tests use real PostgreSQL.

Source of the server, in order:
1. ``ZORVAK_TEST_DATABASE_URL`` (e.g. the CI Postgres service) — an admin URL able to
   CREATE/DROP DATABASE;
2. an embedded throwaway server via the ``pgserver`` dev dependency.
If neither is available, database tests are skipped (never silently passed).
"""

from __future__ import annotations

import os
import pathlib
import uuid
from collections.abc import Iterator

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import Engine, create_engine, make_url, text
from sqlalchemy.orm import Session

ROOT = pathlib.Path(__file__).resolve().parents[1]


def _psycopg_url(url: str) -> str:
    parsed = make_url(url)
    return parsed.set(drivername="postgresql+psycopg").render_as_string(hide_password=False)


@pytest.fixture(scope="session")
def pg_admin_url(tmp_path_factory: pytest.TempPathFactory) -> Iterator[str]:
    env_url = os.environ.get("ZORVAK_TEST_DATABASE_URL")
    if env_url:
        yield _psycopg_url(env_url)
        return
    try:
        import pgserver  # type: ignore[import-untyped]
    except ImportError:
        pytest.skip("No PostgreSQL: set ZORVAK_TEST_DATABASE_URL or install dev deps")
    server = pgserver.get_server(tmp_path_factory.mktemp("pg"), cleanup_mode="stop")
    try:
        yield _psycopg_url(server.get_uri())
    finally:
        server.cleanup()


def create_database(admin_url: str) -> str:
    name = f"zorvak_test_{uuid.uuid4().hex[:12]}"
    engine = create_engine(admin_url, isolation_level="AUTOCOMMIT")
    with engine.connect() as conn:
        conn.execute(text(f'CREATE DATABASE "{name}"'))
    engine.dispose()
    return make_url(admin_url).set(database=name).render_as_string(hide_password=False)


def drop_database(admin_url: str, db_url: str) -> None:
    name = make_url(db_url).database
    engine = create_engine(admin_url, isolation_level="AUTOCOMMIT")
    with engine.connect() as conn:
        conn.execute(text(f'DROP DATABASE IF EXISTS "{name}" WITH (FORCE)'))
    engine.dispose()


def alembic_config(db_url: str) -> Config:
    cfg = Config(str(ROOT / "alembic.ini"))
    cfg.set_main_option("script_location", str(ROOT / "migrations"))
    cfg.set_main_option("sqlalchemy.url", db_url.replace("%", "%%"))
    return cfg


@pytest.fixture
def empty_database(pg_admin_url: str) -> Iterator[str]:
    url = create_database(pg_admin_url)
    try:
        yield url
    finally:
        drop_database(pg_admin_url, url)


@pytest.fixture(scope="session")
def migrated_engine(pg_admin_url: str) -> Iterator[Engine]:
    url = create_database(pg_admin_url)
    command.upgrade(alembic_config(url), "head")
    engine = create_engine(url)
    try:
        yield engine
    finally:
        engine.dispose()
        drop_database(pg_admin_url, url)


@pytest.fixture
def db_session(migrated_engine: Engine) -> Iterator[Session]:
    """A session inside an outer transaction that is always rolled back."""
    connection = migrated_engine.connect()
    outer = connection.begin()
    session = Session(bind=connection, join_transaction_mode="create_savepoint")
    try:
        yield session
    finally:
        session.close()
        outer.rollback()
        connection.close()
