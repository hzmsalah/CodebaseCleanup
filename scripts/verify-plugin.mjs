#!/usr/bin/env node
// Standalone verification script for Project Audit Skill.
// Validates plugin manifests, agentskills.io SKILL.md compliance, markdown
// link integrity, and end-to-end smoke tests for scripts/inventory.mjs using
// Node.js built-ins only.
import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import { existsSync, mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const root = resolve(dirname(fileURLToPath(import.meta.url)), "..");
const skillDir = join(root, "skills", "codebase-cleanup-audit");
const inventoryScript = join(skillDir, "scripts", "inventory.mjs");

function run(command, args, cwd) {
  const result = spawnSync(command, args, { cwd, encoding: "utf8" });
  assert.ifError(result.error);
  return result;
}

function initGit(dir) {
  assert.equal(run("git", ["init", "--initial-branch=main"], dir).status, 0);
  assert.equal(run("git", ["config", "user.email", "ci@example.invalid"], dir).status, 0);
  assert.equal(run("git", ["config", "user.name", "Plugin CI"], dir).status, 0);
  assert.equal(run("git", ["config", "core.autocrlf", "false"], dir).status, 0);
}

function parseFrontmatter(markdown) {
  const match = markdown.match(/^---\r?\n([\s\S]*?)\r?\n---\r?\n/);
  assert.ok(match, "SKILL.md is missing valid YAML frontmatter delimiters");
  const lines = match[1].split(/\r?\n/);
  const data = {};
  let currentKey = null;
  let foldedLines = null;
  let inMapKey = null;

  function flushFolded() {
    if (currentKey && foldedLines) {
      data[currentKey] = foldedLines.join(" ").trim();
      currentKey = null;
      foldedLines = null;
    }
  }

  for (const rawLine of lines) {
    if (!rawLine.trim()) continue;
    const isIndented = /^\s+/.test(rawLine);

    if (foldedLines && isIndented) {
      foldedLines.push(rawLine.trim());
      continue;
    }
    flushFolded();

    if (inMapKey && isIndented) {
      const subMatch = rawLine.trim().match(/^([A-Za-z0-9_-]+):\s*(.*)$/);
      assert.ok(subMatch, `Invalid nested YAML line: ${rawLine}`);
      data[inMapKey][subMatch[1]] = subMatch[2].replace(/^["']|["']$/g, "").trim();
      continue;
    }
    inMapKey = null;

    const topMatch = rawLine.match(/^([A-Za-z0-9_-]+):\s*(.*)$/);
    assert.ok(topMatch, `Invalid top-level YAML line: ${rawLine}`);
    const [, key, rawVal] = topMatch;
    const val = rawVal.trim();
    if (val === ">-" || val === ">" || val === "|-" || val === "|") {
      currentKey = key;
      foldedLines = [];
    } else if (val === "") {
      inMapKey = key;
      data[key] = {};
    } else {
      data[key] = val.replace(/^["']|["']$/g, "");
    }
  }
  flushFolded();
  return data;
}

function stripCodeFences(markdown) {
  return markdown.replace(/^```[\s\S]*?^```/gm, "");
}

function verifyRelativeLinks(filePath) {
  const content = stripCodeFences(readFileSync(filePath, "utf8"));
  const baseDir = dirname(filePath);
  const linkRegex = /\[[^\]]*\]\(([^)]+)\)/g;
  for (const match of content.matchAll(linkRegex)) {
    const rawTarget = match[1].trim();
    if (
      rawTarget.startsWith("http://") ||
      rawTarget.startsWith("https://") ||
      rawTarget.startsWith("mailto:") ||
      rawTarget.startsWith("#")
    ) {
      continue;
    }
    const cleanTarget = rawTarget.split("#")[0].trim();
    if (!cleanTarget) continue;
    const resolved = resolve(baseDir, cleanTarget);
    assert.ok(
      existsSync(resolved),
      `Broken relative link in ${filePath}: "${rawTarget}" -> ${resolved}`,
    );
  }
}

// 1. Validate plugin manifests, logo, docs, and required files.
const agy = JSON.parse(readFileSync(join(root, ".antigravity-plugin", "plugin.json"), "utf8"));
const claude = JSON.parse(readFileSync(join(root, ".claude-plugin", "plugin.json"), "utf8"));

const ALLOWED_AGY_FIELDS = new Set([
  "name",
  "displayName",
  "version",
  "description",
  "author",
  "homepage",
  "repository",
  "logo",
  "suggestedPrompts",
  "disabled",
]);
for (const key of Object.keys(agy)) {
  assert.ok(ALLOWED_AGY_FIELDS.has(key), `Unexpected Antigravity plugin.json field: ${key}`);
}

assert.equal(agy.name, "codebase-cleanup-audit");
assert.equal(claude.name, "codebase-cleanup-audit");
assert.equal(agy.version, claude.version);
assert.match(agy.version, /^\d+\.\d+\.\d+$/, `Release version should be clean semver: ${agy.version}`);
assert.equal(agy.repository, "https://github.com/hzmsalah/CodebaseCleanup");
assert.equal(claude.repository, agy.repository);
assert.equal(agy.homepage, agy.repository);
assert.equal(claude.homepage, agy.repository);
assert.ok(agy.author?.name);
assert.deepEqual(claude.author, agy.author);
assert.ok(Array.isArray(agy.suggestedPrompts) && agy.suggestedPrompts.length === 3);
for (const prompt of agy.suggestedPrompts) {
  assert.ok(typeof prompt === "string" && prompt.trim().length > 10);
}

const logoPath = join(root, agy.logo);
assert.ok(existsSync(logoPath), `Missing logo: ${agy.logo}`);
assert.match(readFileSync(logoPath, "utf8").trim(), /^<svg[\s>]/);

for (const rel of [
  "install.py",
  "AUTHORS.md",
  "examples/routes.json",
  "skills/codebase-cleanup-audit/agents/openai.yaml",
  "LICENSE",
  "README.md",
  "USE-CASES.md",
  "skills/codebase-cleanup-audit/SKILL.md",
  "skills/codebase-cleanup-audit/references/lane-checklists.md",
  "skills/codebase-cleanup-audit/references/report-template.md",
  "skills/codebase-cleanup-audit/scripts/inventory.mjs",
  "skills/codebase-cleanup-audit/scripts/api_window.py",
  "skills/codebase-cleanup-audit/scripts/host_sample.py",
  "skills/codebase-cleanup-audit/scripts/compare_windows.py",
  "skills/codebase-cleanup-audit/scripts/review_history.py",
  "skills/codebase-cleanup-audit/scripts/history_xlsx.py",
  "skills/codebase-cleanup-audit/scripts/history_excel.py",
  "skills/codebase-cleanup-audit/scripts/summary_view.py",
  "skills/codebase-cleanup-audit/scripts/android_vitals.py",
  "skills/codebase-cleanup-audit/scripts/project_docs.py",
  "skills/codebase-cleanup-audit/scripts/project-docs.mjs",
  "skills/codebase-cleanup-audit/scripts/inspect-repo.mjs",
  "skills/codebase-cleanup-audit/scripts/scaffold.mjs",
  "skills/codebase-cleanup-audit/scripts/segment-docs.mjs",
  "skills/codebase-cleanup-audit/scripts/upgrade.mjs",
  "skills/codebase-cleanup-audit/references/web-guidance.md",
  "skills/codebase-cleanup-audit/references/android-vitals.md",
  "skills/codebase-cleanup-audit/references/team-profile.md",
  "skills/codebase-cleanup-audit/references/project-spec.md",
  "skills/codebase-cleanup-audit/LICENSE-ProjectDocs",
  "skills/codebase-cleanup-audit/assets/template/AGENTS.md.in",
  "skills/codebase-cleanup-audit/assets/template/.github/workflows/ci.yml",
  "skills/codebase-cleanup-audit/assets/template/.agents/skills/accessibility/SKILL.md.in",
  "skills/codebase-cleanup-audit/references/review-history.md",
  "skills/codebase-cleanup-audit/references/api-server-performance.md",
  "skills/codebase-cleanup-audit/references/sql-server.md",
  "skills/codebase-cleanup-audit/references/query-store.sql",
  "USAGE-AR.md",
  "examples/before.json",
  "examples/after.json",
]) {
  const abs = join(root, rel);
  assert.ok(existsSync(abs), `Missing required file: ${rel}`);
  assert.ok(readFileSync(abs, "utf8").trim().length > 0, `Empty required file: ${rel}`);
}

for (const example of ["examples/before.json", "examples/after.json", "examples/routes.json"]) {
  const parsed = JSON.parse(readFileSync(join(root, example), "utf8"));
  assert.ok(parsed && typeof parsed === "object", `Invalid JSON fixture: ${example}`);
}

// 2. Validate SKILL.md against agentskills.io spec and cross-agent portability.
const skillMdPath = join(skillDir, "SKILL.md");
const skillMd = readFileSync(skillMdPath, "utf8");
const fm = parseFrontmatter(skillMd);

assert.equal(fm.name, "codebase-cleanup-audit");
assert.match(fm.name, /^[a-z0-9]+(?:-[a-z0-9]+)*$/);
assert.ok(fm.name.length <= 64);
assert.ok(typeof fm.description === "string" && fm.description.length > 40);
assert.ok(fm.description.length <= 1024, `description too long: ${fm.description.length}`);
assert.ok(typeof fm.compatibility === "string" && fm.compatibility.length <= 500);
assert.equal(fm.license, "MIT");
assert.equal(fm.metadata?.version, agy.version);

const FORBIDDEN_HARNESS_TERMS = [
  "RequestFeedback",
  "UserFacing",
  "research subagent",
  "update_steps",
  "ask_question",
];
for (const term of FORBIDDEN_HARNESS_TERMS) {
  assert.ok(!skillMd.includes(term), `Antigravity-only term leaked into SKILL.md: ${term}`);
}
assert.match(skillMd, /review_history\.py start/);
assert.match(skillMd, /Quick Mode/i);
assert.match(skillMd, /Falsification Pass/i);
assert.match(skillMd, /git status --porcelain/);

// 3. Validate all relative links in core Markdown documents.
for (const mdFile of [join(root, "README.md"), join(root, "USE-CASES.md"), skillMdPath]) {
  verifyRelativeLinks(mdFile);
}

for (const name of [
  "review-history",
  "project-spec",
  "web-guidance",
  "android-vitals",
  "api-server-performance",
  "sql-server",
  "lane-checklists",
  "report-template",
]) {
  verifyRelativeLinks(join(skillDir, "references", name + ".md"));
}
verifyRelativeLinks(join(root, "USAGE-AR.md"));
verifyRelativeLinks(join(root, "AUTHORS.md"));
const docTest = run(process.execPath, ["--test", join(skillDir, "tests", "project-docs.test.mjs")], root);
assert.equal(docTest.status, 0, docTest.stdout + docTest.stderr);

// 4. End-to-end smoke tests for skills/codebase-cleanup-audit/scripts/inventory.mjs.
const work = mkdtempSync(join(tmpdir(), "cleanup-audit-verify-"));
try {
  // Fixture 1: Full-stack TS/React + CSS + lockfile + binary + dist + dirty file.
  const webDir = join(work, "web-app");
  mkdirSync(join(webDir, "src", "server"), { recursive: true });
  mkdirSync(join(webDir, "src", "admin"), { recursive: true });
  mkdirSync(join(webDir, "src", "styles"), { recursive: true });
  mkdirSync(join(webDir, "assets"), { recursive: true });
  mkdirSync(join(webDir, "dist"), { recursive: true });
  initGit(webDir);

  writeFileSync(
    join(webDir, "package.json"),
    JSON.stringify(
      {
        name: "sample-web",
        dependencies: { react: "^19.0.0", express: "^5.0.0" },
        devDependencies: {
          typescript: "^5.8.0",
          eslint: "^9.0.0",
          knip: "^5.0.0",
          tailwindcss: "^4.0.0",
          vitest: "^3.0.0",
        },
      },
      null,
      2,
    ),
  );
  writeFileSync(
    join(webDir, "src", "server", "orders.ts"),
    Array.from({ length: 30 }, (_, i) => `export const line${i} = ${i};`).join("\n") + "\n",
  );
  writeFileSync(
    join(webDir, "src", "admin", "ProductToggle.tsx"),
    Array.from({ length: 15 }, (_, i) => `// toggle ${i}`).join("\n") + "\n",
  );
  writeFileSync(
    join(webDir, "src", "styles", "app.css"),
    Array.from({ length: 10 }, (_, i) => `.c${i} { color: red; }`).join("\n") + "\n",
  );
  writeFileSync(join(webDir, "SPEC.md"), "# Spec\n");
  writeFileSync(join(webDir, "package-lock.json"), "{}\n");
  writeFileSync(join(webDir, "dist", "bundle.js"), "console.log(1);\n");
  writeFileSync(join(webDir, "assets", "fake.bin"), Buffer.from([0x89, 0x50, 0x00, 0x47]));

  assert.equal(run("git", ["add", "-f", "."], webDir).status, 0);
  assert.equal(run("git", ["commit", "-m", "Init web fixture"], webDir).status, 0);

  // Add dirty untracked file and snapshot status before running inventory.mjs.
  writeFileSync(join(webDir, "WIP.txt"), "untracked\n");
  const statusBefore = run("git", ["status", "--porcelain"], webDir).stdout;

  const webJsonRes = run(process.execPath, [inventoryScript, "--target", webDir, "--json"], root);
  assert.equal(webJsonRes.status, 0, webJsonRes.stderr);
  const webReport = JSON.parse(webJsonRes.stdout);

  assert.equal(webReport.mode, "thorough");
  assert.equal(webReport.git.clean, false);
  assert.equal(webReport.git.dirtyCount, 1);
  assert.equal(webReport.totals.sourceFiles, 5);
  assert.equal(webReport.totals.exclusionCounts.lockfile, 1);
  assert.equal(webReport.totals.exclusionCounts.excludedDir, 1);
  assert.equal(webReport.totals.exclusionCounts.binaryContent, 1);
  assert.equal(webReport.largestFiles[0].path, "src/server/orders.ts");
  assert.equal(webReport.largestFiles[0].lines, 30);
  assert.ok(webReport.detected.analyzers.includes("tsc --noEmit"));
  assert.ok(webReport.detected.analyzers.includes("eslint"));
  assert.ok(webReport.detected.analyzers.includes("knip"));
  assert.ok(webReport.detected.testRunners.includes("vitest"));
  assert.ok(webReport.detected.governingDocs.includes("SPEC.md"));
  for (const sec of ["A", "B", "C", "D", "F"]) {
    assert.ok(webReport.detected.checklistSections.includes(sec), `Missing section ${sec}`);
  }

  // Verify Markdown output also succeeds and repo stayed untouched.
  const webMdRes = run(process.execPath, [inventoryScript, "--target", webDir], root);
  assert.equal(webMdRes.status, 0, webMdRes.stderr);
  assert.match(webMdRes.stdout, /# Stage 0 Repository Inventory/);
  const statusAfter = run("git", ["status", "--porcelain"], webDir).stdout;
  assert.equal(statusAfter, statusBefore, "inventory.mjs mutated the target repository!");

  // Fixture 2: Pure Python backend API with GitHub Actions workflow.
  const pyDir = join(work, "py-api");
  mkdirSync(join(pyDir, "app"), { recursive: true });
  mkdirSync(join(pyDir, ".github", "workflows"), { recursive: true });
  initGit(pyDir);
  writeFileSync(
    join(pyDir, "pyproject.toml"),
    '[project]\nname = "billing"\ndependencies = ["fastapi"]\n[tool.ruff]\n[tool.mypy]\n[tool.pytest]\n',
  );
  writeFileSync(join(pyDir, "app", "main.py"), "def ping():\n    return 'ok'\n");
  writeFileSync(join(pyDir, ".github", "workflows", "ci.yml"), "name: CI\n");
  assert.equal(run("git", ["add", "."], pyDir).status, 0);
  assert.equal(run("git", ["commit", "-m", "Init python fixture"], pyDir).status, 0);

  const pyRes = run(process.execPath, [inventoryScript, "--target", pyDir, "--json"], root);
  assert.equal(pyRes.status, 0, pyRes.stderr);
  const pyReport = JSON.parse(pyRes.stdout);
  assert.ok(pyReport.detected.stacks.includes("python"));
  assert.ok(pyReport.detected.stacks.includes("fastapi"));
  assert.ok(pyReport.detected.analyzers.includes("ruff"));
  assert.ok(pyReport.detected.analyzers.includes("mypy"));
  assert.ok(pyReport.detected.testRunners.includes("pytest"));
  assert.ok(pyReport.detected.checklistSections.includes("A"));
  assert.ok(pyReport.detected.checklistSections.includes("E"));
  assert.ok(pyReport.detected.checklistSections.includes("F"));
  assert.ok(!pyReport.detected.checklistSections.includes("B"));
  assert.ok(
    !pyReport.detected.checklistSections.includes("C"),
    ".github/workflows/ should not trigger Section C stateful workflows",
  );
  assert.ok(!pyReport.detected.checklistSections.includes("D"));

  // Fixture 3: Scoped polyglot monorepo + large-threshold trigger.
  const monoDir = join(work, "monorepo");
  mkdirSync(join(monoDir, "apps", "web"), { recursive: true });
  mkdirSync(join(monoDir, "packages", "billing"), { recursive: true });
  initGit(monoDir);
  writeFileSync(
    join(monoDir, "package.json"),
    JSON.stringify({ dependencies: { react: "^19.0.0", tailwindcss: "^4.0.0" } }),
  );
  writeFileSync(join(monoDir, "apps", "web", "App.tsx"), "export const App = () => null;\n");
  writeFileSync(
    join(monoDir, "packages", "billing", "pyproject.toml"),
    '[project]\nname = "billing"\n[tool.ruff]\n[tool.pytest]\n',
  );
  writeFileSync(join(monoDir, "packages", "billing", "api.py"), "x = 1\ny = 2\n");
  writeFileSync(join(monoDir, "packages", "billing", "retry.py"), "z = 3\n");
  assert.equal(run("git", ["add", "."], monoDir).status, 0);
  assert.equal(run("git", ["commit", "-m", "Init monorepo"], monoDir).status, 0);

  const scopeRes = run(
    process.execPath,
    [
      inventoryScript,
      "--target",
      monoDir,
      "--scope",
      "packages/billing",
      "--large-threshold",
      "2",
      "--json",
    ],
    root,
  );
  assert.equal(scopeRes.status, 0, scopeRes.stderr);
  const scopeReport = JSON.parse(scopeRes.stdout);
  assert.equal(scopeReport.scope, "packages/billing");
  assert.equal(scopeReport.totals.sourceFiles, 3);
  assert.equal(scopeReport.largeRepo, true);
  assert.ok(scopeReport.detected.stacks.includes("python"));
  assert.ok(
    !scopeReport.detected.stacks.includes("react"),
    "Root React stack should not leak into Python-only scope",
  );

  // Fixture 4: Quick Mode (--quick) on unborn HEAD + multi-commit churn ranking.
  const quickDir = join(work, "quick-repo");
  mkdirSync(join(quickDir, "src"), { recursive: true });
  initGit(quickDir);
  writeFileSync(join(quickDir, "src", "hot.js"), "export const v = 1;\n");
  writeFileSync(join(quickDir, "src", "cold.js"), "export const c = 1;\n");
  assert.equal(run("git", ["add", "."], quickDir).status, 0);

  // 4a: Unborn HEAD (staged, zero commits yet).
  const unbornRes = run(
    process.execPath,
    [inventoryScript, "--target", quickDir, "--quick", "--json"],
    root,
  );
  assert.equal(unbornRes.status, 0, unbornRes.stderr);
  const unbornReport = JSON.parse(unbornRes.stdout);
  assert.equal(unbornReport.mode, "quick");
  assert.equal(unbornReport.git.hasCommits, false);
  assert.equal(unbornReport.recentHotspots.length, 0);

  // 4b: Multiple commits to verify churn hotspot ranking.
  assert.equal(run("git", ["commit", "-m", "c1"], quickDir).status, 0);
  writeFileSync(join(quickDir, "src", "hot.js"), "export const v = 2;\n");
  assert.equal(run("git", ["commit", "-am", "c2"], quickDir).status, 0);
  writeFileSync(join(quickDir, "src", "hot.js"), "export const v = 3;\n");
  assert.equal(run("git", ["commit", "-am", "c3"], quickDir).status, 0);

  const quickRes = run(
    process.execPath,
    [inventoryScript, "--target", quickDir, "--quick", "--json"],
    root,
  );
  assert.equal(quickRes.status, 0, quickRes.stderr);
  const quickReport = JSON.parse(quickRes.stdout);
  assert.equal(quickReport.mode, "quick");
  assert.equal(quickReport.git.hasCommits, true);
  assert.equal(quickReport.recentHotspots[0].path, "src/hot.js");
  assert.equal(quickReport.recentHotspots[0].touches, 3);

  // Fixture 5: Reject path traversal in --scope.
  const badScope = run(
    process.execPath,
    [inventoryScript, "--target", quickDir, "--scope", "../escape"],
    root,
  );
  assert.equal(badScope.status, 2);
} finally {
  rmSync(work, { recursive: true, force: true });
}

console.log(`Plugin verification OK (codebase-cleanup-audit v${agy.version}).`);
