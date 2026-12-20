#!/usr/bin/env node
// Scaffolds a spec-driven repository from the bundled neutral template assets.
// Supports project types, stack presets, strictness levels, module toggles and --interactive.
// Uses Node built-ins only (zero external dependencies).
//
//   node scripts/scaffold.mjs --mode <new|existing> --name "<Project Name>"
//                             [--type fullstack|backend-api|frontend|cli-library]
//                             [--stack custom|node-ts|python|go|dotnet-next|rust]
//                             [--strictness standard|lightweight]
//                             [--no-ui] [--no-docker] [--docker] [--no-ci] [--agents-only]
//                             [--target <dir>] [--spec-file SPEC.md] [--dry-run] [--force]
//   node scripts/scaffold.mjs --interactive [--target <dir>]
import {
  existsSync,
  mkdirSync,
  readdirSync,
  readFileSync,
  statSync,
  writeFileSync,
} from "node:fs";
import { localPath, specName } from "./repo-paths.mjs";
import { basename, dirname, join, relative, resolve } from "node:path";
import { createInterface } from "node:readline/promises";
import { fileURLToPath } from "node:url";
import { parseArgs } from "node:util";
import {
  cliInterfaceStub,
  noDockerInfraStub,
  nonUiFrontendStub,
  nonUiFrontendTestingStub,
  stackPresets,
  validStacks,
  validStrictness,
  validTypes,
} from "./presets.mjs";

const scriptDir = dirname(fileURLToPath(import.meta.url));
export const defaultTemplateDir = resolve(scriptDir, "..", "assets", "template");
export const manifestFileName = ".project-spec.json";
const existingOnlyFiles = new Set(["scripts/lint-check.mjs"]);
const uiOnlyFiles = new Set([
  ".agents/skills/accessibility/SKILL.md",
  "docs/design/direction.md",
  "docs/usability-test.md",
]);
const lightweightOmittedFiles = new Set([
  "docs/skills-catalog.md",
  "docs/usability-test.md",
  "docs/lessons.md",
]);

function readTemplateVersion() {
  // The ProjectDocs template version is independent of the host plugin.
  return "1.2.0";
}

function slugify(value) {
  return value
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, "-")
    .replace(/^-+|-+$/g, "") || "project";
}

function listFiles(dir, base = dir) {
  return readdirSync(dir, { withFileTypes: true })
    .sort((a, b) => a.name.localeCompare(b.name))
    .flatMap((entry) => {
      const fullPath = join(dir, entry.name);
      if (entry.isDirectory()) return listFiles(fullPath, base);
      return [relative(base, fullPath).replaceAll("\\", "/")];
    });
}

/** Validates and resolves project type, stack preset, strictness and feature toggles. */
export function resolveProfile({
  type = "fullstack",
  stack = "custom",
  strictness = "standard",
  ui,
  docker,
  ci = true,
  agentsOnly = false,
} = {}) {
  if (!validTypes.includes(type)) {
    throw new Error(`Invalid --type "${type}". Choose one of: ${validTypes.join(", ")}.`);
  }
  if (!validStacks.includes(stack)) {
    throw new Error(`Invalid --stack "${stack}". Choose one of: ${validStacks.join(", ")}.`);
  }
  if (!validStrictness.includes(strictness)) {
    throw new Error(`Invalid --strictness "${strictness}". Choose one of: ${validStrictness.join(", ")}.`);
  }
  const defaultUi = type === "fullstack" || type === "frontend";
  const defaultDocker = type === "fullstack" || type === "backend-api";
  return {
    type,
    stack,
    strictness,
    ui: ui ?? defaultUi,
    docker: docker ?? defaultDocker,
    ci,
    agentsOnly,
  };
}

function shouldIncludeFile(rel, mode, profile) {
  if (mode !== "existing" && existingOnlyFiles.has(rel)) return false;
  if (!profile.ui && uiOnlyFiles.has(rel)) return false;
  if (!profile.ci && rel === ".github/workflows/ci.yml") return false;
  if (profile.agentsOnly && rel === "CLAUDE.md") return false;
  if (profile.strictness === "lightweight" && lightweightOmittedFiles.has(rel)) return false;
  return true;
}

