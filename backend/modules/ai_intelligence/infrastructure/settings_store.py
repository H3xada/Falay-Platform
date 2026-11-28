from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from backend.modules.ai_intelligence.domain.settings import WorkspaceAISettings, default_settings
from backend.modules.ai_intelligence.infrastructure.tables import workspace_ai_settings as t


class SqlAISettingsStore:
    def __init__(self, session: Session) -> None:
        self._session = session

    def get(self, organization_id: uuid.UUID) -> WorkspaceAISettings:
        row = (
            self._session.execute(select(t).where(t.c.organization_id == organization_id))
            .mappings()
            .first()
        )
        if row is None:
            return default_settings(organization_id)
        return WorkspaceAISettings(
            organization_id=row["organization_id"],
            mode=row["mode"],
            protocol=row["protocol"],
            preset=row["preset"],
            base_url=row["base_url"],
            model=row["model"],
            api_key_ciphertext=row["api_key_ciphertext"],
            updated_at=row["updated_at"],
            updated_by=row["updated_by"],
        )

    def save(self, settings: WorkspaceAISettings, actor: uuid.UUID) -> WorkspaceAISettings:
        values: dict[str, Any] = {
            "mode": settings.mode,
            "protocol": settings.protocol,
            "preset": settings.preset,
            "base_url": settings.base_url,
            "model": settings.model,
            "api_key_ciphertext": settings.api_key_ciphertext,
            "updated_by": actor,
            "updated_at": func.now(),
        }
        statement = insert(t).values(organization_id=settings.organization_id, **values)
        self._session.execute(
            statement.on_conflict_do_update(index_elements=[t.c.organization_id], set_=values)
        )
        return self.get(settings.organization_id)
