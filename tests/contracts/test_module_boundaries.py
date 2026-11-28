"""M0-02: enforce modular-monolith boundaries and module layout."""

import pathlib
import textwrap

import pytest

from scripts.check_boundaries import check

ROOT = pathlib.Path(__file__).resolve().parents[2]
EXPECTED_MODULES = {
    "identity",
    "organizations",
    "employees",
    "availability",
    "tasks",
    "workload",
    "recommendations",
    "ai_intelligence",
    "audit",
}
LAYERS = ("domain", "application", "ports", "infrastructure", "api", "tests")


def test_repository_has_no_boundary_violations() -> None:
    violations = check(ROOT)
    assert violations == [], "\n".join(map(str, violations))


def test_every_module_has_layered_layout_and_public_interface() -> None:
    modules_dir = ROOT / "backend" / "modules"
    found = {p.name for p in modules_dir.iterdir() if p.is_dir() and not p.name.startswith("__")}
    assert found == EXPECTED_MODULES
    for name in EXPECTED_MODULES:
        module = modules_dir / name
        assert (module / "public.py").is_file(), f"{name} lacks public.py"
        for layer in LAYERS:
            assert (module / layer / "__init__.py").is_file(), f"{name}/{layer} missing"


def _write(root: pathlib.Path, rel: str, body: str) -> None:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(textwrap.dedent(body), encoding="utf-8")


@pytest.mark.parametrize(
    ("rel", "body", "rule"),
    [
        (
            "backend/modules/tasks/application/use.py",
            "from backend.modules.workload.domain.capacity import x\n",
            "R1",
        ),
        (
            "backend/modules/tasks/application/use.py",
            "import backend.modules.workload.infrastructure.repo\n",
            "R1",
        ),
        ("backend/modules/tasks/domain/rules.py", "import fastapi\n", "R2"),
        ("backend/modules/tasks/ports/repo.py", "from sqlalchemy import select\n", "R2"),
        ("backend/modules/tasks/application/svc.py", "import httpx\n", "R2"),
        ("backend/modules/tasks/domain/rules.py", "from ..infrastructure import repo\n", "R3"),
        ("backend/modules/tasks/infrastructure/repo.py", "from zorvak_api import main\n", "R4"),
        ("backend/shared/contracts/x.py", "from backend.modules.tasks import public\n", "R5"),
    ],
)
def test_checker_detects_each_rule(tmp_path: pathlib.Path, rel: str, body: str, rule: str) -> None:
    _write(tmp_path, rel, body)
    rules = {v.rule for v in check(tmp_path)}
    assert rule in rules


def test_checker_allows_public_interface_and_own_layers(tmp_path: pathlib.Path) -> None:
    _write(
        tmp_path,
        "backend/modules/recommendations/application/use.py",
        """
        from backend.modules.workload import public
        from backend.modules.workload.public import something
        from backend.modules.recommendations.domain import rules
        from ..ports import repo
        """,
    )
    _write(
        tmp_path, "backend/modules/recommendations/infrastructure/repo.py", "import sqlalchemy\n"
    )
    assert check(tmp_path) == []
