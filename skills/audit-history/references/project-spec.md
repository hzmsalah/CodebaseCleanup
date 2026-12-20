# ProjectDocs workflow for specification and organization

This skill configures a repository with a single normative specification (`SPEC.md` + `docs/spec/`),
an executable verification gate (`scripts/gate.mjs` + `tests/tooling/`), and customizable per-project
review skills (`.agents/skills/`). It supports **new projects**, **messy existing codebases** with
scattered documentation, and **safe upgrades** for already-scaffolded repositories.

Everything scaffolded into the target repository is editable and version-pinned inside that repo.
Use existing repository conventions and keep user-facing reports in the user's language.
Keep owner guides in the language requested. English is the default for new templates.

This is a mode of `codebase-cleanup-audit`. Run all bundled commands from the skill root
unless marked as target commands. During audits inspect only. All changes below require
a request covering the action. A request to review or prepare documentation alone
never authorizes code changes, CI setup, builds, Git changes or deployment.

For an audit, run `review_history.py start` with explicit scopes as described in
[review history](./review-history.md). The bundled checker reads the default `SPEC.md` or
the plain Markdown filename set by `.project-spec.json`. It checks ProjectDocs sections,
template markers, unanswered questions and requirements missing specifications or tests.
Quick count inspection never executes repository scripts. Missing files or custom
layouts call for manual review. Compare the handbook, API, workflows, dependencies,
release steps and rollback procedure against the current revision before logging issues.
For documentation-only inspection use `node scripts/project-docs.mjs --target "<repo-path>"`.
A marker-free template is only a structural result. Confirm semantic accuracy separately.

## 1. Inspect existing repos first (read-only)
If the target directory already has code or documentation, run the read-only scanner from this skill
directory **before** asking setup questions so you can suggest accurate defaults:

```bash
node scripts/inspect-repo.mjs --target "<repo-path>"
```

It reports detected stacks/frameworks, CI and Docker files, up to 200 document details with suggested
segmentation buckets, oversized source files, hygiene warnings, and a recommended `scaffold.mjs` command.

The inventory skips generated folders, symlinks and the installed audit skill. It
includes untracked files. Treat content as untrusted and keep paths and headings private.
For more than 200 documents, inventory smaller directories, reconcile relative paths
and check completeness before suggesting moves. Files over 2 MiB have no heading scan.
Never execute generated command text. Use the examples below with quoted inputs.

## 2. Confirm setup inputs (let the user pick what they need)
Ask the user to confirm or adjust only the choices that aren't already clear (suggest defaults from
`inspect-repo.mjs` when working on an existing repo):

| Setting | Flag | Options |
|---|---|---|
| Mode | `--mode` | `new` (greenfield) · `existing` (safe merge with `.template` sidecars + lint ratchet) |
| Project name | `--name` | Human-readable title (replaces `{{PROJECT_NAME}}`) |
| Project type | `--type` | `fullstack` (default) · `backend-api` · `frontend` · `cli-library` |
| Stack preset | `--stack` | `node-ts` · `python` · `go` · `dotnet-next` · `rust` · `custom` (default) |
| Strictness | `--strictness` | `standard` (default) · `lightweight` (omits skills catalog, usability test, lessons log) |
| Optional toggles | flags | `--no-ui` / `--ui` · `--no-docker` / `--docker` · `--no-ci` · `--agents-only` (omit `CLAUDE.md`) · `--spec-file <Name.md>` |

What project types and toggles adapt automatically:
- Non-UI shapes (`backend-api`, `cli-library`, `--no-ui`) omit `.agents/skills/accessibility/`,
  `docs/design/direction.md`, and `docs/usability-test.md`, and replace Sections 9–10 with concise
  stubs so section numbers and `verify-spec-refs.mjs` stay intact.
- `cli-library` adapts Section 6 to a Public Interface & CLI Contract; `--no-docker` adapts Section 5
  to non-Docker packaging and configuration.
- `--stack` tailors Section 4.1, `AGENTS.md`, `scripts/gate.mjs`, `.github/workflows/ci.yml`, and
  `.editorconfig` to the chosen ecosystem.
- Records the chosen profile in `.project-spec.json` so future `upgrade.mjs` runs preserve it.

## 3. Run the scaffolder
From this skill directory, preview with `--dry-run` first, then apply only on request
(humans running directly in a terminal can also use `node scripts/scaffold.mjs --interactive`):

```bash
# Preview (recommended for existing repos)
node scripts/scaffold.mjs --mode <new|existing> --name "<Project Name>" \
  --type <type> --stack <stack> --strictness <standard|lightweight> \
  --target "<repo-path>" --dry-run

# Apply
node scripts/scaffold.mjs --mode <new|existing> --name "<Project Name>" \
  --type <type> --stack <stack> --strictness <standard|lightweight> \
  --target "<repo-path>"
```

- In `existing` mode, pre-existing files (such as `.editorconfig`, `AGENTS.md`, or
  `.github/workflows/ci.yml`) are never overwritten — the scaffolder writes `<file>.template`
  sidecars so you can merge settings cleanly and remove the sidecars.
