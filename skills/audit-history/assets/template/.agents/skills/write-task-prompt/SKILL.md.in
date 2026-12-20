---
name: write-task-prompt
description: Write the prompt that hands one task to a coding agent (a phase part, a fix, or a spec pull request), in the project's standard shape. Use when planning a phase part, turning review findings into a follow-up task, or whenever a person or agent needs to brief an implementer. Not for doing the task itself.
---

# Writing a task prompt for a coding agent

Every task a coding agent gets should be briefed the same way, whether a person or a planning session wrote it. The prompt **points** at the specification instead of restating it. The rules stay in one place (`SPEC.md` and `docs/spec/`), and the prompt only says which of them apply and what "done" means.

Copy `assets/task-prompt.md`, fill every field, and delete the guidance comments. Save it under `docs/prompts/` (for example `docs/prompts/phase-9.md`, one heading per part). That folder is excluded from git locally, because prompts are working notes; anything that has to last goes into the specification.

## 1. Gather before writing
| Field | Where to find it |
|---|---|
| Phase, part and model level | Section 11.2 (phase order and the model-level table) |
| Requirement IDs | Section 2 (FR, NFR, UX, UC) and Section 11.5 (CQ) |
| Sections to read | The reading map in `SPEC.md`, narrowed to this task |
| Skills to use | The reading map and Section 11.4 |
| Files likely touched | The tree in Section 3 and the flow in Section 3.1 |
| What "done" means | The requirement's "Checked by" column, Section 8 or 10 test lists, and the phase's own Done-when line |
| Known traps | Section 15 (risks), review findings, earlier phase notes in `docs/phase-N.md` |
| Preconditions | Section 11.2 (for example, a phase that needs a third party's permission or saved test data) |

If a field can't be filled because the spec doesn't say, the task isn't ready: fix the specification first (Section 0), then write the prompt.

## 2. Rules for the prompt itself
- **One task per prompt.** A phase part, a fix or a spec PR, small enough to review in one sitting. Split anything larger and say which part comes next.
- **Point, don't paste.** Write "Section 7.4, step 6", not the rule's text. Quote the spec only for a trap that has bitten before, and keep the quote to one line.
- **Name the branch.** New phase: "Create `phase-N` from the latest `main`." Later part: "Continue on `phase-N`." Spec work: `spec/<topic>`.
- **Say what's out of scope**, especially work from a later part or phase that the agent might be tempted to start (Section 13).
- **Make "done" checkable.** Name the tests that must exist and pass, in plain words. "Works" or "looks good" isn't a criterion.
- **Say what to do when blocked.** Missing permission, missing fixture, no Docker, an ambiguous spec: stop that item, report it honestly (`BLOCKED`, with the reason), and carry on with the rest only if it doesn't depend on it.
- **Don't ask the coding agent to edit the specification by default.** Ask it to propose the exact edit under "Spec questions" in the PR. Only a prompt that names the edit and its sections authorizes it (Section 11.3).
- **Plan the review.** A phase's last part is its adversarial review (Section 11.2). Write that prompt for an agent that didn't build the phase.
- **Forms and new checks.** A form task names its validation rules and where submissions go (Section 9.4). A new check's task requires proof that it fails on bad input.
- **Test quality.** Name the fast-loop commands, require each new test to be seen failing first, and forbid tautological tests and mocking the code under test (Section 11.3).
- **Always end with the gate and the `phase-pr` skill.** Ask for real results per step (Section 11.1), and whether the PR opens now or after a later part.
- **Plain words, numbered steps.** One instruction per bullet, in the order the work should happen.

## 3. Check before sending
- [ ] Every section number exists (`node scripts/verify-spec-refs.mjs` checks the spec; check the prompt by eye against the index).
- [ ] Every requirement ID exists in Section 2 or 11.5.
- [ ] The model level matches Section 11.2's table.
- [ ] Preconditions are met, or the prompt says what to do if they aren't.
- [ ] Out-of-scope work is named.
- [ ] Done-when is a list of checkable tests or results.
- [ ] It ends with the gate, `phase-pr`, and where the PR stands.
- [ ] It is short: usually 20–60 lines. If it's longer, it's probably restating the spec or covering two tasks.
