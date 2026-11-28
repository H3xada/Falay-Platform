"""Role permission policy and workspace validation (pure)."""

import uuid

import pytest

from backend.modules.organizations.application.workspaces import update_member, validate_workspace
from backend.modules.organizations.domain.models import (
    Access,
    Role,
    can_invite,
    can_manage_members,
    can_view_members,
)
from backend.shared.contracts.errors import DomainError, ErrorCode
from backend.shared.contracts.tenancy import TenantScope


@pytest.mark.parametrize(
    ("role", "view", "manage", "invite"),
    [
        (Role.ADMIN, True, True, True),
        (Role.MANAGER, True, False, False),
        (Role.EMPLOYEE, False, False, False),
    ],
)
def test_permission_matrix(role: Role, view: bool, manage: bool, invite: bool) -> None:
    assert can_view_members(role) is view
    assert can_manage_members(role) is manage
    assert can_invite(role) is invite


def test_workspace_validation() -> None:
    assert validate_workspace("  Finance   Ops ", "Asia/Dubai") == ("Finance Ops", "Asia/Dubai")
    for name, tz in [("", "UTC"), ("x" * 201, "UTC"), ("Ok", "Mars/Olympus")]:
        with pytest.raises(DomainError) as exc:
            validate_workspace(name, tz)
        assert exc.value.code is ErrorCode.VALIDATION_ERROR


def test_non_admin_cannot_update_members_before_any_lookup() -> None:
    class ExplodingStore:
        def __getattr__(self, name: str) -> object:
            raise AssertionError(f"store.{name} must not be called")

    access = Access(TenantScope(uuid.uuid4()), uuid.uuid4(), uuid.uuid4(), Role.MANAGER)
    with pytest.raises(DomainError) as exc:
        update_member(ExplodingStore(), access, uuid.uuid4(), Role.ADMIN, None)  # type: ignore[arg-type]
    assert exc.value.code is ErrorCode.FORBIDDEN
