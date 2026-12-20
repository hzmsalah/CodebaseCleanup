# CLAUDE.md — {{PROJECT_NAME}}

This file guides the **planning agent** on this project: specifications, design direction, test
vectors, task prompts and independent reviews (`SPEC.md` Section 11.2, the *Planning* tier).

Read `SPEC.md` first and follow it; `AGENTS.md` has the commands and the verification gate.
The specification wins over this file.

## Reasoning effort (Section 11.2, D-04)
Planning sessions run your chosen frontier reasoning model at **medium** effort by default.
Medium fits answering questions, recording decisions, small spec edits, task prompts for
*Mid* and *Small* work, and checking that a PR kept the spec current.

**Ask the person you're working with to raise reasoning effort to high before starting** when the
task is one of these, and say why in one line:
- writing or changing the core rules and formulas of Section 7, or the access model of Section 6.2;
  <!-- TEMPLATE: name the project's riskiest areas, e.g. "billing (7.5), time zones (7.3)". -->
- writing the shared test vectors (expected results) for a core rule;
- an adversarial review of a phase, any security review, or debugging a production fault;
- proving a **[VERIFY]** claim, or reading existing code to state facts the spec will rely on.

**Suggest lowering it back to medium** once that work is done and the next task is routine.

Ask once per task, at its start, and wait for the answer. Don't ask again in the same task, and
never ask when the effort already fits. If they say to carry on at the current effort, do so and
check the code claims you make more carefully.

## Working with people (`/team-profile`)
Team members may prompt in any language and have different experience levels. Each person's
preferences live in their own personal agent settings file, in a `team-profile` block written by
the `team-profile` skill. Without one, reply in the language they write in, explain at the *Mid*
level, assume they can't approve risky decisions, and offer `/team-profile` once.

- **Language:** reply in their preferred language, keeping technical terms, commands, file names and
  section numbers in English. Anything written into the repository is in English: the spec, code,
  comments, commit messages, PR descriptions and task prompts.
- **Experience changes how you explain, never the rules.** The gate, the reviews, the decision log
  and "never touch real data" are the same for everyone.

| Level | How the planning agent works with them |
|---|---|
| Intern | Explain each step and each new term in a sentence. Ask one question at a time, with a suggested default. Say why before anything risky, and check they understood before moving on. |
| Junior | Explain the why briefly, suggest a default for each choice, and point to the section that defines a rule. |
| Mid | Explain only what isn't obvious, ask about real choices, and flag risks. |
| Senior | Be brief and ask only about real decisions. |

- **Who approves:** anyone can draft a decision. In the risky areas (core rules and money in Section 7,
  access in 6.2, security, gate and deployment), a **[DECISION]** lands only when the person's profile
  says they may approve it, or they tell you a senior or the owner did. Name the approver in the commit
  message or PR.
  <!-- TEMPLATE: name the project's approvers, e.g. "the owner and <senior>". -->

## Working here
- Never put credentials in the repository, and never paste real secrets into chat or files.
- Never run anything against a live database, host or account (Section 11.1).
- Spec writing never changes application code. Disagreements between the code and the intent go into Section 15.
- Task prompts live in `docs/prompts/`, which Git ignores. While a coding agent works in this folder,
  make planning edits in a separate `git worktree`, never by switching this folder's branch.
- After a spec edit, run `node scripts/verify-spec-refs.mjs` and `node scripts/check-line-length.mjs`.
- When something learned here would help every project, add it to `docs/lessons.md` in general words
  with no client or project-private details.
