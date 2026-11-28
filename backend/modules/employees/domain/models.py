"""People, skills and teams (pure)."""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum


class SkillStatus(StrEnum):
    UNVERIFIED = "unverified"  # claimed by the person or added without review
    VERIFIED = "verified"  # confirmed by an admin/manager; the only status eligibility uses


@dataclass(frozen=True)
class Profile:
    membership_id: uuid.UUID
    display_name: str | None
    job_title: str | None


@dataclass(frozen=True)
class Skill:
    id: uuid.UUID
    name: str
    category: str | None


@dataclass(frozen=True)
class PersonSkill:
    membership_id: uuid.UUID
    skill: Skill
    status: SkillStatus
    verified_by: uuid.UUID | None
    verified_at: datetime | None


@dataclass(frozen=True)
class Team:
    id: uuid.UUID
    name: str
    manager_membership_id: uuid.UUID | None
    member_ids: tuple[uuid.UUID, ...]


class InvalidTextError(ValueError):
    def __init__(self, field: str, message: str) -> None:
        super().__init__(message)
        self.field = field


def clean_text(value: str | None, field: str, max_len: int, *, required: bool) -> str | None:
    """Collapses whitespace; empty optional values become None."""
    if value is None:
        if required:
            raise InvalidTextError(field, f"{field.replace('_', ' ').capitalize()} is required")
        return None
    cleaned = " ".join(value.split())
    if not cleaned:
        if required:
            raise InvalidTextError(field, f"{field.replace('_', ' ').capitalize()} is required")
        return None
    if len(cleaned) > max_len:
        raise InvalidTextError(field, f"Must be at most {max_len} characters")
    return cleaned
