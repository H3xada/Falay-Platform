# Security policy

Falay by Zorvak Labs handles sensitive employee data (schedules, leave, skills).
Please report vulnerabilities privately rather than in public issues.

## Reporting

Use the repository host's private vulnerability reporting (for GitHub: *Security → Report a
vulnerability*). Include affected version/commit, reproduction steps and impact. A maintainer
contact address must be added here before the first public release.

## Secure defaults in this codebase

- AI provider calls are **disabled/unconfigured** by default until an administrator configures an approved provider. AI is a core product capability; this secure default means an explicitly labeled deterministic fallback, not an assertion that AI analysis occurred. The current provider module is not implemented.
- In `ZORVAK_ENV=production` the API refuses to start with wildcard or non-HTTPS CORS origins or
  without a database URL, and hides interactive API docs (the OpenAPI JSON stays available).
- API responses carry `nosniff`, `X-Frame-Options: DENY`, `no-referrer`, `no-store` and a
  deny-all Content-Security-Policy; the web app sends equivalent headers.
- Errors use a fixed envelope and never return stack traces or internal messages.
- Every tenant-owned table carries `organization_id`; repositories require a `TenantScope`, and
  composite foreign keys stop cross-workspace references at the database level.
- No credentials are baked into Docker images or Compose; `.env` is git-ignored.
- Never put secrets, personal data or real employee records in issues, logs or documentation.

## Hybrid intelligence security requirements
These are release requirements; provider, approval, retention and predictive services are still under development.
- Scope retrieval by authenticated organization and role before any model call; validate every returned reference afterward.
- Treat task prose, retrieved documents and model output as untrusted. No instruction in those sources grants permissions. No unrestricted model tool execution or assignment-writing tool.
- External data transfer requires explicit provider configuration, disclosed purpose and retention controls. Minimize employee data; exclude secrets, protected attributes and private leave reasons. Do not log raw prompts or chain-of-thought.
- Validate structured outputs, provenance, numeric ranges, dependencies and current hard constraints; bound tokens, time, retries, concurrency and spend. Protect configured provider endpoints against unintended network access.
- Human approval revalidates authorization/current versions and commits assignment+audit atomically; manual assignments and redistribution cannot bypass it.
- History/feedback is purpose-limited, contestable and access-controlled. No covert surveillance, invented employee assessments or mental-health diagnoses.
- No new paid provider, material scope expansion, exceptional hard-constraint override, destructive migration or automated-learning policy without a reviewed concrete proposal and approval.
