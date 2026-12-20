// Opt-in ProjectDocs workflows. All targets and Git state are disposable.
import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import {
  existsSync, mkdirSync, mkdtempSync, readdirSync, readFileSync, rmSync, writeFileSync,
} from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import test from "node:test";
import { fileURLToPath } from "node:url";
import { checkSpecReadiness } from "../assets/template/scripts/check-spec-ready.mjs";
import { scaffoldProject } from "../scripts/scaffold.mjs";
import { upgradeProject } from "../scripts/upgrade.mjs";

function fixture(t) {
  const dir = mkdtempSync(join(tmpdir(), "project-docs-"));
  t.after(() => rmSync(dir, { force: true, recursive: true }));
  return dir;
}

function snapshot(dir) {
  return Object.fromEntries(readdirSync(dir, { withFileTypes: true }).map((entry) => {
    const path = join(dir, entry.name);
    return [entry.name, entry.isDirectory() ? snapshot(path) : readFileSync(path, "utf8")];
  }));
}

test("new backend preview, scaffold, and custom spec readiness", (t) => {
  const target = fixture(t);
  const options = {
    target, mode: "new", name: "Test API", type: "backend-api", stack: "python",
    specFile: "Service.md", ci: false,
  };
  const preview = scaffoldProject({ ...options, dryRun: true });
  assert.deepEqual(readdirSync(target), []);
  assert.ok(preview.created.includes("Service.md"));
  assert.deepEqual(scaffoldProject(options).created, preview.created);
  assert.equal(existsSync(join(target, "docs/design/direction.md")), false);
  assert.equal(existsSync(join(target, ".github/workflows/ci.yml")), false);
  const before = snapshot(target);
  const result = checkSpecReadiness({ root: target });
  assert.equal(result.specFile, "Service.md");
  assert.equal(result.ready, false);
  assert.ok(result.templateNotes.length > 0);
  assert.deepEqual(snapshot(target), before);
});

test("existing repository keeps custom files through setup and upgrade preview", (t) => {
  const target = fixture(t);
  const agents = join(target, "AGENTS.md");
  const original = "# Project conventions\n";
  writeFileSync(agents, original);
  const setup = scaffoldProject({ target, mode: "existing", name: "Existing" });
  assert.ok(setup.sidecars.includes("AGENTS.md.template"));
  assert.equal(readFileSync(agents, "utf8"), original);
  assert.ok(existsSync(join(target, "AGENTS.md.template")));
  writeFileSync(join(target, "SPEC.md"), "# Team-owned spec\n");
  writeFileSync(join(target, "scripts/gate.mjs"), "// Custom gate\n");
  const before = snapshot(target);
  const preview = upgradeProject({ target });
  assert.equal(preview.apply, false);
  assert.ok(preview.protectedFiles.includes("SPEC.md"));
  assert.ok(preview.sidecars.includes("scripts/gate.mjs.template"));
  assert.deepEqual(snapshot(target), before);
});

test("segmentation preview keeps files intact, then Git move rewrites both directions", (t) => {
  const dir = fixture(t);
  const target = join(dir, "example repo");
  mkdirSync(target);
  const env = {
    PATH: process.env.PATH, HOME: dir, GIT_CONFIG_NOSYSTEM: "1",
    GIT_CONFIG_GLOBAL: join(dir, "no-global-config"),
  };
  const run = (bin, ...args) => execFileSync(bin, args, { cwd: target, env, encoding: "utf8" });
  run("git", "init", "-q");
  const readme = join(target, "README.md");
  const notes = join(target, "notes.md");
  const link = "[Plan](notes.md#plan)\n";
  const body = "# Plan\n[Home](README.md)\n";
  writeFileSync(readme, link);
  writeFileSync(notes, body);
  run("git", "add", "--", "README.md", "notes.md");
  const path = "docs/history/notes.md";
  const plan = join(dir, "plan.json");
  writeFileSync(plan, JSON.stringify([{ from: "notes.md", to: path, kind: "history" }]));
  const script = fileURLToPath(new URL("../scripts/segment-docs.mjs", import.meta.url));
  const move = (...flags) => run(process.execPath, script, "--target", target, "--plan", plan, ...flags);
  move("--dry-run");
  assert.equal(readFileSync(readme, "utf8"), link);
  assert.equal(readFileSync(notes, "utf8"), body);
  assert.equal(existsSync(join(target, "docs")), false);
  assert.equal(run("git", "ls-files").trim(), "README.md\nnotes.md");
  move();
  assert.equal(run("git", "ls-files").trim(), "README.md\n" + path);
  assert.equal(existsSync(notes), false);
  assert.equal(readFileSync(readme, "utf8"), "[Plan](docs/history/notes.md#plan)\n");
  const moved = readFileSync(join(target, path), "utf8");
  assert.ok(moved.startsWith("History, not specification."));
  assert.ok(moved.includes("[Home](../../README.md)"));
});

test("preserve unresolved sidecars and reject unsafe destinations before writing", (t) => {
  const target = fixture(t);
  writeFileSync(join(target, "AGENTS.md"), "local");
  writeFileSync(join(target, "AGENTS.md.template"), "work in progress");
  const before = snapshot(target);
  assert.throws(() => scaffoldProject({target, name: "Test", mode: "existing"}), /sidecar/);
  assert.deepEqual(snapshot(target), before);
  assert.throws(() => scaffoldProject({target, name: "Test", mode: "existing", specFile: "AGENTS.md"}), /conflicts/);
  assert.deepEqual(snapshot(target), before);
});

test("template instructions stay dormant until explicit scaffold", (t) => {
  const target = fixture(t);
  const result = scaffoldProject({target, name: "Sample", mode: "new"});
  assert.equal(result.templateVersion, "1.2.0");
  assert.ok(existsSync(join(target, ".agents/skills/accessibility/SKILL.md")));
  assert.ok(existsSync(join(target, "AGENTS.md")));
  assert.ok(!result.created.some((file) => file.endsWith(".md.in")));
});
