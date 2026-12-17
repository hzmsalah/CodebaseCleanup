# Codebase Cleanup Audit

An evidence-backed, stack-agnostic codebase cleanup, defect-remediation, and **API/server/SQL performance review** workflow packaged as both a portable **Agent Skill** (`skills/codebase-cleanup-audit/`) and a multi-ecosystem **Plugin** bundle.

[دليل الاستخدام بالعربي](./USAGE-AR.md) · [Performance workflow](./skills/codebase-cleanup-audit/references/api-server-performance.md) · [SQL evidence](./skills/codebase-cleanup-audit/references/sql-server.md) · [Use cases](./USE-CASES.md)

Works across **Antigravity**, **Claude Code**, **Codex**, **Cursor**, **Gemini CLI**, **OpenCode**, **GitHub Copilot**, and any Agent Skills-compatible coding agent.

## Why this skill exists

Most automated cleanup prompts either skim superficially or eagerly rewrite working code based on false-positive dead-code guesses. `codebase-cleanup-audit` enforces four engineering guardrails:

1. **Strictly read-only until approval:** Stages 0–2 never modify files, install packages, touch live production systems, or drop untracked report files into your repository.
2. **Mandatory Falsification Gate:** Before reporting anything, the agent re-reads every cited `path:start-end`, traces a real trigger path for every P0/P1 bug, checks traffic mix/errors/partial samples on performance claims, and verifies dynamic/framework/public-API callers before calling any code dead.
3. **Risk-separated execution batches:** Verified findings are numbered (`A-01`, `B-01`, `C-01`) and grouped into **Batch A** (P0 bugs), **Batch B** (P1 hardening/perf/tooling), and **Batch C** (P2 refactors and verified dead-code removal) so you pick exactly what lands.
4. **Guarded batch-by-batch remediation:** Checks `git status` before touching disk, verifies your full test/lint/build gate between batches, forbids drive-by formatting churn, and never commits or pushes unless asked.

---

## Execution Modes

| Mode | When to use | How it runs |
| :--- | :--- | :--- |
| **Thorough** *(default)* | Pre-release audits, dedicated cleanup sprints, inheriting unfamiliar codebases | Full Stage 0 inventory + adaptive parallel multi-lane audit across stack-matched checklists + complete Batch A/B/C report + `Checked & Clean` summary. |
| **Quick** (`quick` / `--quick`) | Fast branch/PR triage, quick health checks, tighter time or token budgets | `inventory.mjs --quick` (top 15 monoliths + recent git-churn hotspots) + single focused read-only pass over entry points, static hits, and hotspots. Keeps the same Falsification Gate and Stage 3 safety; caps output at top 10 verified findings. |
| **Performance** | API latency, 5xx spikes, host CPU/RAM/disk pressure, SQL bottlenecks, or before/after release comparisons | Offline read-only analysis of Nginx combined/JSONL logs ([api_window.py](./skills/codebase-cleanup-audit/scripts/api_window.py)), bounded Linux host metrics ([host_sample.py](./skills/codebase-cleanup-audit/scripts/host_sample.py)), SQL Server Query Store / PostgreSQL aggregates ([sql-server.md](./skills/codebase-cleanup-audit/references/sql-server.md)), and per-route regression comparison ([compare_windows.py](./skills/codebase-cleanup-audit/scripts/compare_windows.py)) — zero infrastructure credentials or pip dependencies required. |

All modes also support modifiers:
- **Scoped:** *"Audit only `packages/api`"*
- **Audit-Only:** *"Audit this repo and give me the report only — don't edit files"*
- **Pre-Approved Batch:** *"Audit and fix P0 bugs only"* (still completes Stages 0–2 and dirty-tree guard before touching Batch A; holds Batches B & C)

---

## 4-Stage Pipeline

