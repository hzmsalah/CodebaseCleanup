---
name: project-audit
description: >-
  Orchestrate a unified multi-discipline project audit combining cumulative
  review history (audit-history), whole-codebase/scoped/quick code and web
  audits (codebase-cleanup-audit), API/server/SQL performance comparisons
  (api-server-performance), Android vitals DEX/R8 analysis (android-vitals),
  and ProjectDocs specification checks into one reconciled report and
  prioritized decision brief. Use when asked to review a whole project across
  code, docs, web, API/server, and Android, compare against the last audit
  report, and end with a summary of solutions, expected changes, and acceptance
  checks. راجع الكود والتوثيق والويب وأداء السيرفر وتحسين أندرويد وقارن بآخر
  تقرير واختم بملخص الحلول والتغييرات المتوقعة.
license: MIT
compatibility: >-
  Orchestrates the sibling skills in this suite (audit-history,
  codebase-cleanup-audit, api-server-performance, android-vitals). Gracefully
  skips lanes whose artifacts or optional runtimes are unavailable.
metadata:
  author: "Hazem Salah (@hzmsalah) & Ammar Shihattah (@ammar-shihatah)"
  version: "2.0.0"
---

# Unified Project Audit Orchestrator

Run a complete, read-only, evidence-backed project review in one workflow by
coordinating the specialist skills in this suite, reconciling every finding
against prior audit history, and closing with a prioritized decision brief
before any remediation is approved.

Choose the report language from the user's prompt (`--lang ar` for Arabic
requests; `--lang en` for English requests) and pass it consistently to all
renderers.

## Hard Boundaries

- **Strictly read-only until explicit approval.** Never edit code, configs, or
  docs, never install packages, never build/migrate/deploy, and never touch
  live production systems during the audit.
- **Keep audit state outside Git.** Store history snapshots and generated
  briefs under `~/.local/state/codebase-audit` (or `CODEBASE_AUDIT_REPORTS` /
  `--reports`).
- **Evidence over speculation.** Preserve the Falsification Gate from
  `codebase-cleanup-audit` and strict evidence-backed status rules from
  `audit-history`. Never infer a fix from omission.
- **Do not reset history for docs-only requests.** If the user asks solely to
  scaffold, segment, or upgrade documentation (no audit), delegate straight to
  `audit-history`'s ProjectDocs workflow without creating a code audit entry.

---

## Unified Workflow

### 1. Load Cumulative History & Combined Counters (`audit-history`)
Run `audit-history`'s `scripts/review_history.py start` once per logical
project with all applicable scopes and saved inputs:
- `--project <stable-slug>` (reuse established slug; never derive from branches)
- `--repo Label="<in-scope-dir>"` for each source directory in scope (adds
  read-only ProjectDocs counters without executing target-repo scripts)
- `--web` when websites, dashboards, or SQL access layers are in scope
- `--android-json "<current.json>"` (plus optional `--android-before` and
  `--android-target`) when current authorized Android CLI JSON is provided

Read the prior register (`baseline`, `issues`, `template`), retain existing IDs
and acceptance checks, and plan rechecks for this revision. If `audit-history`
is unavailable or saving is prohibited, note the coverage gap explicitly and
continue read-only auditing.

### 2. Run Applicable Specialist Audit Lanes (Read-Only)
Invoke only the lanes relevant to the user's request and detected stack:

| Lane | Skill | When to Run |
| :--- | :--- | :--- |
| **Code, Web & SQL Audit** | `codebase-cleanup-audit` | Always for source reviews (Thorough, Quick, or Scoped). Reconcile findings against prior IDs, apply `web-guidance.md` when `--web` is active, and verify doc-vs-code parity against governing handbooks (`SPEC.md`, `PROJECT.md`, runbooks). |
| **API, Server & SQL Performance** | `api-server-performance` | Whenever latency, 5xx/499 spikes, host pressure, SQL bottlenecks, or before/after snapshots/logs are in scope. Keep edge, app, host, and SQL independent and pass `--lang en|ar` matching the user. |
| **Android Vitals & DEX / R8** | `android-vitals` | Whenever Android, Expo/RN native modules, R8 keep rules, or Android CLI optimization JSON is in scope. Keep estimates distinct from matched R8 ratios. |

### 3. Falsify, Reconcile & Publish Decision Brief (`audit-history`)
1. Run `codebase-cleanup-audit`'s Stage 2 **Falsification Pass** on all current
   candidates (direct `path:start-end` re-read, trigger path proof, dynamic
   caller check for dead code). Preserve prior IDs as unverified (`unknown`)
   when out of scope or lacking proof.
2. Fill the `template` from Step 1 (preserving `project`, `base_sha256`,
   `documentation`, `web`, `android`, and `android_target`), and author 1–12
   prioritized `plan` groups (problem, smallest solution, expected user change,
   acceptance check).
3. Run `review_history.py finish --lang <en|ar>` (with `--preview` first, or
   `--preview` only if file saving is disallowed; add `--excel` when `openpyxl`
   is installed).
4. **Present outputs in order:**
   - Detailed findings / reconciled register (grouped into Batches **A**, **B**,
     **C**, plus performance/Android/web/doc sections where applicable)
   - Links to the generated Markdown and mobile/A4-printable HTML decision brief
     (and Excel workbook if exported)
   - A concise in-chat decision summary separating verified status changes,
     prioritized proposed fixes, and remaining verification checks
5. **Stop at the approval gate** unless remediation was explicitly authorized.

### 4. Guarded Remediation & Post-Fix Reconciliation (On Approval Only)
When the user approves specific batches or IDs:
1. Follow `codebase-cleanup-audit` Stage 3 strictly (`git status` check,
   batch-by-batch remediation + regression tests + full verification gate,
   opt-in commits only, honoring any no-build/no-publish/no-DB constraints).
2. Re-check affected documentation, release instructions, and test mappings.
3. Reload history and run `audit-history` `finish --lang <en|ar>` again to
   record verified regression results on the updated revision.
