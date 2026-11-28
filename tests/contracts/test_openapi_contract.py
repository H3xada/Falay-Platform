"""M0-02: the published OpenAPI contract matches the running app and stays versioned."""

import json

from scripts.export_openapi import OUTPUT, render


def test_committed_openapi_matches_generated() -> None:
    assert OUTPUT.exists(), "run: uv run python scripts/export_openapi.py"
    assert OUTPUT.read_text(encoding="utf-8") == render(), (
        "OpenAPI drift: run `uv run python scripts/export_openapi.py` and regenerate the client"
    )


def test_all_paths_are_versioned_and_have_operation_ids() -> None:
    spec = json.loads(render())
    assert spec["paths"], "no paths published"
    for path, ops in spec["paths"].items():
        assert path.startswith("/api/v1/"), path
        for method, op in ops.items():
            assert op.get("operationId"), f"{method.upper()} {path} lacks operationId"


def test_error_envelope_is_published() -> None:
    schemas = json.loads(render())["components"]["schemas"]
    assert {"ErrorResponse", "ErrorBody", "ErrorCode"} <= set(schemas)
