# Testing, Privacy and Security Acceptance

## Required test layers
- Unit: capacity math, skill gates, workload recommendation ordering, task lifecycle, validation.
- Module contract: verify no imports from private internals; adapters mocked.
- API/integration: org ID boundaries, permissions, optimistic concurrency, migrations, idempotency, error response contracts.
- End-to-end: invite -> task -> recommendation -> human approval -> employee view -> audit record.
- UX: loading/errors/empty/no candidate; responsive desktop and mobile; keyboard-only; labels/contrast; RTL readiness.
- Reliability: AI disabled, timeout, invalid AI output, database transient failure with explicit non-duplication.

## Security baselines
- Protect CSRF/XSS, session cookies, brute force attempts; secure password storage and rotation.
- Validate input; server-side RBAC and tenant isolation for every route and read model.
- Secrets in env/secret store, never in Git or docs; no hardcoded demo credentials in production.
- Audit sensitive changes while redacting PII; allow restricted admin viewing.
- External AI opt-in with explicit data disclosure and minimal prompt payload; do not send employee data unnecessarily.
- Data deletion/export principles, retention, encrypted transport and backup/restore docs.

## UX quality gates
- Compare to unique Falay design tokens, NOT copied third-party UI.
- Week selection changes summaries correctly; charts also show exact textual values.
- Manager vs employee interface correctly differs.
- Selected recommendation cannot be confused with a completed assignment.
- UI remains comprehensible with no AI configured.
