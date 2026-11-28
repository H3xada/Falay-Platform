# Security policy

Zorvak Workload Intelligence handles sensitive employee data (schedules, leave, skills).
Please report vulnerabilities privately rather than in public issues.

## Reporting

Use the repository host's private vulnerability reporting (for GitHub: *Security → Report a
vulnerability*). Include affected version/commit, reproduction steps and impact. A maintainer
contact address must be added here before the first public release.

## Secure defaults in this codebase

- Optional AI is **disabled** by default; no employee data is sent to any model unless an
  administrator explicitly enables a provider.
- In `ZORVAK_ENV=production` the API refuses to start with wildcard or non-HTTPS CORS origins or
  without a database URL, and hides interactive API docs (the OpenAPI JSON stays available).
- API responses carry `nosniff`, `X-Frame-Options: DENY`, `no-referrer`, `no-store` and a
  deny-all Content-Security-Policy; the web app sends equivalent headers.
- Errors use a fixed envelope and never return stack traces or internal messages.
- Every tenant-owned table carries `organization_id`; repositories require a `TenantScope`, and
  composite foreign keys stop cross-workspace references at the database level.
- No credentials are baked into Docker images or Compose; `.env` is git-ignored.
- Never put secrets, personal data or real employee records in issues, logs or documentation.
