from decimal import Decimal

import pytest
from pydantic import ValidationError

from backend.modules.tasks.domain.models import TaskContent, validate_task
from backend.shared.contracts.errors import DomainError


@pytest.mark.parametrize(
    "data,field",
    [
        ({"title": " "}, "title"),
        ({"effort_estimate_hours": 0}, "effort_estimate_hours"),
        ({"effort_estimate_hours": -1}, "effort_estimate_hours"),
        ({"effort_estimate_hours": "NaN"}, "effort_estimate_hours"),
        ({"effort_estimate_hours": "1.001"}, "effort_estimate_hours"),
        ({"start_at": "2026-12-01T10:00:00"}, "start_at"),
        ({"assignee_membership_id": "someone"}, "assignee_membership_id"),
    ],
)
def test_invalid_fields(data: dict[str, object], field: str) -> None:
    with pytest.raises(ValidationError) as exc:
        TaskContent.model_validate({"title": "Task", **data})
    assert exc.value.errors()[0]["loc"][0] == field


@pytest.mark.parametrize(
    "data,field",
    [
        ({"start_at": "2026-12-02T00:00:00Z", "due_at": "2026-12-01T00:00:00Z"}, "due_at"),
        ({"allocations": [{"week_start_date": "2026-11-30", "planned_hours": 1}]}, "allocations"),
        (
            {
                "effort_estimate_hours": 1,
                "allocations": [{"week_start_date": "2026-11-30", "planned_hours": 2}],
            },
            "allocations",
        ),
        (
            {
                "effort_estimate_hours": 1,
                "allocations": [{"week_start_date": "2026-12-01", "planned_hours": 1}],
            },
            "allocations",
        ),
        (
            {
                "effort_estimate_hours": 1,
                "allocations": [
                    {"week_start_date": "2026-11-30", "planned_hours": 0},
                    {"week_start_date": "2026-11-30", "planned_hours": 1},
                ],
            },
            "allocations",
        ),
    ],
)
def test_invalid_plans(data: dict[str, object], field: str) -> None:
    with pytest.raises(DomainError) as exc:
        validate_task(TaskContent.model_validate({"title": "Task", **data}))
    assert exc.value.details["fields"][0]["loc"] == [field]


def test_estimate_is_not_repeated_across_weeks() -> None:
    task = TaskContent.model_validate(
        {
            "title": "Two weeks",
            "effort_estimate_hours": 8,
            "allocations": [
                {"week_start_date": "2026-11-30", "planned_hours": "3.25"},
                {"week_start_date": "2026-12-07", "planned_hours": "4.75"},
            ],
        }
    )
    validate_task(task)
    assert sum(a.planned_hours for a in task.allocations) == Decimal(8)
    validate_task(TaskContent(title="Estimate needed"))
