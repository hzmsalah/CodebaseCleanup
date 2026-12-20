> [{{PROJECT_NAME}} specification](../../SPEC.md) · Section 15. Section numbers are global; the index maps each one to its file.

## 15. Risks, Assumptions & Open Questions
Kept current by whoever learns something new. An open question that gets answered becomes a decision (Section 14) or a requirement (Section 2), and its row here is closed with a pointer: its *Status* becomes, for example, "**Closed:** yes, D-12, Phase 3". In an existing project, problems found while writing the spec from the code are recorded here, not fixed (Section 0), and so are the starting baselines of checks that begin as ratchets (Section 11.3).

**Risks**

| # | Risk | Likelihood / impact | Mitigation | Owner |
|---|---|---|---|---|
| R-01 | A key or secret leaks | Low / high | Secrets only in environment variables; rotation steps in the runbook (Section 16) | Owner |
| R-02 | The server fails or data is lost | Low / high | Off-server backups and tested restores (Section 16) | Owner |
<!-- TEMPLATE: add the project's own risks from the brief and planning. -->

**Assumptions**
<!-- TEMPLATE: A-01, A-02…: things the design relies on that nobody has proven yet. -->
- A-01: …

**Open questions**

| # | Question | Blocks | Status | Decided by |
|---|---|---|---|---|
| Q-01 | <!-- TEMPLATE: start with the brief's open questions --> | | Open | Owner |

**UI audit (existing projects)**
<!-- TEMPLATE: delete this table for a new project. -->
While writing the spec from the code, compare the UI with Sections 9 and 2.4, including one pass at 200% text size and one at 200% zoom (D-15: pixel-sized tables look right at 100% and overlap at 150%), and record each difference here; the tokens and components that exist are recorded as **[FOUND]** in Sections 9.1 and 9.4. *Impact* is high when the difference blocks a task, fails accessibility or shows on every page. *Effort* is high when fixing it needs a new component or touches many files. The order follows from both:
- **High impact, low effort** goes into the quality pass first (README, "Applying it to an existing project").
- **High impact, high effort** gets its own phase in Section 13.
- **Low impact, low effort** is fixed when a change touches that file anyway.
- **Low impact, high effort** stays recorded, and is fixed only if something else makes it cheap.

| # | Where | Differs from | Impact | Effort | Plan |
|---|---|---|---|---|---|
| U-01 | <!-- e.g. every button --> | <!-- e.g. Section 9.1: focus ring is a box-shadow, so it disappears with forced colours --> | | | |
