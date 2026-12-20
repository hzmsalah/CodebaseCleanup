# Use Cases & Walkthroughs

Four realistic transcripts showing how `codebase-cleanup-audit` adapts to different repositories, stacks, performance incidents, and time budgets.

---

## Use Case 1: Thorough Full-Stack Web App Audit

**Prompt:**
> Run `/codebase-cleanup-audit` across this repository before our v2.0 release.

**What happens:**
1. **Stage 0 (History & Read-Only Inventory):** Runs `review_history.py start --project <slug> --repo App=. --web` and `node scripts/inventory.mjs --target .`. Loads any prior register, detects 84 tracked source files (excluding `package-lock.json`, `dist/`, and images), clean git tree, stack `typescript, react, node-backend, tailwind`, installed analyzers `tsc --noEmit, eslint, knip`, and runners `vitest, playwright`.
2. **Stage 1 (4 Parallel Read-Only Lanes):**
   - Lane 1 loads **Section A** (Backend/SQL/API) and inspects routes, middleware, and DB transactions.
   - Lane 2 loads **Section B** (Frontend Core/Primitives) + [web-guidance.md](./skills/codebase-cleanup-audit/references/web-guidance.md) and inspects router, hooks, and modals.
   - Lane 3 loads **Section C** (Admin/Stateful Workflows) and inspects dashboard forms, polling, and CSV exports.
   - Lane 4 loads **Sections D & F** (CSS/RTL/A11y + Scripts/CI) and inspects `@layer` rules, font preloads, and shell scripts.
3. **Stage 2 (Falsification Gate & History Reconciliation):**
   - Re-reads every cited line range and drops 2 `knip` dead-export false positives traced to Vite `import.meta.glob` route registration (listed under **Checked & Clean / Ruled Out**).
   - Corroborates a stale-snapshot `PUT` overwrite reported independently by Lanes 1 and 3 as `A-01 [Multi-lane confirmed]`.
   - Reconciles the cumulative register (`review_history.py finish`) outside the repo, renders the detailed report + A4 HTML/Markdown decision brief, and stops for approval.
4. **User replies:** *"Option 1 — run Batches A + B, skip B-04."*
5. **Stage 3 (Batch-by-Batch Execution):**
   - Confirms `git status` is clean.
   - Implements `A-01`–`A-03` + adds regression tests → runs `lint`, `tsc`, `build`, `vitest`, and `playwright` → all green.
   - Implements `B-01`–`B-03` → re-runs full verification gate → records verified fixes in the register and leaves a clean uncommitted diff ready for review.

---

## Use Case 2: Quick Triage Before Merging a Large Feature

**Prompt:**
> Run a quick `/codebase-cleanup-audit` pass before we cut tonight's release.

**What happens:**
1. **Stage 0 (`--quick`):** Loads prior history and runs `node scripts/inventory.mjs --target . --quick`. Highlights top 15 monoliths + top 15 most recently modified files over the last 30 commits, and runs `tsc --noEmit` + existing linter.
2. **Stage 1 (Single Focused Pass):** Skips multi-lane fan-out. Inspects app entry points, static-analyzer hits, and the 12 highest-overlap monolith/churn files using only P0/P1 traps from matching sections of [lane-checklists.md](./skills/codebase-cleanup-audit/references/lane-checklists.md).
3. **Stage 2 (Capped High-Precision Report):** Applies the full Falsification Gate, reconciles history without dropping uninspected prior IDs, and highlights the top 5 verified findings (`A-01`–`A-02`, `B-01`–`B-03`) with explicit coverage boundaries.
4. **User replies:** *"Fix Batch A only."*
5. **Stage 3:** Notices 2 modified WIP files in `git status`, pauses to confirm proceeding cleanly, fixes `A-01`–`A-02` + regression tests, and verifies the full gate.

---

## Use Case 3: Scoped Python Backend Service (Audit-Only)

**Prompt:**
> Audit `services/billing` only using `/codebase-cleanup-audit` — report only, don't edit files.

**What happens:**
1. **Stage 0 (Scoped Inventory):** Runs `node scripts/inventory.mjs --target . --scope services/billing`. Detects 28 Python files (`python, fastapi`), installed analyzers `ruff, mypy`, test runner `pytest`, and zero UI/CSS files. Automatically skips UI/CSS lanes and recommends **Sections A, E, and F** only.
2. **Stage 1:** Audits `services/billing` with Python/backend checklists (catches a blocking `requests.post` call inside an `async def` webhook handler and a mutable default argument in a retry helper).
3. **Stage 2:** Verifies exact lines and trigger paths, checks `__all__` and FastAPI dependency injection before confirming one genuinely dead helper module, reconciles the register, delivers the Batch A/B/C report + brief without editing any repo files, and **stops cleanly** (Audit-Only mode).

---

## Use Case 4: API, Server, SQL & Android Release Review

**Prompt:**
> Compare the five minutes before and after a release with the supplied edge, application, host, database, and Android DEX snapshots. Show which endpoints or metrics regressed, check the source for likely causes, and report only.

**What happens:**
1. Loads the prior register via `review_history.py start --project <slug> --android-json <current.json> --android-before <prev.json>` and follows [api-server-performance.md](./skills/codebase-cleanup-audit/references/api-server-performance.md) + [android-vitals.md](./skills/codebase-cleanup-audit/references/android-vitals.md).
2. Runs `compare_windows.py` on the matching UTC windows (demonstrated offline with the synthetic [before.json](./examples/before.json) and [after.json](./examples/after.json) fixtures and custom [routes.json](./examples/routes.json)), keeping edge, application, host, and [SQL evidence](./skills/codebase-cleanup-audit/references/sql-server.md) separate.
3. Flags that overall p95 improved (`199 ms -> 124 ms`) while the `checkout` route regressed sharply (`200 ms -> 380 ms`, `5xx: 2 -> 20`) — falsifying traffic-mix shifts with the matched-200 calculation and separating R8 DEX ratios from heuristic estimates.
4. Returns a decision-ready report + final brief with priority, validation steps, rollback triggers, and open hypotheses, stopping cleanly at the report.
