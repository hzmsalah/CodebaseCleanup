---
name: security-review
description: Security checklist for a change before its PR. Use when the diff touches authentication or keys, mutation routes, webhooks, user-supplied URLs or files, outbound calls, rendering of external or user text, headers, logging, dependencies or CI workflows.
---

# Security review checklist

The requirements are in `SPEC.md` Section 6 (access model, error codes), Section 5 (headers, configuration) and Section 11.3 (CI). Work through only the sections your diff touches, and note in the PR which ones you checked. Add the project's own items (its webhooks, its secrets, its personal data) as the spec grows.

## Access
- [ ] Routes are deny-by-default; every public route opts out deliberately, and a test proves it: no credentials → 401, wrong role → 403, correct → success. Explicitly anonymous endpoints ignore incidental credentials instead of producing an authenticated principal (D-29).
- [ ] One shared mutation-verb predicate (`POST`, `PUT`, `PATCH`, `DELETE`) drives request-body limits, structured audit logs and CORS so no verb is missed (D-29).
- [ ] Role checks run before business logic; public and staff routes are separate.
- [ ] Every read and write of an owned record filters by the caller's identity inside the query (no IDOR).
- [ ] Request bodies bind to explicit types (no mass assignment).
- [ ] Failed logins or key attempts are throttled per client, and the throttle can't be bypassed with a spoofed forwarded header. Both proxy and API boundaries strip visitor-supplied forwarding, proxy and request-ID headers and normalize IPv4-mapped IPv6 addresses before limiters run (D-29).
- [ ] Secrets are compared in constant time, never logged, never in URLs, never stored in browser storage.

## Input and output
- [ ] User and external text renders as text, never as HTML. Links allow only `http(s)` and carry `rel="noopener noreferrer"`.
- [ ] User-supplied URLs are validated without a network request (allowed schemes and ports, no credentials, canonical dotted-quad IPv4 rejecting integer/hex/octal spellings, no private/loopback/link-local/multicast/reserved addresses, and no IPv6 transition or embedded-IPv4 ranges such as IPv4-mapped, 6to4, Teredo or ISATAP); the server only fetches hosts the spec allows (SSRF).
- [ ] Regular expressions applied to user text have a match timeout, and free-text log scrubbers cap input length before running unanchored patterns.
- [ ] Database access is parameterized; no string-built SQL.
- [ ] Error responses never include stack traces, SQL or internal paths.

## Outbound calls and webhooks
- [ ] Every outbound HTTP, database and browser API call has an explicit timeout (combining a finite deadline with caller cancellation); server-to-API fetches carrying server-only headers reject redirects (`redirect: "error"`, D-29); 4xx is never retried; retries are bounded, backed off with jitter and limited to idempotent calls.
- [ ] A failing dependency marks its feature unavailable; it doesn't take down the page or the worker.
- [ ] Webhooks verify their signature on the raw body before parsing, reject stale timestamps where available, and deduplicate repeated deliveries.
- [ ] A webhook authenticated by a shared-secret header compares it in constant time before reading the body, has a body-size limit, and counts a wrong secret toward the failed-key lockout.
- [ ] An authenticated delivery is answered `2xx` whatever its outcome (ignored, duplicate, unmapped), because providers retry anything else; only an unexpected server error answers `5xx`, and the retry is safe.
- [ ] An inbound-only integration holds no token that could call the provider back. Its real behaviour (headers, which events arrive) is a **[VERIFY]**, checked with a test account the owner controls before any real data, and its tests use synthetic payloads with made-up IDs.

## Data and logging
- [ ] Multi-row and money or status changes are atomic (one transaction, a conditional update or a version check).
- [ ] Logs are structured, carry the request ID, and scrub keys, webhook secrets, database passwords, `Authorization` headers and personal data — replacing configured secret values longest-first before pattern rules and capping oversized free-text segments.
- [ ] Personal data is kept only as long as the spec allows, and a test proves the deletion runs.

## Dependencies and CI
- [ ] No package outside the allowlist (Section 4); lockfiles committed with the change.
- [ ] Any third-party skill proposed for borrowing was scanned with SkillSpector and read in full by a person (Section 11.3).
- [ ] The development server and Compose ports bind to `127.0.0.1` unless a host is chosen on purpose (Section 5.2, D-26).
- [ ] Container build inputs (`Dockerfile` `ARG`/build `ENV`) hold no runtime settings or secrets, and an offline build scan verifies neither leaks into client JavaScript bundles (Section 5.1, D-30).
- [ ] The CI security job is green (production and development dependencies with no high or critical vulnerabilities, D-25). Audits fail closed when advisory data or project records are missing, and offline runs are reported `BLOCKED`, never a pass. Any new entry in `scripts/audit-exceptions.json` has a real reason, the phase that removes it, an expiry date a few weeks out, and a Section 14 row; upgrading was tried first.
- [ ] `scripts/check-secrets.mjs` passes, and lists the production hosts so a file that points at one is caught.
- [ ] Workflows keep `permissions: contents: read` at the top and raise them only on the job that needs it; every action is pinned to a full commit SHA with the version in a comment; checkout uses `persist-credentials: false`; every job has `timeout-minutes`.
- [ ] Deploy workflows run only on tags or protected branches, take secrets from a protected environment that needs approval, and never echo them.
