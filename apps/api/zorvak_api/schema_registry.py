"""Imports every module's table definitions so the shared ``metadata`` is complete.

Used by Alembic (``migrations/env.py``) and schema tests. It lives in the API assembly,
which is allowed to know all modules, so ``backend/shared`` stays module-agnostic.
"""

from sqlalchemy import MetaData

from backend.shared.infrastructure.db import metadata


def load_metadata() -> MetaData:
    import backend.modules.ai_intelligence.infrastructure.tables
    import backend.modules.availability.infrastructure.tables
    import backend.modules.employees.infrastructure.tables
    import backend.modules.identity.infrastructure.tables
    import backend.modules.organizations.infrastructure.tables
    import backend.modules.tasks.infrastructure.tables  # noqa: F401

    return metadata
