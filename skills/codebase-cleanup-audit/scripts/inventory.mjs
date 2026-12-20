#!/usr/bin/env node
// Strictly read-only repository inventory helper for codebase-cleanup-audit.
// Uses Node.js built-ins only; never modifies files in the target repository.
import { bundledFile } from "./repo-paths.mjs";
import { spawnSync } from "node:child_process";
import { existsSync, readFileSync, statSync } from "node:fs";
import { basename, extname, posix, resolve } from "node:path";

const MAX_READ_BYTES = 2 * 1024 * 1024; // 2 MiB guard for LOC reads
const BINARY_SAMPLE_BYTES = 8192;

const LOCKFILES = new Set([
  "package-lock.json",
  "pnpm-lock.yaml",
  "yarn.lock",
  "bun.lock",
  "bun.lockb",
  "poetry.lock",
  "uv.lock",
  "pipfile.lock",
  "cargo.lock",
  "go.sum",
  "gemfile.lock",
  "composer.lock",
  "podfile.lock",
  "flake.lock",
]);

const EXCLUDED_DIRS = new Set([
  "node_modules",
  "dist",
  "build",
  "out",
  ".next",
  ".nuxt",
  ".svelte-kit",
  ".astro",
  "coverage",
  "vendor",
  "third_party",
  "__pycache__",
  ".venv",
  "venv",
  "target",
  "bin",
  "obj",
  ".git",
  ".cache",
  ".turbo",
  ".parcel-cache",
]);

const BINARY_OR_ASSET_EXTS = new Set([
  ".png",
  ".jpg",
  ".jpeg",
  ".gif",
  ".webp",
  ".ico",
  ".avif",
  ".bmp",
  ".svg",
  ".pdf",
  ".woff",
  ".woff2",
  ".ttf",
  ".otf",
  ".eot",
  ".mp3",
  ".mp4",
  ".wav",
  ".webm",
  ".ogg",
  ".zip",
  ".tar",
  ".gz",
  ".7z",
  ".rar",
  ".jar",
  ".exe",
  ".dll",
  ".so",
  ".dylib",
  ".wasm",
  ".sqlite",
  ".sqlite3",
  ".db",
  ".pyc",
  ".class",
  ".map",
  ".snap",
]);

function usage() {
  console.log(`Usage: node inventory.mjs [options]

Strictly read-only inventory for codebase-cleanup-audit.

Options:
  --target <dir>          Repository directory (default: current directory)
  --scope <subpath>       Restrict inventory to a relative subdirectory
  --quick                 Quick triage mode (top 15 monoliths + recent git churn)
  --top <n>               Number of largest/hottest files to list (default: 25, or 15 in --quick)
  --large-threshold <n>   File count threshold for large-repo warning (default: 200)
  --json                  Emit structured JSON instead of Markdown
  -h, --help              Show this help message`);
}

function parseArgs(argv) {
  const opts = {
    target: process.cwd(),
    scope: null,
    quick: false,
    top: null,
    largeThreshold: 200,
    json: false,
    help: false,
  };

  for (let i = 0; i < argv.length; i += 1) {
    const arg = argv[i];
    if (arg === "-h" || arg === "--help") {
      opts.help = true;
    } else if (arg === "--quick") {
      opts.quick = true;
    } else if (arg === "--json") {
      opts.json = true;
    } else if (arg === "--target") {
      opts.target = argv[++i];
      if (!opts.target) failArg("Missing value for --target");
    } else if (arg === "--scope") {
      opts.scope = argv[++i];
      if (!opts.scope) failArg("Missing value for --scope");
    } else if (arg === "--top") {
      const n = Number.parseInt(argv[++i], 10);
      if (!Number.isInteger(n) || n <= 0) failArg("--top must be a positive integer");
      opts.top = n;
    } else if (arg === "--large-threshold") {
      const n = Number.parseInt(argv[++i], 10);
      if (!Number.isInteger(n) || n <= 0) {
        failArg("--large-threshold must be a positive integer");
      }
      opts.largeThreshold = n;
    } else {
      failArg(`Unknown option: ${arg}`);
    }
  }

  if (opts.top === null) {
    opts.top = opts.quick ? 15 : 25;
  }
  return opts;
}

