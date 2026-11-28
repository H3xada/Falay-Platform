from __future__ import annotations

import uuid
from decimal import Decimal
from typing import Any

from sqlalchemy import func, insert, select, update
from sqlalchemy.orm import Session

from backend.modules.ai_intelligence.domain.analysis import Proposal, TaskAnalysis
from backend.modules.ai_intelligence.domain.review import Decision, ProposalRecord
from backend.modules.ai_intelligence.infrastructure.tables import ai_task_proposals as t


def _record(row: Any) -> ProposalRecord:
    return ProposalRecord(
        id=row["id"],
        created_at=row["created_at"],
        created_by=row["created_by"],
        mode=row["mode"],
        fallback_reason=row["fallback_reason"],
        provider=row["provider"],
        model=row["model"],
        schema_version=row["schema_version"],
        prompt_version=row["prompt_version"],
        review_state=row["review_state"],
        task_id=row["task_id"],
        accepted_effort_hours=row["accepted_effort_hours"],
        reviewed_by=row["reviewed_by"],
        reviewed_at=row["reviewed_at"],
        proposal=Proposal.model_validate(row["proposal_json"]) if row["proposal_json"] else None,
    )


class SqlProposalStore:
    def __init__(self, session: Session) -> None:
        self._session = session

    def add(
        self, organization_id: uuid.UUID, actor: uuid.UUID, analysis: TaskAnalysis, digest: str
    ) -> uuid.UUID:
        proposal_id = uuid.uuid4()
        self._session.execute(
            insert(t).values(
                id=proposal_id,
                organization_id=organization_id,
                created_by=actor,
                mode=analysis.mode,
                fallback_reason=analysis.fallback_reason,
                provider=analysis.provider,
                model=analysis.model,
                schema_version=analysis.schema_version,
                prompt_version=analysis.prompt_version,
                locale=analysis.locale,
                input_digest=digest,
                duration_ms=analysis.duration_ms,
                proposal_json=analysis.proposal.model_dump(mode="json")
                if analysis.proposal
                else None,
            )
        )
        return proposal_id

    def get(
        self, organization_id: uuid.UUID, proposal_id: uuid.UUID, *, lock: bool = False
    ) -> ProposalRecord | None:
        query = select(t).where(t.c.organization_id == organization_id, t.c.id == proposal_id)
        if lock:
            query = query.with_for_update()
        row = self._session.execute(query).mappings().first()
        return _record(row) if row else None

    def review(
        self,
        organization_id: uuid.UUID,
        proposal_id: uuid.UUID,
        actor: uuid.UUID,
        decision: Decision,
        task_id: uuid.UUID | None,
        effort_hours: Decimal | None,
    ) -> ProposalRecord:
        self._session.execute(
            update(t)
            .where(t.c.organization_id == organization_id, t.c.id == proposal_id)
            .values(
                review_state=decision,
                task_id=task_id,
                accepted_effort_hours=effort_hours,
                reviewed_by=actor,
                reviewed_at=func.now(),
            )
        )
        record = self.get(organization_id, proposal_id)
        if record is None:  # pragma: no cover - the caller holds a row lock
            raise LookupError("proposal vanished during review")
        return record

    def for_task(self, organization_id: uuid.UUID, task_id: uuid.UUID) -> list[ProposalRecord]:
        rows = self._session.execute(
            select(t)
            .where(t.c.organization_id == organization_id, t.c.task_id == task_id)
            .order_by(t.c.reviewed_at.desc().nulls_last(), t.c.created_at.desc())
            .limit(20)
        ).mappings()
        return [_record(row) for row in rows]
