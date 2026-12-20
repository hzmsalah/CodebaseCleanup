#!/usr/bin/env node
// Safely upgrades generic gate scripts and skills in an already-scaffolded repository.
// Reads `.project-spec.json` to preserve the project's type, stack, toggles and spec filename.
// Never overwrites project-owned specs (`SPEC.md`, `docs/**`) or customized configs/skills.
//
//   node scripts/upgrade.mjs --target <dir> [--apply] [--name "..."] [--type ...] [--stack ...]
import { localPath } from "./repo-paths.mjs";
import { existsSync, mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { basename, dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { parseArgs } from "node:util";
import {
  defaultTemplateDir,
  manifestFileName,
  renderTemplateFiles,
  resolveProfile,
} from "./scaffold.mjs";

// Pure drop-in scripts safe to refresh in place when --apply is passed.
// Customized scripts (check-secrets.mjs, gate.mjs, audit-exceptions.json) always use .template sidecars.
const directRefreshPaths = new Set([
  "scripts/verify-spec-refs.mjs",
  "scripts/check-line-length.mjs",
  "scripts/audit-check.mjs",
  "scripts/check-spec-ready.mjs",
  "scripts/lint-check.mjs",
]);

function normalizeText(content) {
  return content.replace(/\r\n/g, "\n");
}

function classifyPath(srcRel) {
  if (srcRel === manifestFileName) return "manifest";
  if (srcRel === "SPEC.md" || srcRel.startsWith("docs/")) return "protected";
  if (directRefreshPaths.has(srcRel) || srcRel.startsWith("tests/tooling/")) return "direct";
  return "sidecar";
}

function loadProjectConfig(targetDir, overrides) {
  const manifestPath = localPath(targetDir, manifestFileName);
  let stored = {};
  if (existsSync(manifestPath)) {
    stored = JSON.parse(readFileSync(manifestPath, "utf8"));
  }
  const mode = overrides.mode ?? stored.mode ?? "new";
  const name = String(overrides.name ?? stored.name ?? basename(targetDir)).trim();
  const specFile = overrides.specFile ?? stored.specFile ?? "SPEC.md";
  const profile = resolveProfile({
    type: overrides.type ?? stored.type ?? "fullstack",
    stack: overrides.stack ?? stored.stack ?? "custom",
    strictness: overrides.strictness ?? stored.strictness ?? "standard",
    ui: overrides.ui ?? stored.ui,
    docker: overrides.docker ?? stored.docker,
    ci: overrides.ci ?? stored.ci ?? true,
    agentsOnly: overrides.agentsOnly ?? stored.agentsOnly ?? false,
  });
  return {
    hadManifest: existsSync(manifestPath),
    previousVersion: stored.templateVersion ?? "unknown",
    mode,
    name,
    specFile,
    profile,
  };
}

/** Plans or applies a safe upgrade of generic tooling and skills in targetDir. */
export function upgradeProject({
  target = process.cwd(),
  apply = false,
  templateDir = defaultTemplateDir,
  ...overrides
} = {}) {
  const targetDir = resolve(target);
  if (!existsSync(targetDir)) throw new Error(`Target directory does not exist: ${targetDir}`);
  const config = loadProjectConfig(targetDir, overrides);
  const { templateVersion, rendered } = renderTemplateFiles({
    mode: config.mode,
    name: config.name,
    specFile: config.specFile,
    profile: config.profile,
    templateDir,
  });

  const updated = [];
  const created = [];
  const sidecars = [];
  const unchanged = [];
  const protectedFiles = [];

  // Check all destinations before writing anything.
  for (const item of rendered) {
    if (classifyPath(item.srcRel) === "protected") continue;
    const file = localPath(targetDir, item.destRel);
    if (apply && classifyPath(item.srcRel) === "sidecar" && existsSync(file)
        && existsSync(localPath(targetDir, item.destRel + ".template"))
        && normalizeText(readFileSync(file, "utf8")) !== normalizeText(item.content)) {
      throw new Error("Merge the existing sidecar first: " + item.destRel + ".template");
    }
  }

  for (const item of rendered) {
    const tier = classifyPath(item.srcRel);
    const destPath = join(targetDir, item.destRel);
    const exists = existsSync(destPath);

    if (tier === "protected") {
      protectedFiles.push(item.destRel);
      continue;
    }
    if (tier === "manifest") {
      if (apply) {
        mkdirSync(dirname(destPath), { recursive: true });
        writeFileSync(destPath, item.content);
      }
      continue;
    }

    if (!exists) {
      created.push(item.destRel);
      if (apply) {
        mkdirSync(dirname(destPath), { recursive: true });
        writeFileSync(destPath, item.content);
      }
      continue;
    }

    const current = normalizeText(readFileSync(destPath, "utf8"));
    if (current === normalizeText(item.content)) {
      unchanged.push(item.destRel);
      continue;
    }

    if (tier === "direct") {
      updated.push(item.destRel);
      if (apply) writeFileSync(destPath, item.content);
    } else {
      const sidecarRel = `${item.destRel}.template`;
      sidecars.push(sidecarRel);
      if (apply) writeFileSync(join(targetDir, sidecarRel), item.content);
    }
  }

  return {
    targetDir,
    apply,
    hadManifest: config.hadManifest,
    previousVersion: config.previousVersion,
    templateVersion,
    updated,
    created,
    sidecars,
    unchanged,
    protectedFiles,
  };
}

if (process.argv[1] && resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  const { values } = parseArgs({
    options: {
      target: { type: "string", default: process.cwd() },
      apply: { type: "boolean", default: false },
      mode: { type: "string" },
      name: { type: "string" },
      "spec-file": { type: "string" },
      type: { type: "string" },
      stack: { type: "string" },
      strictness: { type: "string" },
    },
  });
  try {
    const result = upgradeProject({
      target: values.target,
      apply: values.apply,
      mode: values.mode,
      name: values.name,
      specFile: values["spec-file"],
      type: values.type,
      stack: values.stack,
      strictness: values.strictness,
    });
    const modeLabel = result.apply ? "Applied upgrade" : "Dry run (pass --apply to write)";
    console.log(`${modeLabel}: ${result.previousVersion} -> ${result.templateVersion} in ${result.targetDir}`);
    console.log(`- Direct tooling updates: ${result.updated.length}`);
    for (const file of result.updated) console.log(`    updated: ${file}`);
    console.log(`- New tooling/skill files: ${result.created.length}`);
    for (const file of result.created) console.log(`    added:   ${file}`);
    console.log(`- Customized files with .template sidecars: ${result.sidecars.length}`);
    for (const file of result.sidecars) console.log(`    merge:   ${file}`);
    console.log(`- Unchanged: ${result.unchanged.length}`);
    console.log(`- Protected project-owned specs/docs (untouched): ${result.protectedFiles.length}`);
    if (result.apply) {
      console.log("\nNext: merge any .template sidecars, delete them, and run `node scripts/gate.mjs`.");
    }
  } catch (error) {
    console.error(error.message);
    process.exit(2);
  }
}