1. **Stage 0 — Scope, Inventory, Static Scans & Baseline:** Runs the optional zero-dependency read-only [inventory.mjs](./skills/codebase-cleanup-audit/scripts/inventory.mjs) (or native `git` fallback), excludes lockfiles/generated/vendored/binary noise, runs already-installed static analyzers (`tsc`, `eslint`, `knip`, `ruff`, `mypy`, `go vet`, `clippy`), and records baseline health.
2. **Stage 1 — Adaptive Read-Only Audit:** Loads only the matching stack sections from [lane-checklists.md](./skills/codebase-cleanup-audit/references/lane-checklists.md) (Web/React, Backend/SQL, Stateful Dashboards, CSS/RTL/A11y, Python/Go/Rust/Mobile, CI & Ops Scripts) and, when performance is in scope, [api-server-performance.md](./skills/codebase-cleanup-audit/references/api-server-performance.md).
3. **Stage 2 — Falsification Gate & Batched Report:** Re-verifies every citation, deduplicates cross-lane hits, and renders a structured report per [report-template.md](./skills/codebase-cleanup-audit/references/report-template.md). Stops for your batch selection.
4. **Stage 3 — Guarded Batch-by-Batch Remediation:** Checks `git status`, fixes Batch A + regression tests → runs full verification gate → moves to Batch B → verifies gate → then Batch C (if approved) → verifies gate.

---

## Try the Performance Comparison in Under a Minute

From the repository root, run the synthetic before/after comparison with Python 3.10+ (standard library only):

```sh
python3 -B skills/codebase-cleanup-audit/scripts/compare_windows.py examples/before.json examples/after.json
```

The synthetic fixtures ([before.json](./examples/before.json) and [after.json](./examples/after.json)) show how an overall p95 improvement (`199 ms -> 124 ms`) can still hide a severe per-route `checkout` regression (`200 ms -> 380 ms` and `5xx: 2 -> 20`).

---

## Sample Code Audit Output

```markdown
## Batch Summary
| Batch | Priority | Findings | Blast Radius | Cross-Lane Confirmed |
| :--- | :--- | :---: | :--- | :---: |
| **Batch A** | P0 — Verified Bugs | 2 | Surgical | 1 |
| **Batch B** | P1 — Hardening, Perf & Tooling | 3 | Low–Medium | 0 |
| **Batch C** | P2 — Refactors & Verified Dead Code | 2 | Medium | 0 |

### A-01 — Stale-snapshot PUT overwrites concurrent stock updates `[Multi-lane confirmed]`
- **Location:** `src/admin/ProductToggle.tsx:48-71`
- **Trigger / Evidence:** Clicking inline active toggle sends full cached `product` payload from mount (`PUT /api/products/:id`), reverting stock decrements made since load.
- **Impact:** Silent inventory data corruption
- **Proposed Fix:** Send narrow `PATCH /api/products/:id/status` (or `{ active }` delta) and refresh row state from server response.
- **Contract / Test Guard:** Preserve `PUT` contract; add API + Vitest regression test verifying stock survives status toggles.
- **Confidence:** High
```

See **[USE-CASES.md](./USE-CASES.md)** for full step-by-step transcripts across Thorough, Quick, Scoped Python API, and API/Server Performance audits (and **[USAGE-AR.md](./USAGE-AR.md)** for the Arabic performance guide).

---

## Install from GitHub

### As a portable Agent Skill (Antigravity, Claude Code, Codex, Cursor, OpenCode, Copilot)
```bash
npx skills add hzmsalah/CodebaseCleanup
```
Or explicitly select the skill:
```bash
npx skills add hzmsalah/CodebaseCleanup --skill codebase-cleanup-audit
```

### As an Antigravity Plugin
```bash
agy plugin install https://github.com/hzmsalah/CodebaseCleanup
```

### As a Claude Code Plugin
Install from `https://github.com/hzmsalah/CodebaseCleanup` via Claude Code's plugin manager (reads `.claude-plugin/plugin.json` and loads `skills/` automatically).

---

## Prerequisites

- **Git** (used for tracked-file inventory, churn hotspots, and pre-edit working-tree safety checks; saved performance snapshots can be compared offline without Git).
- **Node.js 20+** *(optional)* — powers the zero-dependency read-only helper `scripts/inventory.mjs`. If Node.js is absent, the skill falls back to native `git` commands.
- **Python 3.10+** *(optional)* — powers the zero-dependency performance analysis scripts (`api_window.py`, `compare_windows.py`, and Linux-only `host_sample.py`).

## Verify Locally

```bash
node scripts/verify-plugin.mjs
python3 -B -m unittest discover -s skills/codebase-cleanup-audit/tests -v
```
*(Use `python` instead of `python3` on Windows.)*

## License

[MIT](./LICENSE)