function failArg(message) {
  console.error(`Error: ${message}`);
  process.exit(2);
}

function runGit(args, cwd) {
  return spawnSync("git", ["-c", "core.quotepath=false", ...args], {
    cwd,
    encoding: "utf8",
    maxBuffer: 32 * 1024 * 1024,
  });
}

function normalizeScope(rawScope) {
  if (!rawScope) return null;
  const cleaned = rawScope
    .replace(/\\/g, "/")
    .replace(/^\.\/+/, "")
    .replace(/^\/+/, "")
    .replace(/\/+$/, "");
  if (!cleaned || cleaned === ".") return null;
  const normalized = posix.normalize(cleaned);
  if (normalized === ".." || normalized.startsWith("../")) {
    failArg(`--scope must stay within the repository root: ${rawScope}`);
  }
  return normalized;
}

function matchesScope(relPath, scope) {
  if (!scope) return true;
  return relPath === scope || relPath.startsWith(`${scope}/`);
}

function classifyExclusion(relPath) {
  if (bundledFile(relPath)) return "excludedDir";
  const lower = relPath.toLowerCase();
  const name = basename(lower);
  if (LOCKFILES.has(name)) return "lockfile";

  const segments = lower.split("/");
  for (let i = 0; i < segments.length - 1; i += 1) {
    if (EXCLUDED_DIRS.has(segments[i])) return "excludedDir";
  }

  if (
    name.endsWith(".min.js") ||
    name.endsWith(".min.mjs") ||
    name.endsWith(".min.css") ||
    name.endsWith(".bundle.js") ||
    name.includes(".generated.") ||
    name.endsWith(".pb.go") ||
    name.endsWith("_pb2.py")
  ) {
    return "generated";
  }

  const ext = extname(name);
  if (BINARY_OR_ASSET_EXTS.has(ext)) return "binaryOrAsset";

  return null;
}

function countLinesFromBuffer(buf) {
  if (buf.length === 0) return 0;
  let lines = 0;
  for (let i = 0; i < buf.length; i += 1) {
    if (buf[i] === 0x0a) lines += 1;
  }
  if (buf[buf.length - 1] !== 0x0a) lines += 1;
  return lines;
}

function hasNullByte(buf) {
  const limit = Math.min(buf.length, BINARY_SAMPLE_BYTES);
  for (let i = 0; i < limit; i += 1) {
    if (buf[i] === 0x00) return true;
  }
  return false;
}

function safeReadJson(absPath) {
  if (!existsSync(absPath)) return null;
  try {
    return JSON.parse(readFileSync(absPath, "utf8"));
  } catch {
    return null;
  }
}

function safeReadText(absPath) {
  if (!existsSync(absPath)) return "";
  try {
    const stat = statSync(absPath);
    if (stat.size > 512 * 1024) return "";
    return readFileSync(absPath, "utf8");
  } catch {
    return "";
  }
}

