# Cleanup Audit Report Template

Use this structure when presenting Stage 2 findings (inline in chat, or via the
host environment's reviewable report/artifact mechanism). Omit the final
**Next Step** section when running in **Audit-Only** mode.

```markdown
# Codebase Cleanup Audit Report

## Audit Scope & Inventory
- **Target:** `<repo-name>` (`<scope or full repository>`)
- **Mode:** `Thorough` | `Quick` *(+ `Audit-Only` or `Pre-Approved: Batch A` if applicable)*
- **Detected Stack:** `<languages, frameworks, DB, styling, tooling>`
- **Inventory:** `<N>` tracked source files (`<LOC>` lines); `<M>` excluded (lockfiles, build outputs, vendored, binaries)
- **Git Working Tree:** `Clean` | `Dirty (<K> modified/untracked files)`
- **Baseline Checks:** `<command -> pass/fail summary, or "No automated test suite detected">`
- **Static Analyzers Run:** `<tools run read-only, or "Targeted read-only searches (no standalone analyzer installed)">`
- **Coverage:** `<lanes run and skipped, OR in Quick Mode: entry points + top N monolith/churn files + explicit note of uncovered areas>`

---

## متابعة التقرير السابق

Attach the complete [history register](./review-history.md) in every mode.
Give the baseline filename, reviewed build, covered scope and count of retained
IDs. Reconcile the total with new findings. Flag regressions and evidence gaps.

| لسه موجودة | اتصلحت جزئيًا | اتصلحت واتختبرت | مشكلة جديدة | محتاجة تحقق | الإجمالي |
| --- | --- | --- | --- | --- | --- |
| <count> | <count> | <count> | <count> | <count> | <total> |

| ID | Previous | Current | Evidence or gap | Test and result | Remaining | Last verified revision |
| --- | --- | --- | --- | --- | --- | --- |

## Batch Summary

| Batch | Priority | Findings | Blast Radius | Cross-Lane Confirmed |
| :--- | :--- | :---: | :--- | :---: |
| **Batch A** | P0 — Verified Bugs | `<count>` | Surgical | `<count>` |
| **Batch B** | P1 — Hardening, Perf & Tooling | `<count>` | Low–Medium | `<count>` |
| **Batch C** | P2 — Refactors & Verified Dead Code | `<count>` | Medium–High | `<count>` |

---

## Batch A — Verified P0 Bugs

### A-01 — `<Concise defect title>` *(optional: `[Multi-lane confirmed]`)*
- **Location:** `path/to/file.ext:start-end`
- **Trigger / Evidence:** `<input/event -> code path -> observable failure>`
- **Impact:** `<data corruption | crash | security/auth bypass | a11y/RTL breakage>`
- **Proposed Fix:** `<surgical fix description>`
- **Contract / Test Guard:** `<existing tests/contracts to preserve + targeted regression test or smoke check to add>`
- **Confidence:** `High`

*(Repeat as `A-02`, `A-03`, ... or write `None found.`)*

---

## Batch B — P1 Hardening, Stability, Performance & Tooling

### B-01 — `<Concise hardening or perf title>`
- **Location:** `path/to/file.ext:start-end`
- **Trigger / Evidence:** `<concrete failure mode, race, leak, or measured waste>`
- **Impact:** `<stability, latency, bundle size, or tooling coverage impact>`
- **Proposed Fix:** `<targeted fix>`
- **Contract / Test Guard:** `<tests/contracts affected>`
- **Confidence:** `High` | `Medium`

*(Repeat as `B-02`, ... or write `None found.`)*

---

## Batch C — P2 Structural Simplification & Verified Dead Code

### C-01 — `<Concise cleanup or refactor title>`
- **Location:** `path/to/file.ext:start-end`
- **Trigger / Evidence:** `<verified unused symbol/CSS/file after dynamic-caller check, or concrete duplication/monolith hotspot>`
- **Impact:** `<maintainability, readability, or asset/bundle reduction>`
- **Proposed Fix:** `<clean structural simplification or safe removal>`
- **Contract / Test Guard:** `<exports, routes, or tests verified unaffected>`
- **Confidence:** `High` | `Medium`

*(Repeat as `C-02`, ... or write `None found.`)*

---

## Checked & Clean / Ruled Out
- `<Hotspot or candidate inspected>` — `<why it is safe, intentional, or dynamically referenced>`
- `<...>` *(3–6 concise bullets max)*

---

## Next Step — Select Batches to Execute

Choose how you want to proceed (no files have been modified yet):
- **Option 1 (Recommended):** Execute **Batches A + B** now (crisp, reviewable diff; Batch C deferred to a follow-up PR).
- **Option 2:** Execute **Batches A + B + C**, verifying the full gate between each batch.
- **Option 3:** Execute **Batch A only**, or specify custom IDs (for example: *"Run A + B, skip B-03, include C-01"*).
```

## Optional performance section

Give UTC windows, release boundary, scope, traffic and missing evidence first.
Attach the [performance comparison](./api-server-performance.md) when available.
List the worst individual regressions alongside improvements. Keep layer-specific
denominators, coverage and the meaning of each unit visible.

| ID | Evidence and location | Before | After | User impact | Confidence and counterevidence | Proposed fix | Validation and rollback |
| --- | --- | --- | --- | --- | --- | --- | --- |

Separate unknowns, next measurements and out-of-scope operations. An empty
telemetry export is insufficient to mark a service healthy.

## Separate brief after the detailed reports

Use the [final brief](./review-history.md#3-final-brief) in every mode before
any approval request. Show the five counts and key status changes. Present a
short prioritized table with issue IDs, affected people and current problem,
proposed solution, expected change, and a concrete acceptance check. Call out
any side effects and separate pending measurements. Link the printable brief
and close with the most important takeaway in chat.

## Cross-cutting evidence

Before the final brief show [ProjectDocs](./project-spec.md) coverage by
scope, any evidence-backed guide corrections and unknowns. When applicable
include [Android vitals](./android-vitals.md) observations and
[web and SQL checks](./web-guidance.md) with recorded coverage. Keep raw
measurements and heuristic suggestions separate from confirmed issue counts.
