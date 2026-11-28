#!/usr/bin/env python3
"""Static module-boundary checker for the modular monolith.

Rules (see docs/architecture/ARCHITECTURE.md, "Dependency rules"):
  R1  A module may import another module ONLY via ``backend.modules.<other>.public``.
  R2  ``domain``, ``application`` and ``ports`` layers must not import web frameworks,
      ORMs, HTTP clients or AI SDKs.
  R3  ``domain`` must not import its own module's ``infrastructure`` or ``api`` layers.
  R4  Nothing under ``backend/`` may import the API assembly (``zorvak_api``).
  R5  ``backend/shared`` must not import any business module.

Usage: ``python scripts/check_boundaries.py [ROOT]`` — exits non-zero on violations.
"""

from __future__ import annotations

import ast
import pathlib
import sys
from dataclasses import dataclass

FORBIDDEN_IN_PURE_LAYERS = (
    "fastapi",
    "starlette",
    "sqlalchemy",
    "alembic",
    "psycopg",
    "httpx",
    "requests",
    "urllib3",
    "aiohttp",
    "openai",
    "anthropic",
    "ollama",
    "pydantic_settings",
)
PURE_LAYERS = ("domain", "application", "ports")


@dataclass(frozen=True)
class Violation:
    path: str
    line: int
    rule: str
    message: str

    def __str__(self) -> str:
        return f"{self.path}:{self.line}: {self.rule} {self.message}"


def _module_name_for(path: pathlib.Path, root: pathlib.Path) -> list[str]:
    rel = path.relative_to(root).with_suffix("")
    parts = list(rel.parts)
    if parts and parts[-1] == "__init__":
        parts = parts[:-1]
    return parts


def _resolve(node: ast.ImportFrom, current: list[str], is_package: bool) -> str:
    if node.level == 0:
        return node.module or ""
    base = current if is_package else current[:-1]
    base = base[: len(base) - (node.level - 1)] if node.level > 1 else base
    return ".".join([*base, *([node.module] if node.module else [])])


def _imports(tree: ast.AST, current: list[str], is_package: bool) -> list[tuple[str, int]]:
    found: list[tuple[str, int]] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            found.extend((alias.name, node.lineno) for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            target = _resolve(node, current, is_package)
            found.append((target, node.lineno))
            # ``from backend.modules.x import public`` style: record submodules too.
            found.extend((f"{target}.{alias.name}", node.lineno) for alias in node.names)
    return found


def check(root: pathlib.Path) -> list[Violation]:
    violations: list[Violation] = []
    backend = root / "backend"
    for path in sorted(backend.rglob("*.py")):
        current = _module_name_for(path, root)
        is_package = path.name == "__init__.py"
        rel = path.relative_to(root).as_posix()
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=rel)
        in_module = len(current) >= 3 and current[:2] == ["backend", "modules"]
        own = current[2] if in_module else None
        layer = current[3] if in_module and len(current) >= 4 else None
        in_shared = current[:2] == ["backend", "shared"]

        for target, line in _imports(tree, current, is_package):
            parts = target.split(".")
            top = parts[0]

            if top == "zorvak_api":
                violations.append(
                    Violation(rel, line, "R4", f"backend imports API assembly: {target}")
                )

            if parts[:2] == ["backend", "modules"] and len(parts) >= 3:
                other = parts[2]
                if in_shared:
                    violations.append(
                        Violation(rel, line, "R5", f"shared imports module: {target}")
                    )
                elif own is not None and other != own and len(parts) >= 4 and parts[3] != "public":
                    violations.append(
                        Violation(rel, line, "R1", f"private cross-module import: {target}")
                    )
                elif (
                    own is not None
                    and other == own
                    and layer == "domain"
                    and len(parts) >= 4
                    and parts[3] in ("infrastructure", "api")
                ):
                    violations.append(
                        Violation(rel, line, "R3", f"domain imports outer layer: {target}")
                    )

            if layer in PURE_LAYERS and top in FORBIDDEN_IN_PURE_LAYERS:
                violations.append(
                    Violation(rel, line, "R2", f"{layer} layer imports framework/IO: {target}")
                )
    # De-duplicate (an ImportFrom can be recorded under several names).
    return sorted(set(violations), key=lambda v: (v.path, v.line, v.rule, v.message))


def main(argv: list[str]) -> int:
    root = (
        pathlib.Path(argv[1]).resolve()
        if len(argv) > 1
        else pathlib.Path(__file__).resolve().parents[1]
    )
    violations = check(root)
    for v in violations:
        print(v)
    if violations:
        print(f"{len(violations)} boundary violation(s) found.", file=sys.stderr)
        return 1
    print("Module boundaries OK.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
