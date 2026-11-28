# Third-party license audit

Falay is licensed under the [Apache License 2.0](../../LICENSE) (Copyright 2026 Zorvak Labs). This audit records the licenses of third-party dependencies and assets as of 2026-11-28 (lockfiles `uv.lock` and `pnpm-lock.yaml`). Re-run it when dependencies change.

**How it was produced**
- Python: package metadata (`License-Expression`, classifiers, bundled LICENSE files) of every distribution installed by `uv sync`.
- JavaScript: `pnpm licenses list --prod --json` and `pnpm licenses list --dev --json`.

**Result:** no GPL, AGPL, SSPL, or non-commercial licenses anywhere. Every license found allows Falay to be distributed under Apache-2.0. Weak-copyleft components are used unmodified as separate libraries; their obligations apply only to those components.

## Runtime: Python API
| License | Packages |
|---|---|
| MIT | fastapi, pydantic, pydantic-core, pydantic-settings, SQLAlchemy, alembic, Mako, anyio, argon2-cffi(-bindings), annotated-types, typing-inspection, PyYAML, h11, watchfiles |
| BSD-3-Clause / BSD | starlette, uvicorn, click, httptools (MIT), idna, MarkupSafe, python-dotenv, websockets, colorama |
| Apache-2.0 | tzdata |
| Apache-2.0 OR BSD-3-Clause | cryptography (encrypts workspace AI API keys at rest, ADR-021) |
| BSD-3-Clause | pycparser (cffi dependency, via cryptography) |
| PSF-2.0 | typing_extensions |
| MIT-0 | cffi |
| MPL-2.0 (file-level copyleft) | certifi |
| **LGPL-3.0-only** | **psycopg**, **psycopg-binary** |

psycopg is used unmodified through its public API. LGPL-3.0 allows this from Apache-2.0 code. Anyone who ships a container image must keep psycopg replaceable (normal for a pip-installed package) and include its license. psycopg-binary also bundles libpq (PostgreSQL License, permissive) and OpenSSL (Apache-2.0).

## Runtime: web app
| License | Packages |
|---|---|
| MIT | next, react, react-dom, openapi-fetch, styled-jsx, and others (48 total) |
| Apache-2.0 | sharp, @swc/helpers, detect-libc, baseline-browser-mapping |
| ISC | semver, picocolors, lru-cache, yallist, electron-to-chromium |
| BSD-3-Clause | source-map-js |
| 0BSD | tslib |
| CC-BY-4.0 (data) | caniuse-lite: attribution is kept in the package |
| **Apache-2.0 AND LGPL-3.0-or-later** | **@img/sharp-*** platform binaries, which bundle libvips |

sharp's platform binaries dynamically link libvips (LGPL). They are optional, platform-specific Next.js dependencies used unmodified. Container images should keep their license files.

## Development and test only (not shipped)
- Python: pytest, pluggy, iniconfig (MIT); ruff, mypy, mypy_extensions, librt, ast_serialize (MIT); httpx, httpcore (BSD-3-Clause); Pygments (BSD-2-Clause); psutil (BSD-3-Clause); platformdirs (MIT); packaging (Apache-2.0 OR BSD-2-Clause); pathspec (MPL-2.0); fasteners, opentelemetry-api (Apache-2.0); pgserver (Apache-2.0, which bundles PostgreSQL binaries under the PostgreSQL License).
- JavaScript: about 425 packages for ESLint, Vitest, Testing Library, jsdom and TypeScript. They are MIT, Apache-2.0, ISC, BSD-2/3-Clause, BlueOak-1.0.0, MIT-0, CC0-1.0, Python-2.0 (argparse) or MPL-2.0 (axe-core). All are permissive or file-level copyleft and used unmodified.

## Assets
| Asset | Source | License |
|---|---|---|
| Inter, IBM Plex Sans Arabic | Google Fonts through `next/font`, self-hosted at build time | SIL Open Font License 1.1, which allows bundling with software and is not relicensed |
| Falay mark (`apps/web/public/brand/*`, `apps/web/src/app/icon.png`, `apple-icon.png`) | Zorvak Labs original brand artwork | Copyright Zorvak Labs. The files are distributed in the repository under Apache-2.0. Apache-2.0 section 6 grants no trademark rights to the "Falay" and "Zorvak" names and logos. That is part of the standard license, not an added restriction. |
| Design tokens, icons in source | Original project code | Apache-2.0 |

## Container base images
`python:3.12-slim` and `node:20-slim` (Debian-based) contain OS packages under their own licenses, including GPL system components. These are separate programs alongside Falay, not linked into it, and do not affect Falay's license. Anyone redistributing built images is responsible for the base image's notices.
