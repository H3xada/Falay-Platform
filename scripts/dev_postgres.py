#!/usr/bin/env python3
"""Start a local PostgreSQL for development without Docker, and apply migrations.

Uses the ``pgserver`` dev dependency (embedded PostgreSQL 16). Data lives in ``.data/pg``
(git-ignored). Prints the ``ZORVAK_DATABASE_URL`` to use, then keeps running until Ctrl+C.

Usage: ``uv run python scripts/dev_postgres.py``
"""

from __future__ import annotations

import pathlib
import time

from alembic import command
from alembic.config import Config
from sqlalchemy import make_url

ROOT = pathlib.Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / ".data" / "pg"


def main() -> int:
    import pgserver  # type: ignore[import-untyped]

    DATA_DIR.mkdir(parents=True, exist_ok=True)
    server = pgserver.get_server(DATA_DIR, cleanup_mode="stop")
    url = (
        make_url(server.get_uri())
        .set(drivername="postgresql+psycopg")
        .render_as_string(hide_password=False)
    )
    cfg = Config(str(ROOT / "alembic.ini"))
    cfg.set_main_option("sqlalchemy.url", url.replace("%", "%%"))
    command.upgrade(cfg, "head")
    print("\nPostgreSQL is running and migrated. In another terminal:\n")
    print(f'  set ZORVAK_DATABASE_URL={url}   (PowerShell: $env:ZORVAK_DATABASE_URL="{url}")')
    print("  uv run uvicorn zorvak_api.main:app --reload --port 8000\n")
    print("Press Ctrl+C to stop.")
    try:
        while True:
            time.sleep(3600)
    except KeyboardInterrupt:
        server.cleanup()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
