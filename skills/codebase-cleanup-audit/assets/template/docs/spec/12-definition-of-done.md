> [{{PROJECT_NAME}} specification](../../SPEC.md) · Section 12. Section numbers are global; the index maps each one to its file.

## 12. Definition of Done (First Release)

These items cover the first release. Each later phase has its own Definition of Done in its detailed spec, and Section 13 has the launch checklist.

- [ ] Every row of the traceability table in Section 2 is backed by a passing automated test.
- [ ] Every core rule and formula in Section 7 is implemented and proven by the suites in Section 8.
- [ ] Each invariant of the core rules has a property-based test, and the core logic meets the mutation threshold in Section 11.3, with every surviving mutant killed or recorded as equivalent.
- [ ] The UI meets Sections 9.1–9.4 and the budget in 9.6 in every language and theme, and at 200% text size and zoom, with the requirements in Section 2.4 checked.
- [ ] **Usability check** (recommended; if the owner drops it, delete this item and say why in Section 15): the owner watched 3–5 people from the target audience try the main use cases (Section 2.3) on the release build, without helping them, following `docs/usability-test.md`. Where they got stuck is fixed, or recorded in Section 15 with the phase that fixes it. A few people find most of the problems that matter; more people mostly repeat them.
- [ ] Every gate step in Section 11.1 passes in CI. Steps that need Docker may be reported as `BLOCKED` locally, but never skipped silently.
<!-- TEMPLATE: add the project's own items, one per major capability, each checkable. -->
