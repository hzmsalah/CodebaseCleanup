> [{{PROJECT_NAME}} specification](../../SPEC.md) · Section 6. Section numbers are global; the index maps each one to its file.

## 6. API Contract

**Security baseline [DECISION] (D-29):** routes are deny-by-default. Public routes opt out explicitly, and explicitly anonymous endpoints ignore incidental credentials rather than authenticating a principal. Every other mutation needs authentication, and one shared mutation-verb predicate (`POST`, `PUT`, `PATCH`, `DELETE`) governs request-body limits, structured audit logs and CORS so no verb is missed. Mutation routes get rate limits, request-body limits and structured audit logs, and failed authentication is throttled per client.

**Conventions [DECISION]:** <!-- TEMPLATE: base path (e.g. `/api/v1`), JSON casing, enums as strings, timestamps in ISO-8601 UTC (formatted to the user's time zone only in the UI). -->

### 6.1 Routes
<!-- TEMPLATE: one row per route. A pull request that adds a route updates this table (CQ-12). -->

| Method & Route | Auth | Purpose | Success | Failure Responses |
|---|---|---|---|---|
| | | | | |

### 6.2 Access Model **[DECISION]**
<!-- TEMPLATE: each role, how it authenticates, what it can do, where credentials are kept, lockout rules. -->

### 6.3 Error Message Contract **[DECISION]**
The API never sends user-facing prose. Validation and domain errors return `ValidationProblemDetails` with stable, machine-readable codes; the frontend translates every code into the active language. Every code lives in one shared file used by the backend, the frontend and their tests.

| Code | Meaning |
|---|---|
| | |
