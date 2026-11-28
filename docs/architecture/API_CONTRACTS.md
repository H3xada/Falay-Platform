# API-First Contract Outline (v1)

All routes prefixed `/api/v1`. JSON over HTTPS; OpenAPI spec automatically generated; typed client built from published OpenAPI schema. All write requests validate org membership, role and entity ownership. Contracts below are desired MVP interface, not a running service.

| Method / route | Role | Purpose |
|---|---|---|
| POST /auth/login | public | create secure authenticated session |
| GET /me | member | account and workspace memberships |
| POST /organizations | authenticated | create organization |
| GET /organizations/{org_id} | member | workspace details |
| POST /organizations/{org_id}/invites | admin | invite member |
| GET /organizations/{org_id}/teams | member | list visible teams |
| GET /organizations/{org_id}/members | admin/manager scoped | visible member list |
| PATCH /organizations/{org_id}/members/{id} | authorized | edit permitted profile/schedule fields |
| GET /organizations/{org_id}/skills | member | skill directory |
| POST /organizations/{org_id}/tasks | manager | create task |
| GET /organizations/{org_id}/tasks | member scoped | list/search/filter |
| PATCH /organizations/{org_id}/tasks/{id} | authorized | editable task fields/status; optimistic version |
| GET /organizations/{org_id}/capacity?week=YYYY-MM-DD&team_id= | manager scoped | weekly capacity summary |
| GET /organizations/{org_id}/my-work | employee | own tasks/estimated hours |
| POST /organizations/{org_id}/tasks/{id}/estimate-feedback | employee owner | propose correction/blocker |
| POST /organizations/{org_id}/tasks/{id}/recommendations | manager | calculate ranked candidates; **read-like operation, no assignment** |
| POST /organizations/{org_id}/recommendations/{id}/decisions | manager | approve/decline with idempotency and current revalidation |
| GET /organizations/{org_id}/audit | admin | audit view |
| POST /organizations/{org_id}/ai/parse-task | authorized when enabled | draft structured fields; no writes |

## Example recommendation response (illustrative)
```json
{
  "recommendation_id": "uuid",
  "task_id": "uuid",
  "task_version": 3,
  "algorithm_version": "rules-v1",
  "week_start": "2026-11-30",
  "status": "candidates_found",
  "candidates": [{
    "membership_id": "uuid",
    "eligible": true,
    "available_hours": 8,
    "required_hours": 6,
    "projected_utilization_percent": 94.3,
    "reasons": ["Verified required skills", "Enough task capacity in selected week"],
    "cautions": []
  }],
  "missing_inputs": [],
  "expires_at": "2026-11-28T12:15:00Z"
}
```
Values shown are fictional demonstration values; implementation calculates actual numbers.

## Error contract
`{ "error": { "code": "STALE_RECOMMENDATION", "message": "Task or capacity changed; refresh recommendations", "details": {} } }` with appropriate status (400 validation, 401 unauthenticated, 403 forbidden, 404 not found even cross-tenant, 409 version conflict, 429 rate limited, 503 AI unavailable).

## Safeguards
- `recommendations` has zero write side effects to assignments.
- `decisions` revalidates all eligibility and active version under transaction; requires idempotency key and explicit actor.
- Never put raw secrets or sensitive free-text employee notes in AI responses/logs.
- Plan authentication for future mobile/desktop public clients; do not embed privileged backend keys.
- Add contract/snapshot tests to CI and migration notice for breaking changes.