function detectEnvironment(repoRoot, allTracked, sourceFiles, scope) {
  const stacks = new Set();
  const analyzers = new Set();
  const testRunners = new Set();
  const governingDocs = [];

  const trackedSet = new Set(allTracked);
  const lowerTracked = allTracked.map((p) => p.toLowerCase());

  // Governing docs
  for (const doc of ["SPEC.md", "PROJECT.md", "AGENTS.md", "CLAUDE.md", "DESIGN.md", "CONTRIBUTING.md"]) {
    if (trackedSet.has(doc)) governingDocs.push(doc);
  }
  if (allTracked.some((p) => p.startsWith("docs/spec/"))) {
    governingDocs.push("docs/spec/");
  }

  const hasScopedJsOrWeb = sourceFiles.some((f) =>
    /\.(?:[cm]?[jt]sx?|vue|svelte|css|scss|sass|less|html)$/i.test(f.path),
  );

  // Package manifests (scoped first; fall back to root when unscoped or JS/web files are in scope)
  const pkgPaths = [];
  if (scope && trackedSet.has(`${scope}/package.json`)) {
    pkgPaths.push(`${scope}/package.json`);
  }
  if ((!scope || hasScopedJsOrWeb) && trackedSet.has("package.json")) {
    pkgPaths.push("package.json");
  }

  let hasFrontendUi = false;
  let hasAdminOrWorkflowUi = false;
  let hasBackend = false;
  let hasStyling = false;
  let hasScriptsOrCi = false;
  let hasPythonGoRustMobile = false;

  for (const relPkg of pkgPaths) {
    const pkg = safeReadJson(resolve(repoRoot, relPkg));
    if (!pkg || typeof pkg !== "object") continue;

    stacks.add("node-js");
    const deps = {
      ...(pkg.dependencies || {}),
      ...(pkg.devDependencies || {}),
      ...(pkg.peerDependencies || {}),
    };
    const depNames = Object.keys(deps);
    const scriptValues = Object.values(pkg.scripts || {}).join(" ");

    if (deps.typescript || trackedSet.has("tsconfig.json")) {
      stacks.add("typescript");
      analyzers.add("tsc --noEmit");
    }
    if (deps.react || deps["react-dom"]) {
      stacks.add("react");
      hasFrontendUi = true;
    }
    if (deps.next) {
      stacks.add("nextjs");
      hasFrontendUi = true;
      hasBackend = true;
    }
    if (deps.vue || deps.nuxt) {
      stacks.add("vue");
      hasFrontendUi = true;
    }
    if (deps.svelte || deps["@sveltejs/kit"]) {
      stacks.add("svelte");
      hasFrontendUi = true;
    }
    if (deps["react-native"] || deps.expo) {
      stacks.add("react-native");
      hasFrontendUi = true;
      hasPythonGoRustMobile = true;
    }
    if (
      deps.express ||
      deps.fastify ||
      deps.hono ||
      deps.koa ||
      deps["@nestjs/core"] ||
      deps.pg ||
      deps["better-sqlite3"] ||
      deps.sqlite3 ||
      deps.prisma ||
      deps["@prisma/client"] ||
      deps["drizzle-orm"]
    ) {
      stacks.add("node-backend");
      hasBackend = true;
    }
    if (deps.tailwindcss || deps["@tailwindcss/vite"] || deps["@tailwindcss/postcss"]) {
      stacks.add("tailwind");
      hasStyling = true;
    }

    if (deps.eslint || /\beslint\b/.test(scriptValues)) analyzers.add("eslint");
    if (deps["@biomejs/biome"] || /\bbiome\b/.test(scriptValues)) analyzers.add("biome");
    if (deps.knip || /\bknip\b/.test(scriptValues)) analyzers.add("knip");
    if (deps.depcheck || /\bdepcheck\b/.test(scriptValues)) analyzers.add("depcheck");
    if (deps.stylelint || /\bstylelint\b/.test(scriptValues)) analyzers.add("stylelint");
    if (deps.prettier || /\bprettier\b/.test(scriptValues)) analyzers.add("prettier");

    if (deps.vitest || /\bvitest\b/.test(scriptValues)) testRunners.add("vitest");
    if (deps.jest || /\bjest\b/.test(scriptValues)) testRunners.add("jest");
    if (deps["@playwright/test"] || deps.playwright) testRunners.add("playwright");
    if (deps.cypress) testRunners.add("cypress");
    if (deps.mocha) testRunners.add("mocha");
    if (/node\s+--test\b/.test(scriptValues)) testRunners.add("node --test");

    if (depNames.some((d) => d.includes("axe") || d.includes("testing-library"))) {
      testRunners.add("ui/a11y-tests");
    }
  }

  const scopedTrackedLower = allTracked
    .filter((p) => matchesScope(p, scope))
    .map((p) => p.toLowerCase());

  // Python detection
  const hasPyFiles = sourceFiles.some((f) => f.path.endsWith(".py"));
  const pyManifests = [];
  if (scope) {
    for (const name of ["pyproject.toml", "requirements.txt", "requirements-dev.txt", "setup.py"]) {
      if (trackedSet.has(`${scope}/${name}`)) pyManifests.push(`${scope}/${name}`);
    }
  }
  if (!scope || hasPyFiles) {
    for (const name of ["pyproject.toml", "requirements.txt", "requirements-dev.txt", "setup.py"]) {
      if (trackedSet.has(name)) pyManifests.push(name);
    }
  }
  if (hasPyFiles || pyManifests.length > 0) {
    stacks.add("python");
    hasBackend = true;
    hasPythonGoRustMobile = true;
    const pyText = pyManifests
      .map((m) => safeReadText(resolve(repoRoot, m)))
      .join("\n")
      .toLowerCase();
    if (pyText.includes("ruff")) analyzers.add("ruff");
    if (pyText.includes("mypy")) analyzers.add("mypy");
    if (pyText.includes("pyright")) analyzers.add("pyright");
    if (pyText.includes("vulture")) analyzers.add("vulture");
    if (pyText.includes("flake8")) analyzers.add("flake8");
    if (pyText.includes("pytest")) testRunners.add("pytest");
    if (pyText.includes("django")) stacks.add("django");
    if (pyText.includes("fastapi")) stacks.add("fastapi");
    if (pyText.includes("flask")) stacks.add("flask");
  }

  // Go detection
  const hasGoFiles = sourceFiles.some((f) => f.path.endsWith(".go"));
  const hasGoMod = scope ? trackedSet.has(`${scope}/go.mod`) : trackedSet.has("go.mod");
  if (hasGoFiles || hasGoMod) {
    stacks.add("go");
    hasBackend = true;
    hasPythonGoRustMobile = true;
    analyzers.add("go vet");
    testRunners.add("go test");
    if (
      trackedSet.has(".golangci.yml") ||
      trackedSet.has(".golangci.yaml") ||
      (scope && (trackedSet.has(`${scope}/.golangci.yml`) || trackedSet.has(`${scope}/.golangci.yaml`)))
    ) {
      analyzers.add("golangci-lint");
    }
  }

  // Rust detection
  const hasRustFiles = sourceFiles.some((f) => f.path.endsWith(".rs"));
  const hasCargo = scope ? trackedSet.has(`${scope}/Cargo.toml`) : trackedSet.has("Cargo.toml");
  if (hasRustFiles || hasCargo) {
    stacks.add("rust");
    hasBackend = true;
    hasPythonGoRustMobile = true;
    analyzers.add("cargo clippy");
    testRunners.add("cargo test");
  }

  // Other language cues
  if (scopedTrackedLower.some((p) => p.endsWith(".csproj") || p.endsWith(".sln") || p.endsWith(".cs"))) {
    stacks.add("dotnet");
    hasBackend = true;
  }
  const hasRubyFiles = sourceFiles.some((f) => f.path.endsWith(".rb"));
  const hasGemfile = scope ? trackedSet.has(`${scope}/Gemfile`) : trackedSet.has("Gemfile");
  if (hasRubyFiles || hasGemfile) {
    stacks.add("ruby");
    hasBackend = true;
  }
  if (sourceFiles.some((f) => f.path.endsWith(".java") || f.path.endsWith(".kt"))) {
    stacks.add("jvm");
    hasBackend = true;
  }

  // Surface heuristics from source paths
  for (const f of sourceFiles) {
    const p = f.path.toLowerCase();
    const ext = extname(p);
    if (ext === ".css" || ext === ".scss" || ext === ".sass" || ext === ".less") {
      hasStyling = true;
    }
    if (ext === ".tsx" || ext === ".jsx" || ext === ".vue" || ext === ".svelte" || ext === ".html") {
      hasFrontendUi = true;
    }
    if (
      ext === ".sql" ||
      /(^|\/)(api|server|backend|db|database|migrations|routes|controllers|services)\//.test(p)
    ) {
      hasBackend = true;
    }
    if (
      !p.startsWith(".github/workflows/") &&
      /(^|\/)(admin|dashboard|portal|studio|backoffice|workflows|jobs|workers)\//.test(p)
    ) {
      hasAdminOrWorkflowUi = true;
    }
    if (
      ext === ".sh" ||
      ext === ".bash" ||
      ext === ".ps1" ||
      p.startsWith(".github/workflows/") ||
      p.startsWith("scripts/") ||
      basename(p).startsWith("dockerfile")
    ) {
      hasScriptsOrCi = true;
    }
  }

  if (lowerTracked.some((p) => p.startsWith(".github/workflows/"))) {
    hasScriptsOrCi = true;
  }

  // Recommended checklist sections (A-F)
  const checklistSections = [];
  if (hasBackend || (!hasFrontendUi && !hasStyling)) checklistSections.push("A");
  if (hasFrontendUi) checklistSections.push("B");
  if (hasAdminOrWorkflowUi || (hasFrontendUi && hasBackend)) checklistSections.push("C");
  if (hasStyling || hasFrontendUi) checklistSections.push("D");
  if (hasPythonGoRustMobile) checklistSections.push("E");
  if (hasScriptsOrCi || allTracked.length > 0) checklistSections.push("F");

  // Recommended lanes
  const activeLanes = [];
  const skippedLanes = [];
  if (checklistSections.includes("A")) {
    activeLanes.push("Lane 1: Backend, Persistence & API");
  } else {
    skippedLanes.push("Lane 1: Backend, Persistence & API");
  }
  if (checklistSections.includes("B") || !checklistSections.includes("A")) {
    activeLanes.push("Lane 2: Core Domain, Public UI & Primitives");
  } else {
    activeLanes.push("Lane 2: Core Domain / CLI / Library Surface");
  }
  if (checklistSections.includes("C")) {
    activeLanes.push("Lane 3: Stateful Workflows & Integrations");
  } else {
    skippedLanes.push("Lane 3: Stateful Workflows & Integrations");
  }
  if (checklistSections.includes("D") || checklistSections.includes("F")) {
    activeLanes.push("Lane 4: Styling, Assets, Build & Ops Scripts");
  } else {
    skippedLanes.push("Lane 4: Styling, Assets, Build & Ops Scripts");
  }

  return {
    stacks: Array.from(stacks).sort(),
    analyzers: Array.from(analyzers).sort(),
    testRunners: Array.from(testRunners).sort(),
    governingDocs,
    checklistSections,
    activeLanes,
    skippedLanes,
  };
}

