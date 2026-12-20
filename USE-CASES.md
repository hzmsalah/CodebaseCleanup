# Use Cases & Walkthroughs

Five realistic transcripts showing both **standalone specialist skills** and the **one-command `/project-audit` orchestrator**.

---

## Use Case 1: Lean Code Cleanup Audit (Standalone `/codebase-cleanup-audit`)

**Prompt:**
> Run `/codebase-cleanup-audit` across this repository before our v2.0 release.

**What happens:**
1. **Stage 0 (Read-Only Inventory):** Runs `node scripts/inventory.mjs --target .` (zero Python or history ceremony). Detects 84 tracked source files, clean git tree, stack `typescript, react, node-backend, tailwind`, installed analyzers `tsc --noEmit, eslint, knip`, and runners `vitest, playwright`.
2. **Stage 1 (4 Parallel Read-Only Lanes):** Loads stack-matched sections of [lane-checklists.md](./skills/codebase-cleanup-audit/references/lane-checklists.md) + [web-guidance.md](./skills/codebase-cleanup-audit/references/web-guidance.md).
3. **Stage 2 (Falsification Gate):** Re-opens cited lines directly, drops 2 `knip` dead-export false positives traced to Vite `import.meta.glob`, corroborates a stale-snapshot `PUT` overwrite across Lanes 1 and 3 as `A-01 [Multi-lane confirmed]`, and presents Batches A, B, and C + `Checked & Clean`. Stops and waits.
4. **User replies:** *"Option 1 — run Batches A + B, skip B-04."*
5. **Stage 3 (Batch-by-Batch Execution):** Checks `git status`, fixes Batch A + regression tests → verifies full gate → fixes Batch B → verifies full gate → leaves clean uncommitted diffs.

---

## Use Case 2: Quick PR Triage (`--quick`)

**Prompt:**
> Run a quick `/codebase-cleanup-audit` pass before we cut tonight's release.

**What happens:**
1. Runs `node scripts/inventory.mjs --target . --quick` to highlight the top 15 monoliths + top 15 most churned files over the last 30 commits.
2. Runs one focused read-only pass (no subagent fan-out) over entry points, static-analyzer hits, and the hottest files.
3. Applies the Falsification Gate, caps findings at the top 10 highest-leverage P0/P1 defects, notes uncovered areas explicitly, and waits for batch approval.

---

## Use Case 3: Standalone API & Server Release Comparison (`/api-server-performance`)

**Prompt:**
> Compare the five minutes before and after a release using the supplied Nginx, host, and SQL snapshots (`--lang en` or `--lang ar`). Report only.

**What happens:**
1. Follows [api-server-performance.md](./skills/api-server-performance/references/api-server-performance.md) without touching live infrastructure or source files.
2. Runs `compare_windows.py` on the matching UTC windows (demonstrated offline with [before.json](./examples/before.json), [after.json](./examples/after.json), and [routes.json](./examples/routes.json)), keeping edge, app incidents, host, and [SQL evidence](./skills/api-server-performance/references/sql-server.md) separate.
3. Surfaces that overall p95 improved (`199 ms -> 124 ms`) while `checkout` regressed (`200 ms -> 380 ms`, `5xx: 2 -> 20`), falsifying traffic-mix shifts via the matched-200 calculation and delivering a decision-ready report with rollback triggers.

---

## Use Case 4: Standalone Android DEX / R8 Release Check (`/android-vitals`)

**Prompt:**
> Check our saved Android CLI analysis JSONs (`before.json` and `current.json`) with a 80% project target and review our ProGuard keep rules without building.

**What happens:**
1. Runs `python3 -B scripts/android_vitals.py current.json --before before.json --target 80 --lang en` (see [android-vitals.md](./skills/android-vitals/references/android-vitals.md)).
2. Verifies exact R8 version against known overflow releases, checks unrounded ratios against both Google's 25% floor and the strict `> 80%` target, compares uncompressed DEX bytes independently, audits keep rules read-only, and stops at the report.

---

## Use Case 5: Full Team Release Review in One Command (`/project-audit`)

**Prompt:**
> `/project-audit` Review our storefront, API, and mobile repos against last week's report, check W3Schools web/SQL coverage, compare the Android DEX exports, and summarize solutions and expected changes in Arabic without editing files.

**What happens:**
1. Orchestrator loads prior history via `audit-history`'s `review_history.py start --project <slug> --repo Web=... --repo Api=... --repo Mobile=... --web --android-json ... --android-before ...`.
2. Delegates source/web review to `codebase-cleanup-audit`, performance evidence to `api-server-performance`, and R8/DEX analysis to `android-vitals` — preserving every prior register ID and acceptance check.
3. Reconciles verified evidence via `review_history.py finish --lang ar [--excel]`, storing the cumulative JSON register, detailed Markdown, mobile/A4-printable RTL HTML brief, and optional Excel workbook outside Git (`~/.local/state/codebase-audit`).
4. Presents the detailed register, links the brief files, posts a concise in-chat summary, and stops for explicit approval before any Stage 3 edits.
