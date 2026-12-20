## Phase / part
<!-- e.g. "Phase 2, part a — Domain model and core rules" (SPEC.md Section 11.2) -->

## What changed
<!-- Bullet list of what was built or fixed, in plain words. Link spec sections. -->

## Requirements covered
<!-- Requirement IDs (Section 2, Section 11.5) this PR satisfies, and the tests that prove them. -->

## Verification gate (SPEC.md Section 11.1)
| Step | Command | Result |
|---|---|---|
| 0 | `node scripts/verify-spec-refs.mjs` | pass / fail |
| 0b | `node scripts/check-line-length.mjs` | pass / fail |
| 0c | `node scripts/check-secrets.mjs` | pass / fail |
| 0d | `node --test tests/tooling/*.test.mjs` | pass / fail (N tests) |
<!-- TEMPLATE: one row per gate step in AGENTS.md, e.g. Docker precheck, build, unit tests, integration tests (or BLOCKED: no Docker daemon), typecheck and lint, frontend tests, build with no API, smoke tests, docker compose, dependency audit. -->
| CI | GitHub Actions `ci.yml` (link the run) | green / red per job / BLOCKED: repository not on GitHub |

<!-- Paste the summary line of each command's real output below the table. -->

## Spec questions / proposed spec edits
<!-- Exact section, current text, proposed text, reason. "None" if none. -->

## Specification kept current
<!-- Which of the Section 3 tree, 3.1, 5.1, 6.1 and 7.9 this PR updated, or "No changes needed". -->

## Notes for the reviewer
<!-- Which model ran each part (Section 11.2). Copy that needs a native-speaker review, risky changes, data migrations, screenshots of UI (every language and theme, phone and desktop). -->
