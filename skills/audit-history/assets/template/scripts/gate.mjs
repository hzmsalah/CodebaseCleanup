// The verification gate (Section 11.1) as one command: runs every step in order and stops at the first failure.
//
//   node scripts/gate.mjs
//
// Keep this list, AGENTS.md, Section 11.1 and the PR template in the same order. Each step is a name and the exact
// command a person would type. For a step that can't run here (no Docker, no test database), report it as BLOCKED
// in the PR rather than deleting it from this list.
import { spawnSync } from "node:child_process";

const steps = [
  ["0. Spec references", "node scripts/verify-spec-refs.mjs"],
  ["0b. Line length", "node scripts/check-line-length.mjs"],
  ["0c. Secrets and stray files", "node scripts/check-secrets.mjs"],
  ["0d. Gate tooling tests", "node --test tests/tooling/*.test.mjs"],
  // TEMPLATE: the project's gate steps, in the order of Section 11.1, e.g.
  // ["1. Backend build", "dotnet build backend/<Solution>.sln"],
  // ["2. Backend unit tests", "dotnet test backend/<Solution>.sln --filter \"Category!=Integration\""],
  // ["3. Frontend typecheck", "npm --prefix frontend run typecheck"],
  // ["4. Frontend lint", "npm --prefix frontend run lint"],
  // ["5. Frontend tests", "npm --prefix frontend test"],
  // ["6. Frontend build", "npm --prefix frontend run build"],
  // ["7. Dependency audit", "node scripts/audit-check.mjs npm frontend"],
];

for (const [name, command] of steps) {
  console.log(`\n=== ${name}: ${command}`);
  // The commands are fixed strings in this file, so running them through the shell is safe and works on Windows.
  const result = spawnSync(command, { shell: true, stdio: "inherit" });
  if (result.status !== 0) {
    console.error(`\nFAIL ${name} (${result.error?.message ?? result.signal ?? `exit ${result.status}`})`);
    process.exit(result.status || 1);
  }
  console.log(`PASS ${name}`);
}
console.log(`\nGate passed: ${steps.length} steps.`);
