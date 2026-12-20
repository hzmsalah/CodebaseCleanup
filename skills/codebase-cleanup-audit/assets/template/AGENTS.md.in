# AGENTS.md — {{PROJECT_NAME}}

**Read `SPEC.md` first and follow it.** It is the index of the normative specification: Section 0 and a reading map that tells you which files in `docs/spec/` your task needs. Section numbers are global (Section 7.4 is in `docs/spec/07-domain.md`). If this file and the specification disagree, the specification wins.

## What this repo is
<!-- TEMPLATE: one line on the product, then one line per top-level folder and its stack, e.g.
- `backend/`: ASP.NET Core on .NET 10 with EF Core and SQL Server
- `frontend/`: Next.js App Router, React, TypeScript and Tailwind, server-rendered for SEO -->

## How to work
- Talk to the person in the language and at the depth their personal agent settings file asks for (a `team-profile` block, set up via `/team-profile`). Everything you write into the repository is in English: code, comments, commit messages and PR descriptions.
- Do **one phase** from Section 11.2 per branch and pull request, in order. Large phases are split into parts; each part is one task on the phase's branch.
- A phase starts only after its detailed spec has landed (Section 0). Build nothing from Section 13 before that.
- Follow the working rules in Section 11.3. In particular:
  - nothing may download at build or test time;
  - Docker or a test database may be missing: report `BLOCKED`, never fake tests;
  - never run anything against a live database, host or account (Section 11.1);
  - do not edit `SPEC.md` or `docs/spec/` unless the task prompt names the edit; propose other spec changes in the PR instead.
- In every PR description, list each gate command below with its real result: pass, fail, or not run and why.
- The development server listens on `127.0.0.1` only, unless a task says otherwise (Section 5.2, D-26).
<!-- TEMPLATE: keep the next item if the frontend is Next.js; remove it otherwise. -->
- `next dev` writes a block between `<!-- BEGIN:nextjs-agent-rules -->` and `<!-- END:nextjs-agent-rules -->` into
  this file. Commit it as it is: deleting it only brings it back as an uncommitted change on the next run. It points
  to the docs for the installed Next.js version, which may differ from what you know; read them before using an API.

## Fast loop (Section 11.3)
While working, run only what your change touches. Run the full gate below once before you report, and again only if you
change code after that. Never skip, weaken or delete a test to get through the fast loop.
```bash
# TEMPLATE: the narrow commands, e.g.
# dotnet build backend/<Solution>.sln --no-restore
# dotnet test backend/<Solution>.sln --no-build --filter "FullyQualifiedName~<ClassName>"
# npm --prefix frontend exec vitest run <path-or-name>
# npm --prefix frontend run typecheck
```
Add the integration tests when you touch persistence, the API pipeline or background workers. Mutation testing
(`mutation.yml`) is separate and slower.

## Skills
How-to guides live in `.agents/skills/` (listed in Section 11.4). Use them; they never override the specification. Always finish a task with the `phase-pr` skill.

## Setup (environment setup script; internet is available here)
```bash
# TEMPLATE: the restore commands, e.g.
# dotnet restore backend/<Solution>.sln
# dotnet tool restore
# npm ci --prefix frontend
```

## Verification gate (Section 11.1)
`node scripts/gate.mjs` runs these in order and stops at the first failure; keep its list the same as this one.
```bash
node scripts/verify-spec-refs.mjs             # spec index, section references and links
node scripts/check-line-length.mjs            # 120 characters in tracked source files
node scripts/check-secrets.mjs                # no secrets, .env files, keys or databases in the repo
node --test tests/tooling/*.test.mjs          # the gate's own scripts and tool settings (D-24)
# TEMPLATE: the project's gate commands, in order, e.g.
# docker info                                 # precheck: decides whether the Docker steps can run here
# dotnet build backend/<Solution>.sln         # 0 warnings
# dotnet format backend/<Solution>.sln --verify-no-changes --no-restore
# dotnet test backend/<Solution>.sln --filter "Category!=Integration"
# dotnet test backend/<Solution>.sln --filter "Category=Integration"   # needs Docker
# npm --prefix frontend run typecheck
# npm --prefix frontend run lint
# npm --prefix frontend test
# npm --prefix frontend run build             # must succeed with no API running
# docker compose up --build -d                # needs Docker
# node scripts/audit-check.mjs npm frontend   # dependency audit, production then full tree (Section 11.3)
```
CI (`.github/workflows/ci.yml`) grows each phase until it runs the full gate (Section 11.3). A phase is done only when every CI job that exists by then is green. For steps not built yet, write `n/a (Phase N)`.

**While CI is off (Section 11.3, D-19)**, the full local gate above stands for CI: run every step, including Compose and the end-to-end job, and report each real result. Use your own Compose project name and ports. Report CI-only jobs such as `security` as `n/a (CI off)`.
