---
name: adversarial-review
description: Audit a finished phase or fix as an adversary before its PR is marked ready - try to break it, write the failing tests, and report a pass/fail matrix with file and line evidence. Use for the review part at the end of every phase (Section 11.3), or when asked to review another agent's branch. Never use it on work you wrote in the same session.
---

# Adversarial review

The rule is in `SPEC.md` Section 11.3: every phase ends with a review by an agent that did **not** write the code, before the PR is marked ready. Tests written by the implementing agent share its blind spots; this review exists to find what those tests can't.

**Your stance:** assume the code is wrong until the evidence says otherwise. You are looking for the input, timing or state that breaks it, not for reasons to approve it.

## 1. Gather
- The phase's spec sections, its requirement rows (Section 2) and the prompts' "Done when" lists.
- The full diff against the main branch (`git diff origin/main...HEAD`) and the phase notes.
- Run the gate yourself (`phase-pr` skill). Never trust a reported result you didn't reproduce.

## 2. Attack each area the diff touches
Skip an area only if the diff doesn't touch it, and say so in the matrix.

**Spec conformance**
- [ ] Every requirement row for the phase is met, by a test or a check you ran. Compare formulas, codes and defaults with the spec text, not with the code's comments.
- [ ] Nothing from a later phase slipped in.

**Access and input**
- [ ] Every new route is deny-by-default; public routes are deliberate. Try every mutation verb (`POST`, `PUT`, `PATCH`, `DELETE`) with no credentials, the wrong role, an oversized body and a CORS preflight; confirm explicitly anonymous endpoints ignore incidental credentials and spoofed forwarding/proxy headers are stripped before rate limiters (D-29).
- [ ] Request bodies bind to explicit types; unknown fields are refused or ignored, never copied onto stored entities (mass assignment).
- [ ] Every read and write of a user's or tenant's record filters by the caller's identity **inside the query**, not after fetching (IDOR).

**Data integrity and concurrency**
- [ ] Multi-row writes are one transaction. Find each "read, then write" and ask what happens if two requests interleave; balances, counters, stock and status changes use a conditional update or a version check.
- [ ] Rules that must always hold (uniqueness, required values, foreign keys) are database constraints, not only application checks.
- [ ] Migrations only add (expand/contract); anything destructive documents its rollback.
- [ ] Saved data round-trips: save, read back, save again. Look for fields a partial or projected response silently drops.
- [ ] Endpoints that charge money, create accounts or call third parties are idempotent (an idempotency key or a natural unique key).

**External calls and failure**
- [ ] Every outbound HTTP, database and cache call has an explicit timeout. 4xx responses are never retried; retries back off with jitter and only on idempotent calls.
- [ ] One failing dependency degrades its feature, not the page or the worker. Non-critical side effects (email, analytics) are queued, not blocking.
- [ ] Webhooks verify their signature on the raw body before parsing, reject old timestamps where the provider sends them, and a repeated delivery has no second effect.

**Hostile and edge input**
- [ ] Empty, zero, negative, `NaN`, `±Infinity` (note `Infinity > 0` passes naive checks), huge, whitespace-only and non-Latin-digit values in every new field. In the UI, clear each input and retype it.
- [ ] Boundaries: the exact limit, one past it, the first and last item, an empty list.
- [ ] Time: midnight and daylight-saving changes in the product's time zone (including skipped spring-forward and ambiguous fall-back wall times — local-to-UTC converters must round-trip back to the entered wall time), future timestamps, stale data.

**UI, accessibility and language**
- [ ] Every supported language and theme; RTL mirroring where relevant.
- [ ] Keyboard only: every control reachable, focus visible and returned after dialogs.
- [ ] The automated accessibility checks pass, and lists, tables and forms have valid structure.
- [ ] Axe covers each assembled page with its modes and privileged dialogs open, not only one section.
- [ ] Every form validates each field on client and server, and a submission reaches its specified destination (Section 9.4).

**Performance**
- [ ] No query inside a loop over rows (N+1); new filters and sorts have an index.
- [ ] No unbounded list in a response that can grow with data; lists are paginated with a capped page size.

**Operations (once the project has them)**
- [ ] New code logs through the structured logger with the request ID, and logs no secrets or personal data.
- [ ] Health checks still reflect real dependencies.

**Readability (Section 11.5)**
- [ ] The line-length and format checks pass; no indirection without a second real use (CQ-14).

**Refactors and new checks (when a part claims no behaviour change)**
- [ ] Compare the source before and after with formatting removed, for example token by token with the compiler's own parser, and explain every difference.
- [ ] No existing test was weakened or deleted.
- [ ] Each new check or CI job fails on bad input. Break the thing it guards, or read its log to confirm it really ran.

**Test quality**
- [ ] New tests check results against something independent (a property, a known value, a hand-worked example), not a recomputation of the code under test.
- [ ] For core logic, the mutation report shows no unexplained survivors (Section 11.3).

## 3. Prove each finding
- For every bug, write the **failing test first** where a test can show it, and note its name. A finding without a test or a reproduction is only a suspicion; label it so.
- Rank findings: **must fix** (wrong result, data loss, security, a spec rule broken), **should fix** (a rule bent, a confusing state), **note** (style or later work).

## 4. Report
A matrix, one row per area, then the findings:

| Area | Result | Evidence |
|---|---|---|
| Access and input | Pass / Fail / Not touched | `path/file:42`, test name, command output |

For each finding: what breaks, how to reproduce it, the file and line, the failing test, and the fix you suggest. End with the gate results you reproduced and a verdict: **ready**, or **not ready, because …**. Don't fix the code in the review unless asked; the fixes go back to the implementing agent as a new part.
