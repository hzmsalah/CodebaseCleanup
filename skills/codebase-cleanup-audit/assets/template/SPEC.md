# {{PROJECT_NAME}} Specification

This file is the index of the {{PROJECT_NAME}} specification. Sections 1–16 live in `docs/spec/`, one file per section, and section numbers are global: "Section 7.4" always means the `7.4` heading in `docs/spec/07-domain.md`. Read Section 0 below, then use the reading map to open only the files your task needs. Anywhere else in the repository, "`SPEC.md` Section N" means Section N of this specification.

## 0. Document Status & How To Use This Document

- **What this is:** the governing implementation, architecture and quality specification, written for both human developers and coding agents. The repository-root `AGENTS.md` points agents here; the specification wins wherever the two differ. Agent working rules are in Section 11.3.
- **How it was written (existing projects only):** <!-- TEMPLATE: "Written from the code on <date> (branch `spec/initial`, base commit `<sha>`). Where the code and the intent disagree, the question is in Section 15 and the code was not changed." Delete this bullet for a new project. -->
- **What is normative:** Sections 1–10 give the required architecture, rules and quality bar. Section 11 (workflow and phase order) is execution guidance and may be reshaped as long as every verification gate holds. Section 11.5 (code readability) is normative.
- **What is reference:** the traceability table in Section 2 defines the non-negotiable functional scope. Sections 2.1–2.4 (requirements and use cases), 3.1 (request and data flow), 7.9 (database schema), the Glossary in Section 1, 5.1–5.2 (configuration and environments), 14 (decisions), 15 (risks and open questions) and 16 (operations) describe the project for review, planning and onboarding. They add no rules: each row points to the section that defines it, and that section wins.
- **Background, not normative:** dated notes and records kept for history (for example `docs/history/` or a verification log) explain why things are the way they are. Each starts with the line "History, not specification". Where one differs from this specification, the specification wins. <!-- TEMPLATE: name the files, or delete this bullet if there are none. -->
- **Generated reference:** files generated from the code (for example a route list) are never edited by hand; a gate step regenerates or checks them. <!-- TEMPLATE: name them, or delete this bullet. -->
- **Language [DECISION] (D-09):** the specification, agent files, code, comments, commit messages and pull requests are in English. People may prompt their planning and coding agents in any language they prefer; replies follow each person's own settings (`CLAUDE.md`, "Working with people"). The brief may be in any language. Guides written for the owner or client stay in their language. <!-- TEMPLATE: name those guides, e.g. `docs/owner-guide.md`. -->
- Items marked **[DECISION]** are deliberate choices made to remove ambiguity. They change only by editing their section first, then the decision log (Section 14).
- Items marked **[FOUND]** (existing projects only) are choices that were already in the code when the specification was written from it. They are the contract until a phase changes them on purpose, and they change the same way as a decision.
- Items marked **[VERIFY]** are claims that must be proven by an automated test or harness before production logic depends on them. <!-- TEMPLATE: list them here as they appear. -->
- This specification supersedes the project brief (`docs/brief.md`). The brief stays as background; this specification is the only normative source.
- **Where the project stands [DECISION]:** <!-- TEMPLATE: e.g. "Planning. Phase 1 starts once this spec is merged." Update it at the end of every phase. --> Before an agent starts any phase, that phase has a detailed spec here (requirements, tests, traceability rows and its own Definition of Done). Roadmap text in Section 13 is direction, not a build instruction.
- Version choices in Section 4 were checked against current stable releases in <!-- TEMPLATE: month and year -->. Library APIs change between major versions, so consult current official documentation and never copy deprecated examples from memory.
- **Editing the specification:** agents never edit `SPEC.md` or `docs/spec/` on their own initiative; they propose the exact edit in their pull request (Section 11.3). Whoever edits keeps section numbers stable, updates the tables below when a file or section is added, and runs `node scripts/verify-spec-refs.mjs` (Section 11.1).

## The specification

| Section | File | What it covers |
|---|---|---|
| 1 | [`docs/spec/01-overview.md`](docs/spec/01-overview.md) | Product overview, defaults, non-goals, Glossary |
| 2 | [`docs/spec/02-requirements.md`](docs/spec/02-requirements.md) | Traceability; functional, non-functional and UI/UX requirements; use cases |
| 3 | [`docs/spec/03-architecture.md`](docs/spec/03-architecture.md) | Repository tree; request and data flow |
| 4 | [`docs/spec/04-technology.md`](docs/spec/04-technology.md) | Versions and the dependency allowlist |
| 5 | [`docs/spec/05-infrastructure.md`](docs/spec/05-infrastructure.md) | Docker, `.env`, networking; configuration reference; environments |
| 6 | [`docs/spec/06-api.md`](docs/spec/06-api.md) | Routes, access model, error codes |
| 7 | [`docs/spec/07-domain.md`](docs/spec/07-domain.md) | Domain model, business rules, formulas, database schema |
| 8 | [`docs/spec/08-backend-testing.md`](docs/spec/08-backend-testing.md) | Backend test rules and required suites |
| 9 | [`docs/spec/09-frontend.md`](docs/spec/09-frontend.md) | Rendering model, design tokens and dark mode, styling rules, language, layout and components, SEO, performance budget |
| 10 | [`docs/spec/10-frontend-testing.md`](docs/spec/10-frontend-testing.md) | Frontend test scenarios |
| 11 | [`docs/spec/11-workflow.md`](docs/spec/11-workflow.md) | Verification gate, phase order, agent working rules, skills, code readability |
| 12 | [`docs/spec/12-definition-of-done.md`](docs/spec/12-definition-of-done.md) | Definition of Done for the first release |
| 13 | [`docs/spec/13-roadmap.md`](docs/spec/13-roadmap.md) | Later phases |
| 14 | [`docs/spec/14-decisions.md`](docs/spec/14-decisions.md) | Decision log |
| 15 | [`docs/spec/15-risks.md`](docs/spec/15-risks.md) | Risks, assumptions and open questions |
| 16 | [`docs/spec/16-runbook.md`](docs/spec/16-runbook.md) | Operations runbook |

## Reading map
Every task reads Section 0 (this file), the Glossary (Section 1) and Section 11 (gate and working rules). Then add the files for the task:
<!-- TEMPLATE: adjust the rows to the project's areas, and add a row per project skill. -->

| If your task touches… | Also read | Skills |
|---|---|---|
| Business rules, formulas or calculations | 7, 3.1, 8 | — |
| An API route, auth or error codes | 6, 3.1, 8 | — |
| The database or a migration | 7.9, 7, 3 | — |
| UI, layout or styling | 9, 2.4, 10, `docs/design/direction.md` | `accessibility` |
| A public page or SEO | 9, 10 | — |
| Docker, configuration or environments | 5, 4 | — |
| Planning a phase or writing its spec | 2, 13, 14, 15 | `phase-pr` |
| Writing a task prompt for a coding agent | 11.2, 2, 3 | `write-task-prompt` |
| Operating the live site | 16, 5.1 | — |
| Finishing any task | 11.1, 11.3, 11.5 | `phase-pr` |
