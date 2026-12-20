## Prompt: Phase <N>, part <x> (<short name>). <Model level> model.
<!-- Model tier from Section 11.2: Strongest / Strong / Mid / Small. -->

**Branch:** <Create `phase-N` from the latest `main` | Continue on `phase-N` | Create `spec/<topic>` from `main`>.

**Goal:** <One or two sentences: what is true when this part is done, in user or system terms.>

**Before you start:** <Preconditions, e.g. "The permission record shows the provider as Approved and the saved test response is committed under the fixtures folder. If either is missing, stop and report BLOCKED.">
<!-- Delete this line if there are none. -->

**Read:** `SPEC.md` Section 0, then Sections <list>. **Use the skills:** <list>.
<!-- Narrow the reading map to this task. Don't list everything. -->

**Requirements:** <IDs, e.g. FR-28, NFR-19, CQ-01–CQ-07>.

**Do:**
1. <First step, pointing at the section that defines it, e.g. "Add the snapshot `Origin` column and migration (Section 7.2, Snapshot origin; Section 7.9)".>
2. <Next step.>
3. <Tests: name what each test proves, in plain words.>
4. <Docs the change must update: the Section 3 tree, Section 3.1, 5.1, 6.1 or 7.9, if this task changes them (CQ-12). If the coding agent can't edit the spec, list the edits under "Spec questions".>

**Watch out for:** <Known traps, one line each, e.g. "Map columns by header text, never by position (Section 11.2, Phase 9).">
<!-- Delete if there are none. -->

**Out of scope:** <What not to build here, e.g. "The other two integrations (their own tasks) and the reporting screen (Phase 6).">

**Done when:**
- <Checkable result, e.g. "The parser test passes against the committed fixture, including the page's own update time.">
- <Checkable result.>
- Every gate step in Section 11.1 passes, or is reported honestly as `BLOCKED` or `n/a (Phase N)` with the reason.

**Finish:** run the gate in order (`node scripts/gate.mjs`) and use the `phase-pr` skill. <"Open the PR now" | "Don't open the PR yet; part <y> comes next on this branch">. Report each gate step with its real result.

---

<!--
Example, filled in (a generic catalog feed parser):

## Prompt: Phase 3, part 3b-1 (Supplier catalog parser). Mid tier.

**Branch:** Continue on `phase-3`.

**Goal:** With `FEED_MODE=Live` and `Suppliers:acme:Enabled=true`, the sync worker imports catalog
items from the saved supplier HTML fixture with origin `Live`.

**Before you start:** `docs/data-sources.md` shows the supplier as Approved, and
`backend/App.Tests/Fixtures/supplier-a/` holds a saved page. If either is missing, stop and report BLOCKED.

**Read:** `SPEC.md` Section 0, then Sections 7.2, 7.6, 7.7, 5.2 and 8. **Use the skills:** `testing-patterns`.

**Requirements:** FR-12, NFR-11, CQ-01–CQ-07.

**Do:**
1. Write the parser test first against the committed fixture, covering SKU, unit price, currency and timestamp.
2. Implement the parser using the allowlisted HTML library (Section 4.2).
3. Register it behind `Suppliers:acme:Enabled`, default `false` (Section 7.7).
4. List the Section 3 tree additions under "Spec questions" (CQ-12).

**Watch out for:** Map columns by header text, never by column index, and reject pages missing required anchors.

**Out of scope:** Supplier B (part 3b-2) and the admin sync dashboard (Phase 5).

**Done when:**
- The parser test passes against the fixture, and a page missing required anchors fails cleanly instead of returning
  partial rows.
- No test touches the network.
- Every gate step in Section 11.1 passes, or is reported honestly.

**Finish:** run `node scripts/gate.mjs` and use the `phase-pr` skill. Don't open the PR yet; 3b-2 comes next.
-->
