"""Every user-facing server error message must have an Arabic translation.

Messages stay English on the wire with stable codes; the shared client translates
them (packages/api-client/src/messages.ar.json). This test fails when a new
message is added without a translation, so Arabic users never see English errors.
"""

import ast
import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]
CATALOG = ROOT / "packages" / "api-client" / "src" / "messages.ar.json"
MESSAGE_CALLS = {
    "DomainError",
    "invalid",
    "_invalid",
    "_forbidden",
    "_manager_only",
    "_validation",
    "_field_error",
    "_envelope",
    "ValidationProblemError",
    "InvalidTextError",
    "ReviewRuleError",
}


def _text(node: ast.AST) -> str | None:
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return node.value
    if isinstance(node, ast.JoinedStr):  # f-strings become "{}" placeholders
        return "".join(v.value if isinstance(v, ast.Constant) else "{}" for v in node.values)
    return None


def _server_messages() -> set[str]:
    found: set[str] = set()
    sources = [*(ROOT / "backend").rglob("*.py"), *(ROOT / "apps" / "api").rglob("*.py")]
    for path in sources:
        if "tests" in path.parts or ".venv" in path.parts:
            continue
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if isinstance(node, ast.Call):
                func = node.func
                name = func.id if isinstance(func, ast.Name) else getattr(func, "attr", "")
                if name in MESSAGE_CALLS:
                    for arg in [*node.args, *(k.value for k in node.keywords)]:
                        text = _text(arg)
                        if text and " " in text:
                            found.add(text)
            if isinstance(node, ast.Assign) and any(
                isinstance(t, ast.Name) and t.id.isupper() and "FAIL" in t.id for t in node.targets
            ):
                text = _text(node.value)
                if text and " " in text:
                    found.add(text)
    return found


def test_every_server_error_message_has_arabic() -> None:
    catalog = json.loads(CATALOG.read_text(encoding="utf-8"))
    messages = _server_messages()
    assert len(messages) > 50  # guards against the extractor silently finding nothing
    missing = sorted(m for m in messages if m not in catalog["messages"])
    assert not missing, f"Add Arabic for these messages to {CATALOG.name}: {missing}"


def test_catalog_covers_every_error_code() -> None:
    from backend.shared.contracts.errors import ErrorCode

    codes = json.loads(CATALOG.read_text(encoding="utf-8"))["codes"]
    assert {c.value for c in ErrorCode} <= set(codes)
    assert all(v.strip() for v in codes.values())
