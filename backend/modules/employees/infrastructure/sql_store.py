"""PostgreSQL implementation of :class:`EmployeesStore`. Every query is workspace-scoped."""

from __future__ import annotations

import uuid
from collections import defaultdict
from datetime import datetime

from sqlalchemy import delete, func, insert, select, update
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.orm import Session

from backend.modules.employees.domain.models import PersonSkill, Profile, Skill, SkillStatus, Team
from backend.modules.employees.infrastructure import team_repository
from backend.modules.employees.infrastructure.tables import (
    employee_profiles,
    employee_skills,
    skills,
    team_members,
    teams,
)
from backend.shared.contracts.tenancy import TenantScope


class SqlEmployeesStore:
    def __init__(self, session: Session) -> None:
        self._s = session

    # ---------- profiles ----------
    def get_profiles(self, scope: TenantScope) -> dict[uuid.UUID, Profile]:
        rows = self._s.execute(
            select(employee_profiles).where(
                employee_profiles.c.organization_id == scope.organization_id
            )
        ).all()
        return {
            r.membership_id: Profile(r.membership_id, r.display_name, r.job_title) for r in rows
        }

    def upsert_profile(
        self,
        scope: TenantScope,
        membership_id: uuid.UUID,
        display_name: str | None,
        job_title: str | None,
    ) -> Profile:
        stmt = pg_insert(employee_profiles).values(
            id=uuid.uuid4(),
            organization_id=scope.organization_id,
            membership_id=membership_id,
            display_name=display_name,
            job_title=job_title,
        )
        self._s.execute(
            stmt.on_conflict_do_update(
                index_elements=["organization_id", "membership_id"],
                set_={
                    "display_name": display_name,
                    "job_title": job_title,
                    "updated_at": func.now(),
                },
            )
        )
        return Profile(membership_id, display_name, job_title)

    # ---------- skills ----------
    def list_skills(self, scope: TenantScope) -> list[Skill]:
        rows = self._s.execute(
            select(skills)
            .where(skills.c.organization_id == scope.organization_id)
            .order_by(func.lower(skills.c.name))
        ).all()
        return [Skill(r.id, r.name, r.category) for r in rows]

    def get_skill(self, scope: TenantScope, skill_id: uuid.UUID) -> Skill | None:
        r = self._s.execute(
            select(skills).where(
                skills.c.organization_id == scope.organization_id, skills.c.id == skill_id
            )
        ).first()
        return Skill(r.id, r.name, r.category) if r else None

    def find_skill_by_name(self, scope: TenantScope, name: str) -> Skill | None:
        r = self._s.execute(
            select(skills).where(
                skills.c.organization_id == scope.organization_id,
                func.lower(skills.c.name) == name.lower(),
            )
        ).first()
        return Skill(r.id, r.name, r.category) if r else None

    def create_skill(self, scope: TenantScope, name: str, category: str | None) -> Skill:
        skill_id = uuid.uuid4()
        self._s.execute(
            insert(skills).values(
                id=skill_id, organization_id=scope.organization_id, name=name, category=category
            )
        )
        return Skill(skill_id, name, category)

    def _person_skill_query(self, scope: TenantScope):  # type: ignore[no-untyped-def]
        return (
            select(
                employee_skills.c.membership_id,
                employee_skills.c.status,
                employee_skills.c.verified_by_membership_id,
                employee_skills.c.verified_at,
                skills.c.id.label("skill_id"),
                skills.c.name,
                skills.c.category,
            )
            .join(
                skills,
                (skills.c.organization_id == employee_skills.c.organization_id)
                & (skills.c.id == employee_skills.c.skill_id),
            )
            .where(employee_skills.c.organization_id == scope.organization_id)
        )

    @staticmethod
    def _person_skill(r: object) -> PersonSkill:
        return PersonSkill(
            r.membership_id,  # type: ignore[attr-defined]
            Skill(r.skill_id, r.name, r.category),  # type: ignore[attr-defined]
            SkillStatus(r.status),  # type: ignore[attr-defined]
            r.verified_by_membership_id,  # type: ignore[attr-defined]
            r.verified_at,  # type: ignore[attr-defined]
        )

    def list_person_skills(self, scope: TenantScope) -> list[PersonSkill]:
        rows = self._s.execute(
            self._person_skill_query(scope).order_by(func.lower(skills.c.name))
        ).all()
        return [self._person_skill(r) for r in rows]

    def get_person_skill(
        self, scope: TenantScope, membership_id: uuid.UUID, skill_id: uuid.UUID
    ) -> PersonSkill | None:
        r = self._s.execute(
            self._person_skill_query(scope).where(
                employee_skills.c.membership_id == membership_id,
                employee_skills.c.skill_id == skill_id,
            )
        ).first()
        return self._person_skill(r) if r else None

    def set_person_skill(
        self,
        scope: TenantScope,
        membership_id: uuid.UUID,
        skill_id: uuid.UUID,
        status: SkillStatus,
        verified_by: uuid.UUID | None,
        verified_at: datetime | None,
    ) -> None:
        values = {
            "status": status.value,
            "verified_by_membership_id": verified_by,
            "verified_at": verified_at,
        }
        stmt = pg_insert(employee_skills).values(
            id=uuid.uuid4(),
            organization_id=scope.organization_id,
            membership_id=membership_id,
            skill_id=skill_id,
            **values,
        )
        self._s.execute(
            stmt.on_conflict_do_update(
                index_elements=["organization_id", "membership_id", "skill_id"],
                set_={**values, "updated_at": func.now()},
            )
        )

    def remove_person_skill(
        self, scope: TenantScope, membership_id: uuid.UUID, skill_id: uuid.UUID
    ) -> bool:
        result = self._s.execute(
            delete(employee_skills).where(
                employee_skills.c.organization_id == scope.organization_id,
                employee_skills.c.membership_id == membership_id,
                employee_skills.c.skill_id == skill_id,
            )
        )
        return bool(result.rowcount)  # type: ignore[attr-defined]

    # ---------- teams ----------
    def _members_by_team(self, scope: TenantScope) -> dict[uuid.UUID, tuple[uuid.UUID, ...]]:
        rows = self._s.execute(
            select(team_members.c.team_id, team_members.c.membership_id)
            .where(team_members.c.organization_id == scope.organization_id)
            .order_by(team_members.c.created_at)
        ).all()
        grouped: dict[uuid.UUID, list[uuid.UUID]] = defaultdict(list)
        for r in rows:
            grouped[r.team_id].append(r.membership_id)
        return {k: tuple(v) for k, v in grouped.items()}

    def list_teams(self, scope: TenantScope) -> list[Team]:
        members = self._members_by_team(scope)
        return [
            Team(t.id, t.name, t.manager_membership_id, members.get(t.id, ()))
            for t in team_repository.list_teams(self._s, scope)
        ]

    def get_team(self, scope: TenantScope, team_id: uuid.UUID) -> Team | None:
        t = team_repository.get_team(self._s, scope, team_id)
        if t is None:
            return None
        return Team(
            t.id, t.name, t.manager_membership_id, self._members_by_team(scope).get(t.id, ())
        )

    def find_team_by_name(self, scope: TenantScope, name: str) -> Team | None:
        r = self._s.execute(
            select(teams.c.id).where(
                teams.c.organization_id == scope.organization_id,
                func.lower(teams.c.name) == name.lower(),
            )
        ).first()
        return self.get_team(scope, r.id) if r else None

    def create_team(
        self, scope: TenantScope, name: str, manager_membership_id: uuid.UUID | None
    ) -> Team:
        team_id = team_repository.create_team(self._s, scope, name, manager_membership_id)
        return Team(team_id, name, manager_membership_id, ())

    def update_team(
        self,
        scope: TenantScope,
        team_id: uuid.UUID,
        name: str,
        manager_membership_id: uuid.UUID | None,
    ) -> None:
        self._s.execute(
            update(teams)
            .where(teams.c.organization_id == scope.organization_id, teams.c.id == team_id)
            .values(name=name, manager_membership_id=manager_membership_id)
        )

    def add_team_member(
        self, scope: TenantScope, team_id: uuid.UUID, membership_id: uuid.UUID
    ) -> None:
        stmt = pg_insert(team_members).values(
            id=uuid.uuid4(),
            organization_id=scope.organization_id,
            team_id=team_id,
            membership_id=membership_id,
        )
        self._s.execute(stmt.on_conflict_do_nothing())

    def remove_team_member(
        self, scope: TenantScope, team_id: uuid.UUID, membership_id: uuid.UUID
    ) -> bool:
        result = self._s.execute(
            delete(team_members).where(
                team_members.c.organization_id == scope.organization_id,
                team_members.c.team_id == team_id,
                team_members.c.membership_id == membership_id,
            )
        )
        return bool(result.rowcount)  # type: ignore[attr-defined]