function getRecentHotspots(repoRoot, sourcePathSet, limit) {
  const log = runGit(["log", "-n", "30", "--format=", "--name-only"], repoRoot);
  if (log.status !== 0) {
    return { hasCommits: false, hotspots: [] };
  }
  const counts = new Map();
  for (const rawLine of log.stdout.split(/\r?\n/)) {
    const line = rawLine.trim();
    if (!line || !sourcePathSet.has(line)) continue;
    counts.set(line, (counts.get(line) || 0) + 1);
  }
  const hotspots = Array.from(counts.entries())
    .sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0]))
    .slice(0, limit)
    .map(([path, touches]) => ({ path, touches }));
  return { hasCommits: true, hotspots };
}

function renderMarkdown(report) {
  const lines = [];
  lines.push("# Stage 0 Repository Inventory");
  lines.push("");
  lines.push(`- **Repository:** \`${report.repoName}\` (\`${report.repoRoot}\`)`);
  lines.push(`- **Scope:** ${report.scope ? `\`${report.scope}\`` : "Full repository"}`);
  lines.push(`- **Mode:** \`${report.mode}\``);
  lines.push(
    `- **Git Working Tree:** ${
      report.git.clean ? "Clean" : `Dirty (${report.git.dirtyCount} modified/untracked)`
    }`,
  );
  lines.push(
    `- **Tracked Files:** ${report.totals.sourceFiles} source files (${report.totals.totalLines} lines), ${report.totals.excludedFiles} excluded`,
  );
  if (report.largeRepo) {
    lines.push(
      `- **Large-Repo Guard Triggered:** ${report.totals.sourceFiles} source files exceeds threshold (${report.largeThreshold}). Consider scoping by package or using Quick Mode.`,
    );
  }
  lines.push(
    `- **Detected Stacks:** ${report.detected.stacks.length ? report.detected.stacks.join(", ") : "None specific"}`,
  );
  lines.push(
    `- **Installed Static Analyzers:** ${report.detected.analyzers.length ? report.detected.analyzers.join(", ") : "None detected (use targeted read-only searches)"}`,
  );
  lines.push(
    `- **Detected Test Runners:** ${report.detected.testRunners.length ? report.detected.testRunners.join(", ") : "None detected (define explicit smoke checks in Stage 3)"}`,
  );
  lines.push(
    `- **Governing Docs:** ${report.detected.governingDocs.length ? report.detected.governingDocs.join(", ") : "None found"}`,
  );
  lines.push(
    `- **Recommended Checklist Sections:** ${report.detected.checklistSections.join(", ")}`,
  );
  lines.push(`- **Active Lanes:** ${report.detected.activeLanes.join("; ")}`);
  if (report.detected.skippedLanes.length) {
    lines.push(`- **Skipped Lanes:** ${report.detected.skippedLanes.join("; ")}`);
  }

  lines.push("");
  lines.push(`## Largest Source Files (Top ${report.largestFiles.length})`);
  lines.push("");
  if (report.largestFiles.length === 0) {
    lines.push("_No tracked source files matched the selected scope._");
  } else {
    lines.push("| Lines | Path |");
    lines.push("| ---: | :--- |");
    for (const file of report.largestFiles) {
      lines.push(`| ${file.lines} | \`${file.path}\` |`);
    }
  }

  lines.push("");
  lines.push("## Directory Breakdown (Top 15 by LOC)");
  lines.push("");
  if (report.topDirectories.length === 0) {
    lines.push("_None._");
  } else {
    lines.push("| Files | Lines | Directory |");
    lines.push("| ---: | ---: | :--- |");
    for (const dir of report.topDirectories) {
      lines.push(`| ${dir.files} | ${dir.lines} | \`${dir.dir}\` |`);
    }
  }

  if (report.recentHotspots.length > 0) {
    lines.push("");
    lines.push("## Recent Churn Hotspots (Last 30 Commits)");
    lines.push("");
    lines.push("| Touches | Path |");
    lines.push("| ---: | :--- |");
    for (const item of report.recentHotspots) {
      lines.push(`| ${item.touches} | \`${item.path}\` |`);
    }
  }

  return `${lines.join("\n")}\n`;
}

