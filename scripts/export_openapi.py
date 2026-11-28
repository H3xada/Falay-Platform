#!/usr/bin/env python3
"""Export the API's OpenAPI document to ``packages/api-client/openapi.json``.

The committed file is the published v1 contract; the generated TypeScript client is
built from it and ``tests/contracts/test_openapi_contract.py`` fails if it drifts.

Usage: ``uv run python scripts/export_openapi.py [--check]``
"""

from __future__ import annotations

import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "packages" / "api-client" / "openapi.json"


def render() -> str:
    from zorvak_api.main import create_app
    from zorvak_api.settings import Settings

    spec = create_app(Settings(env="test")).openapi()
    return json.dumps(spec, indent=2, sort_keys=True, ensure_ascii=False) + "\n"


def main(argv: list[str]) -> int:
    rendered = render()
    if "--check" in argv:
        current = OUTPUT.read_text(encoding="utf-8") if OUTPUT.exists() else ""
        if current != rendered:
            print(f"{OUTPUT.relative_to(ROOT)} is out of date; run scripts/export_openapi.py")
            return 1
        print("OpenAPI contract up to date.")
        return 0
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(rendered, encoding="utf-8", newline="\n")
    print(f"Wrote {OUTPUT.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
