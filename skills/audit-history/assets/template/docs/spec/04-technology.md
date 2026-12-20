> [{{PROJECT_NAME}} specification](../../SPEC.md) · Section 4. Section numbers are global; the index maps each one to its file.

## 4. Technology, Versions & Dependency Allowlist

Anything not listed here requires an explicit edit to this section before it is added. **[DECISION]**

### 4.1 Verified Reference Versions
<!-- TEMPLATE: check every row against current stable releases at planning time, and record the month in Section 0. The rows below are a replaceable example stack; replace them with your project's stack. -->

| Component | Version / Image | Notes |
|---|---|---|
| Next.js | | App Router, Server Components, `output: "standalone"` |
| React / React DOM | | The version Next.js pins |
| Tailwind CSS | | CSS-first configuration in `globals.css` (Section 9.1) |
| Vitest | | `vitest run` for CI and agents |
| Node.js | | Frontend build and runtime |
| .NET / ASP.NET Core | | LTS |
| EF Core | | Matches the .NET line |
| SQL Server | | Same image in Compose and Testcontainers |

### 4.2 Backend Allowlist
<!-- TEMPLATE: every backend package, and what is explicitly prohibited. -->
- …
- Production code takes time from an injected clock, never the system clock directly, so tests can control time.
- **Recommended test tools [DECISION]:** a property-based testing library (for example `FsCheck.Xunit` for .NET) and a mutation tester pinned as a local tool (for example `dotnet-stryker`). **[VERIFY]** that each pinned version supports the project's runtime before relying on it (Section 11.3).

### 4.3 Frontend Allowlist
<!-- TEMPLATE: every frontend package, fonts (committed locally, so builds work offline), icons, HTTP client, test libraries. Recommended for tests: `fast-check` (property-based tests) and `@stryker-mutator/core` with the runner for your test framework (mutation testing, Section 11.3); axe-core (automated accessibility checks in component tests) and, for a CI-only end-to-end job, Playwright. -->
- …