function main() {
  const opts = parseArgs(process.argv.slice(2));
  if (opts.help) {
    usage();
    return;
  }

  const targetDir = resolve(opts.target);
  if (!existsSync(targetDir)) {
    console.error(`Error: Target directory does not exist: ${targetDir}`);
    process.exit(1);
  }

  const rootProbe = runGit(["rev-parse", "--show-toplevel"], targetDir);
  if (rootProbe.status !== 0) {
    console.error(`Error: Not inside a git repository: ${targetDir}`);
    process.exit(1);
  }
  const repoRoot = resolve(rootProbe.stdout.trim());
  const scope = normalizeScope(opts.scope);

  const statusRes = runGit(["status", "--porcelain"], repoRoot);
  const dirtyEntries =
    statusRes.status === 0
      ? statusRes.stdout.split(/\r?\n/).filter((l) => l.trim().length > 0)
      : [];

  const lsRes = runGit(["ls-files", "-z"], repoRoot);
  if (lsRes.status !== 0) {
    console.error(`Error: git ls-files failed: ${lsRes.stderr}`);
    process.exit(1);
  }
  const allTracked = lsRes.stdout
    .split("\0")
    .filter((p) => p.length > 0);
  const scopedTracked = allTracked.filter((p) => matchesScope(p, scope));

  const exclusionCounts = {
    lockfile: 0,
    excludedDir: 0,
    generated: 0,
    binaryOrAsset: 0,
    binaryContent: 0,
    oversized: 0,
    missingOnDisk: 0,
  };

  const sourceFiles = [];
  let totalLines = 0;

  for (const relPath of scopedTracked) {
    const reason = classifyExclusion(relPath);
    if (reason) {
      exclusionCounts[reason] += 1;
      continue;
    }

    const absPath = resolve(repoRoot, relPath);
    if (!existsSync(absPath)) {
      exclusionCounts.missingOnDisk += 1;
      continue;
    }

    let stat;
    try {
      stat = statSync(absPath);
    } catch {
      exclusionCounts.missingOnDisk += 1;
      continue;
    }
    if (!stat.isFile()) continue;
    if (stat.size > MAX_READ_BYTES) {
      exclusionCounts.oversized += 1;
      continue;
    }

    const buf = readFileSync(absPath);
    if (hasNullByte(buf)) {
      exclusionCounts.binaryContent += 1;
      continue;
    }

    const lines = countLinesFromBuffer(buf);
    totalLines += lines;
    sourceFiles.push({ path: relPath, lines, bytes: stat.size });
  }

  sourceFiles.sort((a, b) => b.lines - a.lines || a.path.localeCompare(b.path));

  const dirTotals = new Map();
  for (const file of sourceFiles) {
    const dir = posix.dirname(file.path);
    const entry = dirTotals.get(dir) || { dir, files: 0, lines: 0 };
    entry.files += 1;
    entry.lines += file.lines;
    dirTotals.set(dir, entry);
  }
  const topDirectories = Array.from(dirTotals.values())
    .sort((a, b) => b.lines - a.lines || a.dir.localeCompare(b.dir))
    .slice(0, 15);

  const excludedFiles = Object.values(exclusionCounts).reduce((a, b) => a + b, 0);
  const detected = detectEnvironment(repoRoot, allTracked.filter((path) => !bundledFile(path)), sourceFiles, scope);
  const sourcePathSet = new Set(sourceFiles.map((f) => f.path));
  const churn = getRecentHotspots(repoRoot, sourcePathSet, opts.top);

  const report = {
    repoName: basename(repoRoot),
    repoRoot,
    scope,
    mode: opts.quick ? "quick" : "thorough",
    git: {
      clean: dirtyEntries.length === 0,
      dirtyCount: dirtyEntries.length,
      hasCommits: churn.hasCommits,
    },
    totals: {
      trackedInScope: scopedTracked.length,
      sourceFiles: sourceFiles.length,
      totalLines,
      excludedFiles,
      exclusionCounts,
    },
    largeThreshold: opts.largeThreshold,
    largeRepo: sourceFiles.length > opts.largeThreshold,
    detected,
    largestFiles: sourceFiles.slice(0, opts.top),
    topDirectories,
    recentHotspots: churn.hotspots,
  };

  if (opts.json) {
    console.log(JSON.stringify(report, null, 2));
  } else {
    process.stdout.write(renderMarkdown(report));
  }
}

main();
