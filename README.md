# Codebase Cleanup & Project Audit Skill

An evidence-backed, stack-agnostic codebase cleanup, performance, documentation, web accessibility, and Android vitals audit skill (`skills/codebase-cleanup-audit/`) packaged as a portable **Agent Skill** and multi-ecosystem **Plugin** bundle. Built by **Hazem Salah** and **Ammar Shihattah** (combining [CodebaseCleanup](https://github.com/hzmsalah/CodebaseCleanup) and [ProjectDocs](https://github.com/hzmsalah/ProjectDocs)).

[دليل التثبيت والاستخدام بالمصري](./USAGE-AR.md) · [Performance workflow](./skills/codebase-cleanup-audit/references/api-server-performance.md) · [Review history](./skills/codebase-cleanup-audit/references/review-history.md) · [Worked examples](./USE-CASES.md)

Works across **Antigravity**, **Claude Code**, **Codex**, **Cursor**, **Gemini CLI**, **OpenCode**, **GitHub Copilot**, and any Agent Skills-compatible coding agent.

---

## Install

### Option 1: Portable Agent Skill CLI (Antigravity, Claude Code, Codex, Cursor, OpenCode, Copilot)
```bash
npx skills add hzmsalah/CodebaseCleanup
```
Or target the skill explicitly:
```bash
npx skills add hzmsalah/CodebaseCleanup --skill codebase-cleanup-audit
```

### Option 2: Antigravity / Claude Code Plugin
```bash
# Antigravity
agy plugin install https://github.com/hzmsalah/CodebaseCleanup
```
For **Claude Code**, install from `https://github.com/hzmsalah/CodebaseCleanup` via the plugin manager (reads `.claude-plugin/plugin.json` and loads `skills/` automatically).

### Option 3: Local / Offline Installer (`install.py`, ideal for Codex)
From a clone or extracted copy of this repository:
```bash
# Install globally to ~/.agents/skills/codebase-cleanup-audit (use --dry-run to preview)
python3 install.py

# Or install into a single repository's .agents/skills/
python3 install.py --project "/path/to/repo"
```
`install.py` preserves existing differing copies untouched and includes hidden template files. Keep a single active copy and open a new session after installing.

**Starter prompt:**
> `/codebase-cleanup-audit` Review this project in read-only mode. Compare it with its last report, show verified evidence, and summarize the highest-impact fixes without editing, building, or deploying.

---

## What You Can Audit

| Request | Evidence & Scope |
| :--- | :--- |
| **Thorough or Quick code cleanup** | Read-only Git inventory (`inventory.mjs`), churn hotspots, stack-matched checklists ([lane-checklists.md](./skills/codebase-cleanup-audit/references/lane-checklists.md)), strict Falsification Gate, and risk-separated Batches A/B/C with batch-by-batch gate verification. |
| **API, server & SQL performance** | Local Nginx combined/JSONL logs ([api_window.py](./skills/codebase-cleanup-audit/scripts/api_window.py)), custom route patterns ([routes.json](./examples/routes.json)), bounded Linux host sampling ([host_sample.py](./skills/codebase-cleanup-audit/scripts/host_sample.py)), [SQL Server Query Store / PostgreSQL evidence](./skills/codebase-cleanup-audit/references/sql-server.md), and before/after regression analysis ([compare_windows.py](./skills/codebase-cleanup-audit/scripts/compare_windows.py)). |
| **Web experience & SQL safety** | [W3Schools-informed checks](./skills/codebase-cleanup-audit/references/web-guidance.md) for HTML semantics, forms, keyboard/focus, contrast, responsive RTL/LTR layout, JS/DOM performance, and parameterized SQL. |
| **Android vitals & DEX / R8** | [Saved Android CLI JSON](./skills/codebase-cleanup-audit/references/android-vitals.md) (`android_vitals.py`), separating estimates from matched R8 statistics, checking known R8 overflow versions, and evaluating optional `--android-target` goals. |
| **ProjectDocs & handbook** | [ProjectDocs workflow](./skills/codebase-cleanup-audit/references/project-spec.md) read-only doc inventory, spec readiness, and code-vs-handbook checks. Scaffolding, doc moves, and tooling upgrades run only when explicitly requested. |

---

## Cumulative Review History & Decision Briefs

Audits track verified issues across revisions outside your Git repository (defaulting to `~/.local/state/codebase-audit`, overridable via `CODEBASE_AUDIT_REPORTS` or `--reports`):

- **Stable IDs & 5 evidence-backed states:** Every issue keeps its ID across revisions and transitions only on verified evidence (**لسه موجودة**, **اتصلحت جزئيًا**, **اتصلحت واتختبرت**, **مشكلة جديدة**, **محتاجة تحقق**).
- **Multiple outputs:** Cumulative JSON register, detailed Markdown report, self-contained responsive/A4-printable HTML summary brief, short Markdown summary, and optional Excel workbook (`--excel` when `openpyxl` is installed).
- See [review-history.md](./skills/codebase-cleanup-audit/references/review-history.md) for the schema, legacy Excel import, and read-only summary reprints.

---

## Requirements & Smoke Test

- **Git**, **Python 3.10+**, and **Node.js 20+** (core scripts use standard libraries only; `openpyxl` is optional for Excel export; `host_sample.py` requires Linux).

Try the synthetic before/after API comparison without touching any live service:

```bash
python3 -B skills/codebase-cleanup-audit/scripts/compare_windows.py examples/before.json examples/after.json
```

The fixtures ([before.json](./examples/before.json) and [after.json](./examples/after.json)) demonstrate how an overall p95 improvement (`199 ms -> 124 ms`) can still hide a severe `checkout` regression (`200 ms -> 380 ms`, `5xx: 2 -> 20`).

### Run the Full Verification Suite

```bash
node scripts/verify-plugin.mjs
python3 -B -m unittest discover -s skills/codebase-cleanup-audit/tests -v
python3 -B -m unittest discover -s tests -v
```
*(Use `python` instead of `python3` on Windows. Excel export tests skip automatically when `openpyxl` is not installed.)*

## Credits & License

See [AUTHORS.md](./AUTHORS.md) for full authorship and provenance. Released under the [MIT License](./LICENSE) (embedded ProjectDocs template under [LICENSE-ProjectDocs](./skills/codebase-cleanup-audit/LICENSE-ProjectDocs)).
