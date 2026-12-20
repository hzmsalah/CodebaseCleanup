# Messy Codebase & Documentation Segmentation Playbook

Use this playbook for explicitly requested ProjectDocs adoption in an existing repository with scattered docs,
inconsistent configuration, oversized files, or unclear module boundaries.

The parent [workflow](./project-spec.md) determines which actions are authorized.
In review mode, stop after the triage proposal. The following phases describe
possible later work. Preview in an isolated copy before approved edits.

**Core rule:** never combine documentation triage, folder reorganization, and behaviour changes in
the same branch or pull request.

## 1. Inspect before touching anything
Run the read-only scanner from the skill directory:

```bash
node scripts/inspect-repo.mjs --target "<repo-path>"
```

Use `--json` if you need structured output. Review:
- **Detected stacks & frameworks** (confirms `--type`, `--stack`, `--no-docker`, `--no-ci`).
- **Documentation inventory** (up to 200 detailed entries per scope, line count, headings, heuristic bucket).
- **Large source files** (`>= 400` lines — future split targets, never rewritten during spec adoption).
- **Hygiene warnings** (stray `.env`/database/key files, duplicate lockfiles, root-directory clutter).

Flag potentially sensitive tracked material privately without reproducing contents.
Recommend safe removal and rotation for confirmed exposure. Do not edit Git or
credentials during inspection.

## 2. Segment scattered documentation (propose before moving)
Present **one triage table** covering every discovered doc file before moving, editing, or deleting
anything:

| Current path | Headings / summary | Proposed bucket | Target path | Action |
|---|---|---|---|---|
| `OLD-NOTES.md` | Release notes & scratch | Archive | `docs/history/old-notes.md` | `git mv` + prepend header |
| `API.md` | Active endpoint list | Extract to spec | `docs/spec/06-api.md` | Absorb as `[FOUND]`, then archive |
| `DEPLOY.md` | Server deploy steps | Active guide | `docs/deploy.md` | Keep + add non-normative note |

### The five segmentation buckets
1. **Extract into `docs/spec/` (Normative source of truth):**
   - Active architecture, data flow, routes, schema, business rules, auth, config, and decisions.
   - Verify every claim against the actual code before writing it into `docs/spec/`, and mark
     pre-existing choices as **[FOUND]** (Section 14) rather than re-deciding them.
   - Once absorbed, either archive the original doc to `docs/history/` with a pointer to the new
     spec section, or remove it if the user approves.
2. **Keep as an operational or user guide:**
   - Deployment runbooks (`docs/deploy.md`), onboarding/contributing guides, owner/user guides,
     and per-folder `README.md` files (Section 11.5, CQ-11).
   - Add one line at the top: `> Guide, not specification. Where this differs from SPEC.md, SPEC.md wins.`
3. **Keep as background brief or client requests:**
   - Original PRDs, proposals, briefs (`docs/brief.md`), and meeting notes (`docs/requests/`).
4. **Archive to `docs/history/`:**
   - Handoffs, dated notes, old plans, migration logs, postmortems, and superseded specs.
   - Move with `git mv` to preserve history, and prepend the line `History, not specification.` to
     each archived file.
5. **Delete or deduplicate:**
   - Empty files, abandoned scratchpads, or exact duplicates — only with explicit user approval.

### Applying approved moves deterministically
Once the user approves the triage table, write a temporary `triage.json` plan and run
`scripts/segment-docs.mjs` (always `--dry-run` first):

```json
[
  { "from": "HANDOFF-2026-10.md", "to": "docs/history/handoff-2026-10.md", "kind": "history" },
  { "from": "DEPLOY.md", "to": "docs/deploy.md", "kind": "guide" },
  { "from": "OLD-API.md", "to": "docs/history/old-api.md", "kind": "history", "supersededBy": "docs/spec/06-api.md" }
]
```

```bash
node scripts/segment-docs.mjs --target "<repo-path>" --plan triage.json --dry-run
node scripts/segment-docs.mjs --target "<repo-path>" --plan triage.json
```

It preserves git history via `git mv`, prepends the non-normative header idempotently, and rewrites
relative Markdown links across the repository. Delete the temporary `triage.json` afterward and run
`node scripts/verify-spec-refs.mjs`.

### Handling contradictions
When two docs disagree with each other, or a doc disagrees with what the code actually does:
- **Code wins for describing current behaviour** in Sections 3, 5.1, 6, and 7.9 (marked `[FOUND]`).
- **Never silently "fix" the code during spec/doc cleanup.**
- Record the disagreement as an open question (`Q-xx`) in `docs/spec/15-risks.md` so the owner
  decides whether to update the spec or schedule a code fix in a later phase.

## 3. Organize the messy codebase in safe, ratchet-first phases

Work through these phases in order on separate branches — never a big-bang rewrite:

### Phase 0: Spec, doc segmentation & safety net (branch `spec/initial`)
1. Scaffold with `--mode existing` (using `--dry-run` first), merge any `.template` sidecars, and
   delete the sidecars.
2. Apply the approved doc-segmentation table and write the spec from the existing code (`[FOUND]`).
3. Add live hosts/databases to `scripts/check-secrets.mjs` and run dependency audits
   (`scripts/audit-check.mjs`); fix critical live-site advisories on a dedicated hotfix branch first.
4. Wire `.github/workflows/ci.yml`, `AGENTS.md`, and `scripts/gate.mjs` to the repo's real build
   and test commands, using ratchets for legacy debt:
   - `node scripts/check-line-length.mjs --changed` (only added/changed lines must be <= 120 chars)
   - `node scripts/lint-check.mjs --init` (pins current per-file lint counts so no file gets worse)
   - Record starting baselines and oversized files in `docs/spec/15-risks.md`.
5. Confirm CI / `node scripts/gate.mjs` is green before any refactor begins.

### Phase Q1: Characterization tests & config hygiene
1. Write characterization tests pinning current behaviour for the riskiest paths (auth, money,
   data mutations, external boundaries) — record discovered bugs in Section 15 instead of changing
   behaviour mid-pass.
2. Consolidate duplicate configs (multiple lockfiles, conflicting formatters/linters), add tooling
   tests proving linters ignore scratch/output folders (`tests/tooling/`, D-24), and remove
   confirmed dead/unreferenced files.

### Phase Q2: Target folder structure & layer boundaries (zero behaviour change)
1. Agree on the target directory layout and layer import rules in `docs/spec/03-architecture.md`
   (Section 3 & 3.1), and add an automated boundaries test enforcing allowed imports.
2. Move files **one vertical slice or layer at a time** (separate small commits/parts using `git mv`
   so git preserves history), updating imports and Section 3 in the same PR.
3. Prove zero behaviour change with the full test suite and an independent `adversarial-review`.

### Phase Q3: Split oversized files & burn down ratchets
1. Split the oversized files flagged by `inspect-repo.mjs` (highest churn / highest risk first)
   into small, single-job units (Section 11.5, CQ-03).
2. Lower `lint-baseline.json` and line-length debt to zero, delete the baseline file, and switch
   CI from `--changed` / `lint-check.mjs` to plain checks.
3. Run a baseline mutation pass on core logic (Section 11.3) and lock the minimum threshold so it
   only rises from there.