function applyStackPreset(relPath, content, stack) {
  const preset = stackPresets[stack];
  if (!preset) return content;

  if (relPath === ".editorconfig" && preset.editorconfig) return preset.editorconfig;
  if (relPath === ".github/workflows/ci.yml" && preset.ciBlock) {
    return content.replace(
      /  # TEMPLATE: add one job per stack[\s\S]*$/,
      `${preset.ciBlock}\n`,
    );
  }
  if (!preset.versionsTable) return content;

  if (relPath === "docs/spec/04-technology.md") {
    return content.replace(
      /(\| Component \| Version \/ Image \| Notes \|\r?\n\|---\|---\|---\|\r?\n)[\s\S]*?(\r?\n\r?\n### 4\.2)/,
      `$1${preset.versionsTable}$2`,
    );
  }
  if (relPath === "AGENTS.md") {
    return content
      .replace(
        /```bash\r?\n# TEMPLATE: the narrow commands[\s\S]*?```/,
        `\`\`\`bash\n# Stack preset: ${preset.label}\n${preset.fastLoop}\n\`\`\``,
      )
      .replace(
        /```bash\r?\n# TEMPLATE: the restore commands[\s\S]*?```/,
        `\`\`\`bash\n# Stack preset: ${preset.label}\n${preset.setup}\n\`\`\``,
      )
      .replace(
        /# TEMPLATE: the project's gate commands[\s\S]*?# node scripts\/audit-check\.mjs npm frontend[^\r\n]*/,
        `# Stack preset (${preset.label}) — enable each command as its phase lands:\n${preset.gateLines}`,
      );
  }
  if (relPath === "scripts/gate.mjs") {
    return content.replace(
      /  \/\/ TEMPLATE: the project's gate steps[\s\S]*?  \/\/ \["7\. Dependency audit"[^\r\n]*/,
      `  // Stack preset (${preset.label}) — enable each step as its phase lands:\n${preset.gateSteps}`,
    );
  }
  return content;
}

function tailorContent(relPath, content, { name, slug, specFile, profile }) {
  if (relPath.startsWith("tests/tooling/")) return content;
  if (!profile.ui && relPath === "docs/spec/09-frontend.md") return nonUiFrontendStub(name, specFile);
  if (!profile.ui && relPath === "docs/spec/10-frontend-testing.md") return nonUiFrontendTestingStub(name, specFile);
  if (!profile.docker && relPath === "docs/spec/05-infrastructure.md") return noDockerInfraStub(name, specFile);
  if (profile.type === "cli-library" && relPath === "docs/spec/06-api.md") return cliInterfaceStub(name, specFile);

  let updated = content
    .replaceAll("{{PROJECT_NAME}}", name)
    .replaceAll("{{Project name}}", name)
    .replaceAll("{{project-root}}", slug);

  updated = applyStackPreset(relPath, updated, profile.stack);

  if (!profile.ui) {
    if (relPath === "SPEC.md") {
      updated = updated
        .replace(/^\| UI, layout or styling \|[^\r\n]*\r?\n/m, "")
        .replace(/^\| A public page or SEO \|[^\r\n]*\r?\n/m, "");
    } else if (relPath === "docs/spec/11-workflow.md") {
      updated = updated.replace(/^\| `accessibility` \|[^\r\n]*\r?\n/m, "");
    }
  }
  if (profile.type === "cli-library" && relPath === "SPEC.md") {
    updated = updated.replace(
      "| An API route, auth or error codes | 6, 3.1, 8 | — |",
      "| A CLI command, public export or error code | 6, 3.1, 8 | — |",
    );
  }

  if (specFile !== "SPEC.md") {
    if (relPath === "scripts/verify-spec-refs.mjs") {
      updated = updated.replace('join(root, "SPEC.md")', `join(root, ${JSON.stringify(specFile)})`);
    } else if (relPath.startsWith("docs/spec/")) {
      updated = updated.replaceAll("(../../SPEC.md)", `(../../${specFile})`);
    } else if (relPath === "AGENTS.md" || relPath === "CLAUDE.md" || relPath === "SPEC.md") {
      updated = updated.replaceAll("`SPEC.md`", `\`${specFile}\``);
    }
  }
  return updated;
}

/** Renders all template files for a given profile in memory; shared by scaffold and upgrade. */
export function renderTemplateFiles({
  mode,
  name,
  specFile = "SPEC.md",
  profile,
  templateDir = defaultTemplateDir,
}) {
  const slug = slugify(name);
  const templateVersion = readTemplateVersion();
  specName(specFile);
  const files = listFiles(templateDir);
  const rendered = [];

  for (const input of files) {
    const rel = input.replace(/\.md\.in$/, ".md");
    if (!shouldIncludeFile(rel, mode, profile)) continue;
    const destRel = rel === "SPEC.md" ? specFile : rel;
    const raw = readFileSync(join(templateDir, input), "utf8");
    const content = tailorContent(rel, raw, { name, slug, specFile, profile });
    rendered.push({ srcRel: rel, destRel, content });
  }

  if (new Set(rendered.map((item) => item.destRel.toLowerCase())).size !== rendered.length) {
    throw new Error("The spec filename conflicts with another template file.");
  }
  const manifest = {
    templateVersion,
    name,
    mode,
    specFile,
    ...profile,
  };
  rendered.push({
    srcRel: manifestFileName,
    destRel: manifestFileName,
    content: `${JSON.stringify(manifest, null, 2)}\n`,
  });
  return { templateVersion, manifest, rendered };
}

function ensurePromptsExcluded(targetDir, dryRun) {
  const dotGit = join(targetDir, ".git");
  if (!existsSync(dotGit) || !statSync(dotGit).isDirectory()) return false;
  const excludePath = join(dotGit, "info", "exclude");
  const current = existsSync(excludePath) ? readFileSync(excludePath, "utf8") : "";
  const alreadyExcluded = current.split(/\r?\n/).some((line) => line.trim() === "docs/prompts/");
  if (alreadyExcluded) return false;
  if (!dryRun) {
    mkdirSync(dirname(excludePath), { recursive: true });
    const prefix = current.length > 0 && !current.endsWith("\n") ? "\n" : "";
    writeFileSync(excludePath, `${current}${prefix}docs/prompts/\n`);
  }
  return true;
}

/** Scaffolds template files into a new or existing repo tailored to project type, stack and toggles. */
export function scaffoldProject({
  mode,
  name,
  target = process.cwd(),
  specFile = "SPEC.md",
  type = "fullstack",
  stack = "custom",
  strictness = "standard",
  ui,
  docker,
  ci = true,
  agentsOnly = false,
  dryRun = false,
  force = false,
  templateDir = defaultTemplateDir,
}) {
  if (!["new", "existing"].includes(mode)) {
    throw new Error(`Invalid --mode "${mode ?? ""}". Use --mode new or --mode existing.`);
  }
  const projectName = String(name ?? "").trim();
  if (!projectName) throw new Error("Missing --name \"<Project Name>\".");
  if (!/^[A-Za-z0-9._-]+\.md$/.test(specFile)) {
    throw new Error(`Invalid --spec-file "${specFile}". Use a plain .md filename with no path separators.`);
  }
  if (!existsSync(templateDir)) {
    throw new Error(`Template assets directory not found: ${templateDir}`);
  }

  const profile = resolveProfile({ type, stack, strictness, ui, docker, ci, agentsOnly });
  const targetDir = resolve(target);
  const { templateVersion, rendered } = renderTemplateFiles({
    mode, name: projectName, specFile, profile, templateDir,
  });

  const created = [];
  const sidecars = [];
  const overwritten = [];
  const conflicts = [];

  const plan = rendered.map((item) => {
    const destPath = localPath(targetDir, item.destRel);
    const exists = existsSync(destPath);
    if (exists && !force) {
      if (mode === "new") conflicts.push(item.destRel);
      else if (existsSync(localPath(targetDir, item.destRel + ".template"))) {
        throw new Error("Merge the existing sidecar first: " + item.destRel + ".template");
      }
      else return { ...item, destRel: `${item.destRel}.template`, destPath: `${destPath}.template`, kind: "sidecar" };
    }
    return { ...item, destPath, kind: exists ? "overwritten" : "created" };
  });

  if (conflicts.length) {
    throw new Error(
      `Refusing to overwrite existing files in --mode new: ${conflicts.join(", ")}. `
      + "Use --mode existing to write .template sidecars, or --force to overwrite.",
    );
  }

  if (existsSync(join(targetDir, ".git")) && statSync(join(targetDir, ".git")).isDirectory()) {
    localPath(targetDir, ".git/info/exclude");
  }
  for (const item of plan) {
    if (!dryRun) {
      mkdirSync(dirname(item.destPath), { recursive: true });
      writeFileSync(item.destPath, item.content);
    }
    if (item.kind === "created") created.push(item.destRel);
    else if (item.kind === "sidecar") sidecars.push(item.destRel);
    else overwritten.push(item.destRel);
  }

  const excludedPrompts = ensurePromptsExcluded(targetDir, dryRun);
  return {
    targetDir, mode, name: projectName, specFile, templateVersion, profile, dryRun,
    created, sidecars, overwritten, excludedPrompts,
  };
}

async function pickChoice(ask, label, choices, defaultIndex = 0) {
  const list = choices.map((item, i) => `${i + 1}=${item}`).join(", ");
  const raw = (await ask(`${label} [${list}] (default ${choices[defaultIndex]}): `)).trim();
  if (!raw) return choices[defaultIndex];
  const index = Number(raw) - 1;
  if (Number.isInteger(index) && index >= 0 && index < choices.length) return choices[index];
  if (choices.includes(raw)) return raw;
  throw new Error(`Invalid choice "${raw}" for ${label}.`);
}

async function pickYesNo(ask, label, defaultYes) {
  const hint = defaultYes ? "Y/n" : "y/N";
  const raw = (await ask(`${label} [${hint}]: `)).trim().toLowerCase();
  if (!raw) return defaultYes;
  if (["y", "yes"].includes(raw)) return true;
  if (["n", "no"].includes(raw)) return false;
  throw new Error(`Please answer yes or no for ${label}.`);
}

/** Collects scaffold options interactively via an injected async `ask(prompt)` function. */
export async function promptInteractiveOptions(ask, defaults = {}) {
  const target = resolve(defaults.target ?? process.cwd());
  const defaultName = defaults.name || basename(target);
  const mode = await pickChoice(ask, "Mode", ["new", "existing"], defaults.mode === "existing" ? 1 : 0);
  const nameRaw = (await ask(`Project name (default ${defaultName}): `)).trim();
  const name = nameRaw || defaultName;
  const type = await pickChoice(ask, "Project type", validTypes, Math.max(0, validTypes.indexOf(defaults.type)));
  const stack = await pickChoice(ask, "Stack preset", validStacks, Math.max(0, validStacks.indexOf(defaults.stack)));
  const strictDefault = defaults.strictness === "lightweight" ? 1 : 0;
  const strictness = await pickChoice(ask, "Strictness", validStrictness, strictDefault);
  const baseProfile = resolveProfile({ type, stack, strictness });
  const ui = await pickYesNo(ask, "Include frontend UI & accessibility sections?", baseProfile.ui);
  const docker = await pickYesNo(ask, "Include Docker Compose infrastructure?", baseProfile.docker);
  const ci = await pickYesNo(ask, "Include GitHub Actions starter CI?", true);
  const includeClaude = await pickYesNo(ask, "Include CLAUDE.md planning guide?", true);
  const specRaw = (await ask("Specification index filename (default SPEC.md): ")).trim();
  return {
    mode,
    name,
    target,
    type,
    stack,
    strictness,
    ui,
    docker,
    ci,
    agentsOnly: !includeClaude,
    specFile: specRaw || "SPEC.md",
  };
}

async function runCli() {
  const { values } = parseArgs({
    options: {
      mode: { type: "string" },
      name: { type: "string" },
      target: { type: "string", default: process.cwd() },
      "spec-file": { type: "string", default: "SPEC.md" },
      type: { type: "string", default: "fullstack" },
      stack: { type: "string", default: "custom" },
      strictness: { type: "string", default: "standard" },
      ui: { type: "boolean" },
      "no-ui": { type: "boolean" },
      docker: { type: "boolean" },
      "no-docker": { type: "boolean" },
      "no-ci": { type: "boolean", default: false },
      "agents-only": { type: "boolean", default: false },
      interactive: { type: "boolean", short: "i", default: false },
      "dry-run": { type: "boolean", default: false },
      force: { type: "boolean", default: false },
    },
  });

  let options;
  if (values.interactive) {
    const rl = createInterface({ input: process.stdin, output: process.stdout });
    try {
      const ask = (prompt) => rl.question(prompt);
      options = await promptInteractiveOptions(ask, values);
      const preview = scaffoldProject({ ...options, dryRun: true, force: values.force });
      console.log(
        `\nPreview: would create ${preview.created.length} file(s)`
        + `${preview.sidecars.length ? ` and ${preview.sidecars.length} .template sidecar(s)` : ""}`
        + ` in ${preview.targetDir}.`,
      );
      if (values["dry-run"]) return;
      const proceed = await pickYesNo(ask, "Apply these changes?", true);
      if (!proceed) {
        console.log("Cancelled; no files written.");
        return;
      }
    } finally {
      rl.close();
    }
  } else {
    options = {
      mode: values.mode,
      name: values.name,
      target: values.target,
      specFile: values["spec-file"],
      type: values.type,
      stack: values.stack,
      strictness: values.strictness,
      ui: values["no-ui"] ? false : values.ui,
      docker: values["no-docker"] ? false : values.docker,
      ci: !values["no-ci"],
      agentsOnly: values["agents-only"],
      dryRun: values["dry-run"],
      force: values.force,
    };
  }

  const summary = scaffoldProject(options);
  const verb = summary.dryRun ? "Would create" : "Created";
  const { type, stack, strictness } = summary.profile;
  console.log(
    `${verb} ${summary.created.length} file(s) in ${summary.targetDir} `
    + `(${summary.mode}, type=${type}, stack=${stack}, strictness=${strictness}).`,
  );
  if (summary.overwritten.length) {
    console.log(`${summary.dryRun ? "Would overwrite" : "Overwrote"} ${summary.overwritten.length} file(s).`);
  }
  if (summary.sidecars.length) {
    console.log(`\nExisting files preserved (${summary.sidecars.length} .template sidecar(s) to merge):`);
    for (const file of summary.sidecars) console.log(`  - ${file}`);
  }
  if (summary.excludedPrompts) {
    console.log(summary.dryRun ? "\nWould add docs/prompts/ to .git/info/exclude."
      : "\nAdded docs/prompts/ to .git/info/exclude.");
  }
  if (!summary.dryRun) {
    console.log("\nNext steps:");
    console.log("  1. Initialize git if needed (`git init`), then run `node scripts/gate.mjs`.");
    if (summary.sidecars.length) {
      console.log("  2. Merge the .template sidecars into your existing files and delete the sidecars.");
    }
    console.log(`  3. Open ${summary.specFile} and begin the architecture pass.`);
    console.log("  4. Run `node scripts/check-spec-ready.mjs` before starting Phase 1.");
  }
}

if (process.argv[1] && resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  runCli().catch((error) => {
    console.error(error.message);
    process.exit(2);
  });
}
