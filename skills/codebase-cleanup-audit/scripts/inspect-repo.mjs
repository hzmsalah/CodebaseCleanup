#!/usr/bin/env node
// Read-only repository and documentation scanner for messy or existing codebases.
// Inventories scattered docs, detects stacks/tools/configs, flags oversized source files
// and stray/risky files, and suggests scaffold.mjs options before touching anything.
//
//   node scripts/inspect-repo.mjs [--target <dir>] [--json]
import { bundledFile } from "./repo-paths.mjs";
import { execFileSync } from "node:child_process";
import { existsSync, readdirSync, readFileSync, statSync } from "node:fs";
import { basename, extname, join, relative, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { parseArgs } from "node:util";

const ignoredDirs = new Set([
  ".git", "node_modules", "dist", "build", ".next", ".nuxt", ".svelte-kit", "out",
  "bin", "obj", "target", ".venv", "venv", "__pycache__", "coverage", ".cache",
  ".turbo", ".pytest_cache", ".mypy_cache", "vendor",
]);

const docExtensions = new Set([".md", ".mdx", ".txt", ".rst", ".adoc"]);
const sourceExtensions = new Set([
  ".js", ".mjs", ".cjs", ".jsx", ".ts", ".tsx", ".cs", ".py", ".go", ".rs",
  ".java", ".kt", ".rb", ".php", ".swift", ".c", ".cpp", ".h", ".hpp",
]);
const largeFileLineThreshold = 400;
const maxDocsDetailed = 200;
const maxFileScanBytes = 2 * 1024 * 1024;

function walkFiles(dir, root = dir, out = []) {
  for (const entry of readdirSync(dir, { withFileTypes: true })) {
    if (bundledFile(relative(root, join(dir, entry.name)).split("\\").join("/"))) continue;
    if (entry.isDirectory()) {
      if (ignoredDirs.has(entry.name)) continue;
      walkFiles(join(dir, entry.name), root, out);
    } else if (entry.isFile()) {
      const fullPath = join(dir, entry.name);
      const rel = relative(root, fullPath).replaceAll("\\", "/");
      out.push({ rel, fullPath, size: statSync(fullPath).size });
    }
  }
  return out;
}

function tryGit(cwd, args) {
  try {
    return execFileSync("git", args, { cwd, encoding: "utf8", stdio: ["ignore", "pipe", "ignore"] }).trim();
  } catch {
    return null;
  }
}

function extractHeadings(content) {
  const headings = [];
  for (const line of content.split(/\r?\n/)) {
    const match = line.match(/^#{1,2}\s+(.+?)\s*#*$/);
    if (match) headings.push(match[1].trim());
    if (headings.length >= 3) break;
  }
  return headings;
}

const historyPattern = new RegExp(
  "handoff|notes|log|meeting|archive|old|legacy|postmortem|scratch|todo|phase-\\d|plan|changelog|migration",
);

function suggestDocBucket(relPath) {
  const lower = relPath.toLowerCase();
  const base = basename(lower);
  if (lower === "project.md") return "operational-guide";
  if (lower === "spec.md" || lower.startsWith("docs/spec/")) return "existing-spec";
  if (["agents.md", "claude.md", "gemini.md", "readme.md"].includes(lower)) return "root-entry";
  if (lower.startsWith("docs/history/")) return "already-archived";
  if (/\b20\d{2}[-_]\d{2}\b/.test(base) || historyPattern.test(base)) return "archive-history";
  if (/(brief|prd|requirements|proposal|vision|scope|rfp)/.test(base)) return "brief-background";
  if (/(deploy|runbook|setup|install|contributing|onboarding|guide|howto|usage|ops)/.test(base)) {
    return "operational-guide";
  }
  if (/(arch|design|api|schema|database|db|security|auth|adr|decision|spec|domain|flow|model)/.test(base)) {
    return "extract-to-spec";
  }
  return "triage-needed";
}

function readPackageJson(fullPath) {
  try {
    return JSON.parse(readFileSync(fullPath, "utf8"));
  } catch {
    return null;
  }
}

function detectStacksAndSignals(files, targetDir) {
  const paths = new Set(files.map((file) => file.rel));
  const stacks = new Set();
  const frameworks = new Set();
  const lockfiles = [];
  const ciFiles = [];
  const dockerFiles = [];
  const agentFiles = [];
  const riskyFiles = [];
  let hasFrontend = false;
  let hasBackend = false;

  for (const file of files) {
    const lower = file.rel.toLowerCase();
    const base = basename(lower);

    if (base === "package.json") {
      stacks.add("node");
      const pkg = file.size <= maxFileScanBytes ? readPackageJson(file.fullPath) : null;
      const deps = { ...(pkg?.dependencies ?? {}), ...(pkg?.devDependencies ?? {}) };
      if (deps.typescript) stacks.add("typescript");
      for (const [dep, label, role] of [
        ["next", "Next.js", "frontend"],
        ["react", "React", "frontend"],
        ["vue", "Vue", "frontend"],
        ["svelte", "Svelte", "frontend"],
        ["vite", "Vite", "frontend"],
        ["express", "Express", "backend"],
        ["fastify", "Fastify", "backend"],
        ["hono", "Hono", "backend"],
        ["@nestjs/core", "NestJS", "backend"],
      ]) {
        if (deps[dep]) {
          frameworks.add(label);
          if (role === "frontend") hasFrontend = true;
          if (role === "backend") hasBackend = true;
        }
      }
    }
    if (lower.endsWith(".csproj") || lower.endsWith(".sln")) {
      stacks.add("dotnet");
      hasBackend = true;
    }
    if (["pyproject.toml", "requirements.txt", "setup.py", "pipfile"].includes(base)) {
      stacks.add("python");
      hasBackend = true;
    }
    if (base === "go.mod") {
      stacks.add("go");
      hasBackend = true;
    }
    if (base === "cargo.toml") {
      stacks.add("rust");
    }
    if (base === "pom.xml" || base.startsWith("build.gradle")) {
      stacks.add("java");
      hasBackend = true;
    }
    if (["package-lock.json", "yarn.lock", "pnpm-lock.yaml", "bun.lockb", "bun.lock"].includes(base)) {
      lockfiles.push(file.rel);
    }
    if (lower.startsWith(".github/workflows/") || base === ".gitlab-ci.yml" || base === "azure-pipelines.yml") {
      ciFiles.push(file.rel);
    }
    if (base.startsWith("dockerfile") || /compose.*\.ya?ml$/.test(base)) {
      dockerFiles.push(file.rel);
    }
    if (["agents.md", "claude.md", "gemini.md", ".cursorrules", "spec.md"].includes(lower)
      || lower.startsWith(".agents/") || lower.startsWith(".claude/")) {
      agentFiles.push(file.rel);
    }
    if (/(^|\/)\.env(?!.*\.example$)(\..*)?$/.test(lower)
      || /\.(pem|key|pfx|p12|sqlite\d*|db|bak|mdf|ldf)$/i.test(lower)) {
      riskyFiles.push(file.rel);
    }
  }

  // Recommend scaffold options from detected repository shape.
  let suggestedType = "cli-library";
  if (hasFrontend && hasBackend) suggestedType = "fullstack";
  else if (hasFrontend) suggestedType = "frontend";
  else if (hasBackend) suggestedType = "backend-api";

  let suggestedStack = "custom";
  if (stacks.has("dotnet") && frameworks.has("Next.js")) suggestedStack = "dotnet-next";
  else if (stacks.has("node") || stacks.has("typescript")) suggestedStack = "node-ts";
  else if (stacks.has("python")) suggestedStack = "python";
  else if (stacks.has("go")) suggestedStack = "go";
  else if (stacks.has("rust")) suggestedStack = "rust";

  const jsLockKinds = new Set(lockfiles.map((item) => basename(item)));
  const duplicateLockfiles = jsLockKinds.size > 1 ? lockfiles : [];
  const rootFiles = files.filter((file) => !file.rel.includes("/")).map((file) => file.rel);

  return {
    stacks: [...stacks].sort(),
    frameworks: [...frameworks].sort(),
    ciFiles: ciFiles.sort(),
    dockerFiles: dockerFiles.sort(),
    agentFiles: agentFiles.sort(),
    riskyFiles: riskyFiles.sort(),
    duplicateLockfiles,
    rootFileCount: rootFiles.length,
    hasEditorConfig: paths.has(".editorconfig"),
    suggested: {
      mode: files.length > 0 ? "existing" : "new",
      type: suggestedType,
      stack: suggestedStack,
      docker: dockerFiles.length > 0 || suggestedType === "fullstack" || suggestedType === "backend-api",
      ci: ciFiles.length > 0 || existsSync(join(targetDir, ".git")),
    },
  };
}

/** Scans targetDir in strict read-only mode and returns a structured repo and doc inventory. */
export function inspectRepo(targetDir = process.cwd(), { countsOnly = false } = {}) {
  const root = resolve(targetDir);
  if (!existsSync(root)) throw new Error(`Target directory does not exist: ${root}`);
  const files = walkFiles(root);
  const isGitRepo = existsSync(join(root, ".git"));
  const branch = isGitRepo && !countsOnly ? tryGit(root, ["rev-parse", "--abbrev-ref", "HEAD"]) : null;

  const topFolders = new Map();
  for (const file of files) {
    const first = file.rel.includes("/") ? `${file.rel.split("/")[0]}/` : "(root)";
    topFolders.set(first, (topFolders.get(first) ?? 0) + 1);
  }

  const docs = [];
  const buckets = {};
  let documentCount = 0;
  const largeSourceFiles = [];
  for (const file of files) {
    const ext = extname(file.rel).toLowerCase();
    if (docExtensions.has(ext)) {
      const label = suggestDocBucket(file.rel);
      buckets[label] = (buckets[label] ?? 0) + 1;
      documentCount++;
      if (countsOnly || docs.length >= maxDocsDetailed) continue;
      const content = file.size <= maxFileScanBytes ? readFileSync(file.fullPath, "utf8") : "";
      const lines = content ? content.split(/\r?\n/).length : 0;
      const mtime = statSync(file.fullPath).mtime.toISOString().slice(0, 10);
      docs.push({
        path: file.rel,
        lines,
        bytes: file.size,
        modified: mtime,
        headings: extractHeadings(content),
        suggestedBucket: label,
      });
    } else if (!countsOnly && sourceExtensions.has(ext) && file.size <= maxFileScanBytes) {
      const lines = readFileSync(file.fullPath, "utf8").split(/\r?\n/).length;
      if (lines >= largeFileLineThreshold) {
        largeSourceFiles.push({ path: file.rel, lines });
      }
    }
  }
  docs.sort((a, b) => a.path.localeCompare(b.path));
  largeSourceFiles.sort((a, b) => b.lines - a.lines);

  const signals = detectStacksAndSignals(files, root);
  return {
    root,
    isGitRepo,
    branch,
    totalFiles: files.length,
    topFolders: [...topFolders.entries()].sort((a, b) => b[1] - a[1]),
    docs, documentCount, buckets,
    largeSourceFiles: largeSourceFiles.slice(0, 15),
    ...signals,
  };
}

/** Formats an inspectRepo() result into a concise Markdown triage report. */
export function formatReport(report) {
  const lines = [
    `# Repository inspection: ${basename(report.root)}`,
    "",
    `- **Git:** ${report.isGitRepo ? `yes (branch \`${report.branch ?? "unknown"}\`)` : "no"}`,
    `- **Files scanned:** ${report.totalFiles} (${report.rootFileCount} directly in root)`,
    `- **Detected stacks:** ${report.stacks.length ? report.stacks.join(", ") : "none detected"}`,
    `- **Frameworks:** ${report.frameworks.length ? report.frameworks.join(", ") : "none detected"}`,
    `- **CI workflows:** ${report.ciFiles.length ? report.ciFiles.join(", ") : "none"}`,
    `- **Docker files:** ${report.dockerFiles.length ? report.dockerFiles.join(", ") : "none"}`,
    `- **Existing spec/agent files:** ${report.agentFiles.length ? report.agentFiles.join(", ") : "none"}`,
    "",
    "## Suggested scaffold command",
    "```bash",
    `node scripts/scaffold.mjs --mode ${report.suggested.mode} --name "${basename(report.root)}" `
      + `--type ${report.suggested.type} --stack ${report.suggested.stack}`
      + `${report.suggested.docker ? "" : " --no-docker"}`
      + `${report.suggested.ci ? "" : " --no-ci"} --target "${report.root}" --dry-run`,
    "```",
    "",
    "## Top-level layout",
    ...report.topFolders.slice(0, 15).map(([folder, count]) => `- \`${folder}\`: ${count} file(s)`),
    "",
    `## Documentation inventory (${report.docs.length} of ${report.documentCount} files)`,
  ];

  if (report.docs.length) {
    lines.push("| Path | Lines | Modified | Suggested bucket | First headings |");
    lines.push("|---|---:|---|---|---|");
    for (const doc of report.docs) {
      const headings = doc.headings.length ? doc.headings.join(" / ").replaceAll("|", "\\|") : "(none)";
      lines.push(`| \`${doc.path}\` | ${doc.lines} | ${doc.modified} | ${doc.suggestedBucket} | ${headings} |`);
    }
  } else {
    lines.push("No documentation files found.");
  }

  if (report.largeSourceFiles.length) {
    lines.push("", `## Large source files (>= ${largeFileLineThreshold} lines)`);
    for (const item of report.largeSourceFiles) lines.push(`- \`${item.path}\`: ${item.lines} lines`);
  }

  const warnings = [];
  if (report.riskyFiles.length) {
    warnings.push(`Potential secret/database files present: ${report.riskyFiles.join(", ")}`);
  }
  if (report.duplicateLockfiles.length) {
    warnings.push(`Multiple JS lockfiles found: ${report.duplicateLockfiles.join(", ")}`);
  }
  if (report.rootFileCount > 20) {
    warnings.push(`Root directory holds ${report.rootFileCount} loose files (candidate for cleanup).`);
  }
  if (warnings.length) {
    lines.push("", "## Hygiene warnings", ...warnings.map((warning) => `- ${warning}`));
  }

  return `${lines.join("\n")}\n`;
}

if (process.argv[1] && resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  const { values } = parseArgs({
    options: {
      target: { type: "string", default: process.cwd() },
      json: { type: "boolean", default: false },
    },
  });
  try {
    const report = inspectRepo(values.target);
    console.log(values.json ? JSON.stringify(report, null, 2) : formatReport(report));
  } catch (error) {
    console.error(error.message);
    process.exit(2);
  }
}