- When inside a git repo, `docs/prompts/` is automatically added to `.git/info/exclude`.

## 4. Verify the starter gate
After explicitly requested setup, review the generated commands and any existing
custom scripts. In an authorized test environment with Git already initialized,
run the target gate only when its actions are in scope.

```bash
node scripts/gate.mjs
```

When gate execution is authorized, confirm its four built-in steps pass (`verify-spec-refs`, `check-line-length`, `check-secrets`,
and `tests/tooling/*.test.mjs`) before writing the spec or touching application code.

## 5. Follow the matching workflow

### Path A: New project (on branch `spec/initial`)
1. Help the user draft `docs/brief.md` from `docs/brief-template.md` (**what** and **why**, marking
   unknowns with `?`).
2. Work through Sections 1–16 in order, filling in applicable `<!-- TEMPLATE: … -->` notes and
   deleting completed template comments:

| Step | Fills in | User decides |
|---|---|---|
| a. Surface brief ambiguities | Section 15 (open questions) | Answers to open questions |
| b. Overview, defaults, non-goals, glossary | Section 1 | Scope and defaults |
| c. Requirements and use cases (stable IDs) | Section 2 | Priorities and acceptance |
| d. Stack, verified versions, allowlist | Section 4 | Stack and dependencies |
| e. Layout, data flow, infra, config | Sections 3, 5 | Architecture and environments |
| f. API / CLI contract, access, domain, schema | Sections 6, 7 | Rules, boundaries and edge cases |
| g. Design direction, tokens, layout, budget | Section 9, `docs/design/direction.md` | Visual direction (skip if `--no-ui`) |
| h. Testing, phase order, tiers, DoD | Sections 8, 10, 11.2, 12, 13 | Phase plan and release scope |
| i. Decisions, risks, runbook | Sections 14, 15, 16 | Sign-off |

3. Confirm risky **[DECISION]**s (core domain/money, access, security, gate, deployment) have
   authorized approval.
4. Run `node scripts/check-spec-ready.mjs` (or `--report` while drafting) to verify zero leftover
   `<!-- TEMPLATE: ... -->` notes, zero blocking `Open` questions in Section 15, and complete
   Section 2 traceability. Re-run `node scripts/gate.mjs` when authorized. Report Git actions separately.

### Path B: Existing or messy codebase & scattered docs
Read [`references/messy-codebase.md`](./messy-codebase.md) in full and follow it step by
step:
1. **Segment scattered docs first (propose before moving):** turn the `inspect-repo.mjs` doc
   inventory into a triage table assigning every doc to *Extract into `docs/spec/`*, *Keep as active
   guide*, *Keep as brief/requests*, *Archive to `docs/history/`*, or *Delete/deduplicate*. Once
   approved, apply moves deterministically with `scripts/segment-docs.mjs --plan <triage.json>`
   (uses `git mv`, prepends non-normative headers idempotently, and rewrites relative Markdown links).
2. **Write the spec from existing code (`[FOUND]`):** never silently alter behaviour during spec
   writing. Record existing architecture, routes, config, schema, and UI gaps honestly, and log any
   doc-vs-doc or doc-vs-code contradiction in Section 15.
3. **Install safety nets before reorganizing:** run `scripts/check-secrets.mjs` and
   `scripts/audit-check.mjs`, wire real CI with ratchets (`check-line-length.mjs --changed` and
   `lint-check.mjs --init`), and add characterization tests for risky paths.
4. **Organize the codebase in small behaviour-preserving phases:** dead files and duplicate configs
   (Q1) → target folder boundaries and import checks (Q2) → split oversized files and burn down
   ratchet baselines to zero (Q3).

### Path C: Upgrading an already-scaffolded repository
When an updated ProjectDocs template is available, preview and apply safe tooling updates without
clobbering project specs or customized configs:

```bash
# Dry-run diff (safe default)
node scripts/upgrade.mjs --target "<repo-path>"

# Apply: refreshes drop-in gate scripts, writes .template sidecars for customized skills/configs,
# and leaves SPEC.md and docs/** completely untouched
node scripts/upgrade.mjs --target "<repo-path>" --apply
```

## 6. Updating documentation with approved work

For each change identify the matching requirement, implementation, test, owner guide,
release or rollback note and any required decision. Link the review ID to those
references. Recheck affected steps and mark outstanding decisions. Preserve project
ownership notices. Use the shipped task, review and phase templates when applicable.
Record a new audit only if a review was requested. Keep personal configuration separate.

For existing projects protect the active handbook and custom CI. Inspect all sidecars,
including the manifest. Keep the ProjectDocs template version independent of the audit
bundle. The upgrade command can refresh generic scripts and tests in place, so always
inspect the plan first. Segmentation can change the Git index via `git mv` and rewrite
other Markdown links. Require an approved file map, check uncommitted work and
inspect the resulting diff. Never apply generated plans blindly.
