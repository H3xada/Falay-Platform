"""Human review of AI proposals (M1-05b). The model never decides; people do."""

from __future__ import annotations

import hashlib
import json
import uuid
from datetime import datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel

from backend.modules.ai_intelligence.domain.analysis import FallbackReason, Mode, Proposal

ReviewState = Literal["proposed", "accepted", "edited", "rejected"]
Decision = Literal["accepted", "edited", "rejected"]


class ProposalRecord(BaseModel):
    id: uuid.UUID
    created_at: datetime
    created_by: uuid.UUID
    mode: Mode
    fallback_reason: FallbackReason | None
    provider: str | None
    model: str | None
    schema_version: str
    prompt_version: str
    review_state: ReviewState
    task_id: uuid.UUID | None
    accepted_effort_hours: Decimal | None
    reviewed_by: uuid.UUID | None
    reviewed_at: datetime | None
    proposal: Proposal | None


class ReviewRuleError(ValueError):
    """The decision does not fit the proposal (message is user-facing)."""


def input_digest(title: str, description: str, skill_ids: list[uuid.UUID]) -> str:
    """Stable fingerprint of what the model saw, without storing the text twice."""
    payload = json.dumps(
        {"title": title, "description": description, "skills": sorted(map(str, skill_ids))},
        ensure_ascii=False,
        sort_keys=True,
    )
    return hashlib.sha256(payload.encode()).hexdigest()


def check_decision(
    record: ProposalRecord,
    decision: Decision,
    task_id: uuid.UUID | None,
    effort_hours: Decimal | None,
) -> None:
    if record.mode != "ai_assisted" or record.proposal is None:
        raise ReviewRuleError("Only AI suggestions can be reviewed")
    if record.review_state != "proposed":
        raise ReviewRuleError("This suggestion was already reviewed")
    if decision == "rejected":
        if task_id is not None or effort_hours is not None:
            raise ReviewRuleError("A dismissed suggestion cannot be linked to a task")
        return
    if task_id is None:
        raise ReviewRuleError("Save the task before recording the suggestion as used")
    if decision == "edited" and effort_hours is None:
        raise ReviewRuleError("Enter the hours you used instead")
    if decision == "accepted" and effort_hours is not None:
        low, high = record.proposal.effort_low_hours, record.proposal.effort_high_hours
        if not low <= effort_hours <= high:
            raise ReviewRuleError("Those hours are outside the suggestion; record them as edited")
