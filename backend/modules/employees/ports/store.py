"""Persistence port for profiles, skills and teams."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Protocol

from backend.modules.employees.domain.models import PersonSkill, Profile, Skill, SkillStatus, Team
from backend.shared.contracts.tenancy import TenantScope


class EmployeesStore(Protocol):
    # profiles
    def get_profiles(self, scope: TenantScope) -> dict[uuid.UUID, Profile]: ...

    def upsert_profile(
        self,
        scope: TenantScope,
        membership_id: uuid.UUID,
        display_name: str | None,
        job_title: str | None,
    ) -> Profile: ...

    # skills directory
    def list_skills(self, scope: TenantScope) -> list[Skill]: ...

    def get_skill(self, scope: TenantScope, skill_id: uuid.UUID) -> Skill | None: ...

    def find_skill_by_name(self, scope: TenantScope, name: str) -> Skill | None: ...

    def create_skill(self, scope: TenantScope, name: str, category: str | None) -> Skill: ...

    # person skills
    def list_person_skills(self, scope: TenantScope) -> list[PersonSkill]: ...

    def get_person_skill(
        self, scope: TenantScope, membership_id: uuid.UUID, skill_id: uuid.UUID
    ) -> PersonSkill | None: ...

    def set_person_skill(
        self,
        scope: TenantScope,
        membership_id: uuid.UUID,
        skill_id: uuid.UUID,
        status: SkillStatus,
        verified_by: uuid.UUID | None,
        verified_at: datetime | None,
    ) -> None: ...

    def remove_person_skill(
        self, scope: TenantScope, membership_id: uuid.UUID, skill_id: uuid.UUID
    ) -> bool: ...

    # teams
    def list_teams(self, scope: TenantScope) -> list[Team]: ...

    def get_team(self, scope: TenantScope, team_id: uuid.UUID) -> Team | None: ...

    def find_team_by_name(self, scope: TenantScope, name: str) -> Team | None: ...

    def create_team(
        self, scope: TenantScope, name: str, manager_membership_id: uuid.UUID | None
    ) -> Team: ...

    def update_team(
        self,
        scope: TenantScope,
        team_id: uuid.UUID,
        name: str,
        manager_membership_id: uuid.UUID | None,
    ) -> None: ...

    def add_team_member(
        self, scope: TenantScope, team_id: uuid.UUID, membership_id: uuid.UUID
    ) -> None: ...

    def remove_team_member(
        self, scope: TenantScope, team_id: uuid.UUID, membership_id: uuid.UUID
    ) -> bool: ...
