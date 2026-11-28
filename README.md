<p align="center"><img src="apps/web/src/app/icon.png" width="96" alt="Falay mark"></p>

# Falay — Workload Intelligence

**Work. Beautifully balanced.** An open-source, self-hostable **AI-powered Workload Intelligence Platform** by **Zorvak Labs**. Falay (فلي) is inspired by the Emirati *aflaj* — channels that distribute water fairly; the flowing F stands for the balanced distribution of work.

**Status: M0 and M1-01–03 are implemented (authentication, people/availability, tasks/effort). M1-04a/b deliver a read-only weekly workload API and bilingual (English/Arabic) workload page; remaining effort, contracted hours and commitments are still pending. M1-05a adds optional AI task analysis with any model API (proposals only); persisted proposal review, optimization, approval and the full bilingual MVP are not yet delivered.**

## Local development

Prerequisites: Python 3.12, [uv](https://docs.astral.sh/uv/) ≥ 0.4, Node.js ≥ 20.9, pnpm 10 (`corepack enable`). Docker is optional (only for the Compose stack).

```bash
cp .env.example .env          # adjust values; never commit .env
uv sync                       # Python deps into .venv
pnpm install                  # web deps
```

Start a database. Without Docker, an embedded PostgreSQL works (applies migrations and prints the URL to use; stop it with Ctrl+C):

```bash
uv run python scripts/dev_postgres.py
```

Run the API with that URL set as `ZORVAK_DATABASE_URL` (http://127.0.0.1:8000/api/v1/health, docs at `/api/v1/docs`):

```bash
uv run uvicorn zorvak_api.main:app --reload --host 127.0.0.1 --port 8000
```

With your own PostgreSQL instead, set `ZORVAK_DATABASE_URL` and run `uv run alembic upgrade head` first.

Run the web app (http://localhost:3000):

```bash
pnpm dev:web
```

Checks:

```bash
uv run pytest                 # backend unit/contract/smoke tests
uv run ruff check . && uv run mypy
pnpm lint && pnpm typecheck && pnpm test && pnpm build
```

Full stack with Docker Compose (PostgreSQL + API + web; requires `.env`):

```bash
docker compose up --build
```

## AI task analysis (optional, any provider)

AI is off by default. **Each workspace admin can set it up in the app: Settings → AI assistant.** Pick a service (OpenAI, Anthropic, Google Gemini, Mistral, Groq, DeepSeek, OpenRouter, Ollama, LM Studio, or any other OpenAI-compatible server), enter the model name and API key, press **Test connection**, then **Save**. Keys are stored encrypted and are never shown again.

For saved keys the server needs `ZORVAK_SECRET_KEY` in production (any long random value; keep it stable). AI services on private or local addresses (for example Ollama on the same server) are refused in production unless you set `ZORVAK_AI_ALLOW_PRIVATE_NETWORK=true`.

Optionally, the person running the server can also set a server-wide default that workspaces can choose ("This server's AI"). Set these in `.env` (or the Compose environment) and restart the API:

```bash
ZORVAK_AI_PROVIDER=openai_compatible     # or: anthropic
ZORVAK_AI_BASE_URL=https://api.openai.com/v1
ZORVAK_AI_API_KEY=...                    # leave empty for local servers such as Ollama
ZORVAK_AI_MODEL=your-model-name
```

`openai_compatible` works with any server that speaks the Chat Completions API, for example OpenAI, Google Gemini (`https://generativelanguage.googleapis.com/v1beta/openai`), Mistral, Groq, DeepSeek, OpenRouter, or a model running on your own machine with Ollama (`http://localhost:11434/v1`), LM Studio or vLLM. `anthropic` uses the Anthropic Messages API (`ZORVAK_AI_BASE_URL` optional).

**Privacy:** when enabled, the task title, description and your workspace's skill names are sent to the provider you configure, under that provider's terms. No names, schedules, leave or workload of people are sent. A local model keeps everything on your own server. Suggestions are never applied automatically.

To measure how well a model does on fictional Arabic and English tasks:

```bash
uv run python scripts/evaluate_ai.py                      # uses ZORVAK_AI_* from .env
uv run python scripts/evaluate_ai.py --provider openai_compatible --base-url http://localhost:11434/v1 --model llama3.2
```

## Repository layout

```
apps/api/zorvak_api/   FastAPI assembly (routers, middleware, settings)
apps/web/              Next.js + TypeScript web client
backend/modules/       domain modules (domain/application/ports/infrastructure/api)
backend/shared/        stable primitives shared by modules
packages/              generated API client, design tokens
deploy/                Dockerfiles
tests/                 cross-cutting smoke/contract/integration tests
docs/                  product, design, architecture, engineering
```

One fully free/open-source, self-hostable product. No paid edition, feature gates, or mandatory paid AI. Target initial teams: roughly 5–30 people. Build the responsive web MVP first; prepare APIs and boundaries for eventual mobile (iOS/Android) and desktop clients. The interface takes inspiration from Microsoft Teams' organized collaboration/workspace navigation and Apple's Human Interface Guidelines' clarity, restraint and accessibility. Do not clone trade dress or use their assets.

## Documentation
- `docs/product/PRODUCT_VISION.md` — corrected master intent and long-term product map
- `docs/architecture/AI_ARCHITECTURE.md` — provider-neutral AI, validation and optimization contracts
- `docs/engineering/VISION_ALIGNMENT_REVIEW.md` — source-backed gaps and additive changes
- `docs/design/brand/falay-brand-reference-v1.png` — brand reference (identity, palette, typography)
1. `docs/product/PRODUCT_REQUIREMENTS.md` — vision, roles, workflows, success measures
2. `docs/product/MVP_SPECIFICATION.md` — precise MVP feature scope and acceptance criteria
3. `docs/design/UI_UX_DESIGN_SYSTEM.md` — visual direction, tokens, responsiveness, UX
4. `docs/architecture/ARCHITECTURE.md` — modular structure, future platforms
5. `docs/architecture/DATABASE_SCHEMA.md` and `docs/architecture/API_CONTRACTS.md`
6. `docs/engineering/RECOMMENDATION_ENGINE.md` — hybrid intelligence, feasibility and sustainability objectives
7. `docs/engineering/IMPLEMENTATION_PLAN.md` — executable delivery sequence

Implementation status is described above and in CHANGELOG.md. Examples, mockups and sample people are **fictional demonstration data**, not employee-performance findings. The revised MVP release gate includes actual AI-enabled flows, human approval, basic feedback, Arabic/English and light/dark—not just task CRUD.

## Product invariants
- Human approves every assignment/reassignment. The engine only recommends.
- Skills are user-entered or manager-verified; never asserted from passive surveillance.
- Capacity is scheduled effort relative to available task hours, NOT an individual productivity or performance score.
- AI meaningfully contributes structured task/context/effort analysis to validated optimization. Deterministic calculations and human approval enforce constraints. When AI is unavailable, the app must clearly label its reduced deterministic fallback.
- Transparent explanations, tenant isolation, auditability, employee estimate feedback.
- Required MVP: responsive, accessible Arabic RTL/English LTR and light/dark UI; reusable server API for future clients.

## License
Falay is free and open-source software licensed under the [Apache License 2.0](LICENSE). Copyright 2026 Zorvak Labs; see [NOTICE](NOTICE). The third-party dependency and asset license audit is in [docs/legal/THIRD_PARTY_LICENSES.md](docs/legal/THIRD_PARTY_LICENSES.md). Contributions are accepted under the same license (Apache-2.0, section 5).
