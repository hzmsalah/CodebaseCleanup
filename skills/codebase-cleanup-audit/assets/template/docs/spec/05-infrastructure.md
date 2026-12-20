> [{{PROJECT_NAME}} specification](../../SPEC.md) · Section 5. Section numbers are global; the index maps each one to its file.

## 5. Docker & Infrastructure Standards

### Single-Command Portable Setup
Cloning the repository, copying `.env.example` to `.env`, and running:
```bash
docker compose up --build
```
must start every service cleanly with seed data.
<!-- TEMPLATE: the URLs and ports, and the host requirements (CPU architecture, RAM). -->

### `.env.example` Template
```env
# TEMPLATE: every variable, grouped and commented. Secrets are placeholders that production refuses.
```

### How the Services Connect **[DECISION]**
- **Health routes (every project):** `/healthz/live` (the process answers; no dependencies), `/healthz/ready` (the database answers and no migration is pending) and, if the product has a freshness promise, a domain route such as `/healthz/market` (fails when data is stale for longer than promised). They are anonymous, outside the versioned API, rate-limited, return empty bodies and reveal no data. Compose and the uptime monitor use them.
- **The visitor's address (every project) [DECISION] (D-29):** behind a reverse proxy on the same server, trust forwarded headers only from the proxy's known address. Behind a serverless frontend whose addresses change (Vercel and similar), the frontend sends the visitor's address with a shared secret, and the API trusts that address only when the secret matches, compared in constant time. The frontend takes the address only from its platform, never from a header the visitor can set. Once the trusted address is stamped, both the frontend proxy boundary and the API middleware strip visitor-supplied forwarding, proxy and request-ID headers and normalize IPv4-mapped IPv6 addresses before rate limiters or lockouts run. Rate limits, lockouts and audits depend on getting this right.
<!-- TEMPLATE: how the frontend reaches the API, which proxy headers are trusted and from where, security headers and the CSP with its reasoning (with `worker-src 'self'` and `manifest-src 'self'` if the product is installable, Section 13), the services in Compose and their health checks. -->

### 5.1 Configuration Reference
Every setting in one place. The section in the last column defines what the setting does; this table only lists it. A pull request that adds or changes a setting updates this table (Section 11.5, CQ-12).

**Runtime settings stay out of image builds [DECISION] (D-30):** container builds (`Dockerfile` `ARG` and build-stage `ENV`) accept only compile-time public values, never runtime settings (cache lifetimes, noindex flags, internal URLs) or secrets. Runtime settings enter at container start, and an automated build test proves that neither image build inputs nor built browser JavaScript bundles contain runtime settings or server secrets.

**Environment variables**

| Name | Default | Used by | Effect | Section |
|---|---|---|---|---|
| | | | | |

**Application settings**

| Setting | Default | Effect | Section |
|---|---|---|---|
| | | | |

**Fixed in code** (change them by editing the code and this table together)

| Value | Where | Section |
|---|---|---|
| | | |

### 5.2 Environments & Data Modes
What runs, and what is allowed, in each environment.

| | Development | Testing | Production |
|---|---|---|---|
| Used for | Local work | Automated tests | The live site |
| Data | | | |
| Background workers | | | |
| External calls | | Never | |
| Placeholder secrets | Allowed | Allowed | Refused at startup |
| Indexed by search engines | No | — | |

**Development listens on loopback [DECISION] (D-26):** the development server and every local service bind to
`127.0.0.1` by default, and Compose publishes ports as `127.0.0.1:<host>:<container>`, so a local admin sign-in or
an unauthenticated database is never reachable from the café or office network. Frameworks often listen on every
interface by default (for Next.js, the `dev` script passes `--hostname 127.0.0.1`). Another host, for testing on a
phone, is chosen on purpose with a flag, and a tooling test proves the default (Section 11.3, D-24).
