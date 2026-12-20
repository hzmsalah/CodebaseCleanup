---
name: phase-pr
description: How to finish a phase or task. Run the verification gate in order, handle missing services honestly, check the specification still matches the code, and write the pull request description from the template. Use at the end of every task.
---

# Finishing a phase: gate and PR

The rules are in `SPEC.md` Section 11.1 (gate) and Section 11.3 (agent working rules). This skill is the routine.

## 1. Scope check
- Re-read the phase in Section 11.2. List what the phase requires and tick off what you built.
- Anything from Section 13 (roadmap) that slipped in must come out, except the current phase's own, already-specified work.
- If you had to deviate from the spec, write down the exact section and the reason. It goes in the PR under "Spec questions".

## 2. Run the gate in order, stop at the first failure, fix, and re-run
Use the exact commands in `AGENTS.md` and Section 11.1. `node scripts/gate.mjs` runs them all in order; it starts with:
```bash
node scripts/verify-spec-refs.mjs        # spec index, references and links
node scripts/check-line-length.mjs       # 120 characters
node scripts/check-secrets.mjs           # no secrets, .env files, keys or databases
node --test tests/tooling/*.test.mjs     # the gate's own scripts and tool settings
```
- Builds must have **0 warnings**. Don't suppress warnings unless the PR explains each one.
- For steps that weren't run because a service is missing, write `BLOCKED: <what's missing>`, e.g. `BLOCKED: no Docker daemon`. Never write "passed" for a step you didn't run.
- For parts the project doesn't have yet, write `n/a (Phase N)`.
- **CI:** once CI exists, the PR also reports the GitHub Actions run (link and result per job). If the repo isn't on GitHub yet, write `BLOCKED: repository not on GitHub`.
- Don't skip, delete, comment out or disable a failing test to get green. If a test is wrong, fix the test and explain why in the PR.

## 3. Self-review the diff
- No secrets, real keys, `.env` files or personal data in the diff or the fixtures, and nothing that points at a live database, host or account.
- No ratchet baseline went up (`lint-baseline.json`, the mutation minimum); one that went down is lowered in this PR.
- No new dependency outside the allowlist (Section 4). If one is truly needed, it goes under "Spec questions" instead.
- New user-facing strings exist in every supported language.
- The specification (`SPEC.md` and `docs/spec/`) still matches the code (Section 11.5, CQ-12): added, removed or renamed files are in the Section 3 tree, changed request paths in Section 3.1, new settings in Section 5.1, new routes in Section 6.1, schema changes in Section 7.9. If you can't edit the specification, list the exact edits under "Spec questions".
- The code you touched meets the readability rules (Section 11.5).

## 4. The review part and the owner's audit
- **Before the PR is marked ready**, the phase gets an adversarial review by an agent that didn't write it (`adversarial-review` skill, Section 11.3). Its findings become a new part on the same branch; the PR stays a draft until the review says "ready".
- **The owner reads these diffs personally**, whatever the review says. List them in the PR under "Reviewer notes":
  - database migrations and seed changes;
  - authentication, authorization and tenant or ownership filters;
  - anything that writes shared state: balances, counters, versioned documents, status changes;
  - outbound calls, webhooks and payments;
  - workflows and deployment files;
  - `scripts/audit-exceptions.json` and any baseline file.
- **Reading a workflow file:**
  - Nothing hides a failure: no `continue-on-error`, no `|| true`, and no `if:` that skips a real check.
  - Every gate command runs.
  - Permissions stay read-only, actions are pinned to full SHAs, checkout has `persist-credentials: false`, and every job has a timeout.
  - Secrets and `pull_request_target` appear only where the spec allows them.
- **Open the log of any new CI job.** Green only proves the job didn't fail. A security audit that couldn't read its data can also pass, so confirm it reports a real result for each project.
- **Then the owner tries the running site,** and the specification map gets its update (Section 11.2).

## 5. Write the PR
Use `assets/pr-template.md`. Fill in every section; write "None" rather than deleting a section.

## 6. Commits
- Small, focused commits with imperative subjects that say what changed; the body says why.
- Commit lockfile changes together with the dependency change.
