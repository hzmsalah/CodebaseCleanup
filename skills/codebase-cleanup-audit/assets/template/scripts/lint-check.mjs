// A lint baseline for an existing project (Section 11.3, "Checks start as ratchets"): the code already has lint
// errors, so the gate can't demand zero yet. Instead, no file may have more errors than its count in
// `scripts/lint-baseline.json`, and a file not listed may have none. Counts only go down: when you fix errors,
// lower the count in the same change. When every count is zero, delete the baseline and this script, and make the
// plain lint command the gate step.
//
//   node scripts/lint-check.mjs           check against the baseline
//   node scripts/lint-check.mjs --init    write the baseline from today's errors (once, when adopting the template)
import { execFileSync, spawnSync } from "node:child_process";
import { existsSync, readFileSync, writeFileSync } from "node:fs";
import { relative, sep } from "node:path";

// TEMPLATE: the project's ESLint command, printing JSON. Run from the repository root.
const lintCommand = "npm --prefix frontend exec -- eslint . --format json";
const baselinePath = "scripts/lint-baseline.json";

// The command is a fixed string in this file, so running it through the shell is safe and works on Windows.
const lint = spawnSync(lintCommand, { shell: true, encoding: "utf8", maxBuffer: 64 * 1024 * 1024 });
if (![0, 1].includes(lint.status)) throw new Error(`ESLint failed to run (exit ${lint.status}): ${lint.stderr}`);
const errorsByFile = {};
for (const report of JSON.parse(lint.stdout)) {
  const file = relative(process.cwd(), report.filePath).split(sep).join("/");
  if (report.errorCount > 0) errorsByFile[file] = report.errorCount;
}

if (process.argv.includes("--init")) {
  if (existsSync(baselinePath)) throw new Error(`${baselinePath} exists; lower its counts by hand instead.`);
  writeFileSync(baselinePath, `${JSON.stringify(errorsByFile, null, 2)}\n`);
  console.log(`Wrote ${baselinePath}: ${Object.keys(errorsByFile).length} files with errors.`);
  process.exit(0);
}

const baseline = JSON.parse(readFileSync(baselinePath, "utf8"));
const problems = [];

// A baseline count may never go up. Compare with main's copy, when main has one.
const mainRef = execFileSync("git", ["branch", "--list", "main"], { encoding: "utf8" }).trim() ? "main" : "origin/main";
const onMain = spawnSync("git", ["show", `${mainRef}:${baselinePath}`], { encoding: "utf8" });
const mainBaseline = onMain.status === 0 ? JSON.parse(onMain.stdout) : null;
for (const [file, count] of Object.entries(baseline)) {
  if (mainBaseline && count > (mainBaseline[file] ?? 0)) problems.push(`${file}: baseline raised above main's`);
}

for (const file of new Set([...Object.keys(baseline), ...Object.keys(errorsByFile)])) {
  const allowed = baseline[file] ?? 0;
  const actual = errorsByFile[file] ?? 0;
  if (actual > allowed) problems.push(`${file}: ${actual} lint errors, baseline ${allowed}`);
  if (actual < allowed) problems.push(`${file}: now ${actual} errors; lower its baseline from ${allowed} (drop zeros)`);
}

const total = Object.values(errorsByFile).reduce((sum, count) => sum + count, 0);
if (problems.length) {
  console.error(problems.join("\n"));
  process.exitCode = 1;
}
console.log(`Lint: ${total} errors in ${Object.keys(errorsByFile).length} files; baseline lists ${
  Object.keys(baseline).length}.`);
