# System Architecture — Cross-platform Modular Monolith

## Architectural decision
Build a **modular monolith**, not microservices: FastAPI (Python backend), PostgreSQL, Next.js/React TypeScript web client, documented versioned REST/OpenAPI contracts, generated typed frontend client. Docker Compose for self-hosting. Optional AI provider adapters (disabled/local/Ollama/BYOK). All clients call the same backend, so future native iOS/Android and desktop frontends need not reimplement the workload logic.

## Module boundaries (domain ownership)
- `identity`: auth, sessions, roles/permissions
- `organizations`: workspaces, memberships, org config
- `employees`: employee-facing profile, skills/verification, team membership
- `availability`: weekly calendars, time off, overrides
- `tasks`: task lifecycle, requirements, allocation records
- `workload`: deterministic capacity and burden calculations
- `recommendations`: eligibility/ranking, scenarios, approvals
- `ai_intelligence`: optional task parsing and explanations
- `audit`: security and business action records
- `notifications`: future adapters, initially only in-app events if necessary

## Dependency rules
- Business domain code imports neither web framework, ORM model, AI SDK nor HTTP clients.
- Module-owned data is accessed through explicit ports/read models; no direct cross-module mutations or private imports. In a monolith, direct synchronous interface calls are acceptable; avoid unnecessary event buses.
- Module tests run independently with in-memory implementations of ports.
- Every API operation performs authenticated authorization and tenant scoping at service and query levels.
- Shared package holds only stable primitives and contracts, not a grab bag of cross-domain business logic.
- All assignments pass through recommendations/application approval use case; APIs cannot bypass it via direct task PUT.
- DB schema changes through reviewed migrations with reversible plan and production safe defaults.
- API breaking changes use `/api/v2` or deliberate compatibility strategy; generated clients updated with backend.
- Any module edit comes with boundary-aware unit, integration, contract and regression tests.

## Component diagram
```
Web (Next.js)       Future Mobile        Future Desktop
      \                  |                    /
           Typed/versioned REST API (/api/v1)
                        |
   FastAPI auth & permission boundary + application modules
         |          |           |          |
      Tasks     Availability   Workload   Recommendations
                        |                   |
                      Ports         Human approval only
                         \                /
                 PostgreSQL adapters (module data ownership)
                            |
               Optional AI adapter (isolated)
```

## Proposed repository
```
apps/web/                 # browser app, design system, responsive flows
apps/api/                 # application assembly/entrypoint
backend/modules/{identity,organizations,employees,availability,tasks,workload,recommendations,ai_intelligence,audit}/
backend/shared/{contracts,infrastructure}/
packages/api-client/      # generated client from OpenAPI
packages/design-tokens/   # cross-platform semantic tokens
migrations/
tests/{unit,integration,contracts,e2e}/
docs/{product,design,architecture,engineering}/
```

Each module follows `domain/` (pure rules), `application/` (use cases), `ports/` (interfaces), `infrastructure/` (adapters/repositories), `api/` (routes and schemas), `tests/`.

## Deployment & platform expansion
Single self-hosted deployment (web, API, DB); secure reverse proxy documented, TLS required for remote use, persistent DB backups, no hardcoded default credentials. Future mobile/desktop apps use API authentication fit for public clients, not shared secrets embedded into apps. Expose feature-compatible APIs; no UI-specific business computations.

## Data security
Workspace isolation, RBAC, hashed credentials and secure sessions, CSRF protection for cookie-based flows, audit access restrictions, secret rotation, least-privilege API keys, retention controls. Avoid sending sensitive employee records to LLM by default; opt-in, redact where possible, show disclosure. Support security policy and vulnerability reporting.

## Observability
Structured error logs without PII, correlation IDs, health checks, safe metrics. Never log API keys, message bodies or raw private employee details.

## Non-goals
Distributed microservices, live employee monitoring, automated HR scoring, external integrations in MVP, complex forecasting algorithm without verified data.
