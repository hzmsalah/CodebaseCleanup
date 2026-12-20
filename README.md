# Codebase Cleanup & Project Audit Suite (`v2.0.0`)

A modular, evidence-backed **multi-skill audit suite** co-authored by **[Hazem Salah](https://github.com/hzmsalah)** and **[Ammar Shihattah](https://github.com/ammar-shihatah)** (combining [CodebaseCleanup](https://github.com/hzmsalah/CodebaseCleanup) and [ProjectDocs](https://github.com/hzmsalah/ProjectDocs)).

Install **one lean skill** for fast, zero-ceremony audits — or install the **full 5-skill suite** and invoke `/project-audit` for a complete cross-revision team release review across code, API/SQL performance, Android vitals, web accessibility, and documentation.

[دليل التثبيت والاستخدام بالمصري](./USAGE-AR.md) · [Worked examples](./USE-CASES.md) · [Authors & provenance](./AUTHORS.md)

Works across **Antigravity**, **Claude Code**, **Codex**, **Cursor**, **Gemini CLI**, **OpenCode**, **GitHub Copilot**, and any Agent Skills-compatible coding agent.

---

## Included Skills (Use Individually or Together)

| Skill | Invocation | Runtime Needed | What It Does |
| :--- | :--- | :--- | :--- |
| **[codebase-cleanup-audit](./skills/codebase-cleanup-audit/SKILL.md)** | `/codebase-cleanup-audit` | Git *(optional Node 20+)* | Lean core: Thorough, Quick, Scoped, or Audit-Only code & web cleanup, `inventory.mjs`, strict Falsification Gate, and Batch A/B/C remediation with zero Python required. |
| **[api-server-performance](./skills/api-server-performance/SKILL.md)** | `/api-server-performance` | Python 3.10+ *(stdlib)* | Offline Nginx combined/JSONL aggregation (`api_window.py`), bounded Linux procfs sampler (`host_sample.py`), SQL Server Query Store / PostgreSQL evidence, and `--lang en\|ar` regression analysis (`compare_windows.py`). |
| **[android-vitals](./skills/android-vitals/SKILL.md)** | `/android-vitals` | Python 3.10+ *(stdlib)* | Offline Android CLI DEX/R8 analysis (`android_vitals.py --lang en\|ar`), Play Console 25% thresholds, R8 overflow detection, optional `--target` checks, and ProGuard/R8 keep-rule audits. |
| **[audit-history](./skills/audit-history/SKILL.md)** | `/audit-history` | Python 3.10+ *(+ Node 20+ for ProjectDocs; optional `openpyxl`)* | Cross-revision register outside Git (`~/.local/state/codebase-audit`), 5 strict evidence-backed states, bilingual English LTR / Arabic RTL Markdown + A4-printable HTML + optional Excel briefs, and ProjectDocs inspection/scaffolding. |
| **[project-audit](./skills/project-audit/SKILL.md)** | `/project-audit` | Orchestrator *(pure Markdown)* | **One-command team workflow:** combines all 4 specialist skills in a single prompt, loads prior history, runs every applicable lane, reconciles findings, and outputs the full register + decision brief. |

Every specialist skill is **100% self-contained** inside its own directory — installing just one skill never breaks links or imports.

---

## Install

### Option 1: Portable Agent Skill CLI (Antigravity, Claude Code, Codex, Cursor, OpenCode, Copilot)
```bash
# Install the entire 5-skill suite
npx skills add hzmsalah/CodebaseCleanup

# Or install only the lean code cleanup skill (zero Python required)
npx skills add hzmsalah/CodebaseCleanup --skill codebase-cleanup-audit

# Or any other single specialist skill
npx skills add hzmsalah/CodebaseCleanup --skill api-server-performance
npx skills add hzmsalah/CodebaseCleanup --skill android-vitals
npx skills add hzmsalah/CodebaseCleanup --skill audit-history
```

### Option 2: Antigravity / Claude Code Plugin (All 5 Skills as One Bundle)
```bash
# Antigravity
agy plugin install https://github.com/hzmsalah/CodebaseCleanup
```
For **Claude Code**, install from `https://github.com/hzmsalah/CodebaseCleanup` via the plugin manager (reads `.claude-plugin/plugin.json` and loads `skills/` automatically).

### Option 3: Local / Offline Installer (`install.py`, ideal for Codex)
From a clone or extracted copy of this repository:
```bash
# Install all 5 skills globally to ~/.agents/skills/ (use --dry-run to preview)
python3 install.py

# Install only specific skill(s)
python3 install.py --skill codebase-cleanup-audit

# Install into a single project's .agents/skills/
python3 install.py --project "/path/to/repo"
```
`install.py` validates every requested skill before writing, preserves existing differing customizations untouched, and includes hidden ProjectDocs template files. Open a new session after installing.

---

## Two Ways to Run It

- **Fast, zero-ceremony audit (Open Source or Quick PR Triage):**
  > `/codebase-cleanup-audit` Run a quick read-only cleanup audit on `packages/api` and group verified bugs into Batches A, B, and C.
- **Full cross-revision team release audit (One Single Workflow):**
  > `/project-audit` Review this project in read-only mode across code, docs, web, API performance, and Android vitals. Compare against the last report and summarize prioritized fixes, expected user changes, and acceptance checks.

---

## Bilingual Output (`--lang en|ar`) & Smoke Test

All Python renderers support both **English LTR** (`--lang en`) and **Egyptian Arabic RTL** (`--lang ar`) — including Markdown tables, A4-printable standalone HTML briefs, and Excel workbooks.

Try the synthetic before/after API comparison offline with Python 3.10+ (zero pip dependencies):

```bash
# English (default)
python3 -B skills/api-server-performance/scripts/compare_windows.py examples/before.json examples/after.json

# Arabic
python3 -B skills/api-server-performance/scripts/compare_windows.py examples/before.json examples/after.json --lang ar
```

The synthetic fixtures ([before.json](./examples/before.json), [after.json](./examples/after.json), and custom [routes.json](./examples/routes.json)) demonstrate how an overall p95 improvement (`199 ms -> 124 ms`) can still hide a severe `checkout` regression (`200 ms -> 380 ms`, `5xx: 2 -> 20`).

---

## Verify Locally

```bash
node scripts/verify-plugin.mjs
python3 -B -m unittest discover -s skills/api-server-performance/tests -v
python3 -B -m unittest discover -s skills/android-vitals/tests -v
python3 -B -m unittest discover -s skills/audit-history/tests -v
python3 -B -m unittest discover -s tests -v
```
*(Use `python` instead of `python3` on Windows. Install optional `openpyxl` to run the Excel workbook export tests.)*

## Credits & License

Co-authored by **[Hazem Salah](https://github.com/hzmsalah)** and **[Ammar Shihattah](https://github.com/ammar-shihatah)** — see [AUTHORS.md](./AUTHORS.md). Released under the [MIT License](./LICENSE) (embedded ProjectDocs template under [LICENSE-ProjectDocs](./skills/audit-history/LICENSE-ProjectDocs)).
