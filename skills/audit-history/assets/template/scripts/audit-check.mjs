// The dependency audit (Section 11.3, the CI `security` job and the gate): fails on any high or critical advisory
// unless `scripts/audit-exceptions.json` lists it with a reason, the phase that removes it and an expiry date. An
// expired exception fails too, so nobody forgets one. For npm it audits the production tree and then the full tree
// with development dependencies (D-25): build and test tools run on developers' machines with their credentials.
// Both tools fail closed when advisory evidence, project records or package counts are missing (D-25).
// Moderate and low advisories are counted, not failed.
//
//   node scripts/audit-check.mjs npm <folder>                      e.g. npm frontend
//   node scripts/audit-check.mjs dotnet <solution-or-project>      e.g. dotnet backend/<Solution>.sln
//
// An exception looks like this (one object per advisory; the file starts as []):
//   { "id": "GHSA-xxxx-xxxx-xxxx", "package": "zod", "reason": "Why it can't be exploited here, or why it waits",
//     "removeBy": "Phase H2", "expires": "2026-12-15" }
// Prefer upgrading to adding an exception. Each exception is a decision: record it in Section 14.
import { spawnSync } from "node:child_process";
import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { fileURLToPath } from "node:url";

const knownSeverities = new Set(["low", "moderate", "high", "critical"]);
const dotnetProblemLine = /\bNU190[05]\b|^\s*(?:warn(?:ing)?|error)\s*:/im;

function isRealIsoDate(value) {
  if (!/^\d{4}-\d{2}-\d{2}$/.test(value)) return false;
  const parsed = new Date(`${value}T00:00:00Z`);
  return !Number.isNaN(parsed.valueOf()) && parsed.toISOString().slice(0, 10) === value;
}

/** Validates every audit exception entry and rejects missing fields, invalid dates and expired entries. */
export function validateExceptions(exceptions, today = new Date().toISOString().slice(0, 10)) {
  if (!Array.isArray(exceptions)) throw new Error("Audit exceptions file must be a JSON array.");
  for (const entry of exceptions) {
    const missing = ["id", "package", "reason", "removeBy", "expires"].filter((field) => !entry?.[field]);
    if (missing.length) throw new Error(`Audit exception ${entry?.id ?? "?"} is missing: ${missing.join(", ")}`);
    if (!isRealIsoDate(entry.expires)) {
      throw new Error(`Audit exception ${entry.id} has an invalid expiry date: ${entry.expires}`);
    }
    if (entry.expires <= today) throw new Error(`Audit exception ${entry.id} expired on ${entry.expires}`);
  }
}

function defaultRun(command, args, options = {}) {
  const result = spawnSync(command, args, { encoding: "utf8", maxBuffer: 64 * 1024 * 1024, ...options });
  if (result.error) throw result.error;
  return result;
}

function parseJsonOutput(result, label) {
  const stdout = (result.stdout ?? "").trim();
  const detail = (result.stderr ?? "").trim();
  if (!stdout) {
    throw new Error(`${label} returned no JSON output (exit ${result.status}).${detail ? ` ${detail}` : ""}`);
  }
  try {
    const parsed = JSON.parse(stdout);
    if (!parsed || typeof parsed !== "object" || Array.isArray(parsed)) {
      throw new Error("expected a JSON object");
    }
    return parsed;
  } catch (cause) {
    throw new Error(
      `${label} returned invalid JSON (exit ${result.status}): ${cause.message}.${detail ? ` ${detail}` : ""}`,
    );
  }
}

/** Parses one `npm audit --json` result and fails closed if the report or dependency counts are missing. */
export function parseNpmReport(result, target, tree) {
  const report = parseJsonOutput(result, `npm audit (${tree}) of ${target}`);
  const hasVulnerabilities = report.vulnerabilities !== null && typeof report.vulnerabilities === "object"
    && !Array.isArray(report.vulnerabilities);
  if (![0, 1].includes(result.status) || report.error || !hasVulnerabilities) {
    throw new Error(`npm audit did not return a report (exit ${result.status}): ${report.error?.summary ?? ""}`);
  }
  const dependencies = report.metadata?.dependencies ?? {};
  if (!(dependencies.prod > 0)) {
    throw new Error(`npm audit found no production dependencies in ${target}; is its package-lock.json there?`);
  }
  // A full audit that counts no development dependencies didn't audit them; never let it pass as if it had.
  if (tree === "full" && !(dependencies.dev > 0)) {
    throw new Error(`The full audit of ${target} saw no development dependencies; check its package-lock.json.`);
  }
  // A record's `via` holds the advisories found in that package itself (objects) and the vulnerable packages it
  // depends on (strings). The objects are enough: every advisory is listed once, on the package that has it.
  return Object.values(report.vulnerabilities)
    .flatMap((record) => (Array.isArray(record?.via) ? record.via : []).filter((item) => typeof item === "object"))
    .map((item) => {
      const severity = String(item.severity ?? "").toLowerCase();
      if (!knownSeverities.has(severity)) {
        throw new Error(`npm audit reported an unknown severity for ${item.name ?? "?"}: ${item.severity}`);
      }
      return {
        package: item.name, id: item.url?.split("/").at(-1) ?? item.title, severity, tree,
      };
    });
}

/** Parses `dotnet list package --vulnerable --format json`, failing closed on missing projects or warnings. */
export function parseDotnetReport(result, target) {
  const stderr = (result.stderr ?? "").trim();
  if (result.status !== 0) {
    throw new Error(`dotnet list package failed (exit ${result.status}); run dotnet restore first. ${stderr}`);
  }
  if (dotnetProblemLine.test(stderr)) {
    throw new Error(`dotnet list package reported audit warnings or errors for ${target}: ${stderr}`);
  }
  const report = parseJsonOutput(result, `dotnet list package for ${target}`);
  const projectProblems = Array.isArray(report.projects)
    ? report.projects.flatMap((project) => project?.problems ?? [])
    : [];
  const problems = [...(report.problems ?? []), ...projectProblems];
  if (!Array.isArray(report.projects) || report.projects.length === 0 || problems.length) {
    const summary = problems.map((problem) => problem?.text ?? String(problem)).join("; ");
    throw new Error(
      `dotnet list package returned incomplete audit data for ${target}; run dotnet restore first. ${summary}`.trim(),
    );
  }
  const missingFrameworks = report.projects.filter(
    (project) => !Array.isArray(project?.frameworks) || project.frameworks.length === 0,
  );
  if (missingFrameworks.length) {
    const names = missingFrameworks.map((project) => project?.path ?? "unknown project").join(", ");
    throw new Error(`dotnet list package returned no audited frameworks for: ${names}`);
  }
  return report.projects
    .flatMap((project) => project.frameworks)
    .flatMap((framework) => [...(framework.topLevelPackages ?? []), ...(framework.transitivePackages ?? [])])
    .flatMap((pkg) => (pkg.vulnerabilities ?? []).map((vulnerability) => {
      const severity = String(vulnerability?.severity ?? "").toLowerCase();
      if (!knownSeverities.has(severity)) {
        throw new Error(`dotnet list package reported an unknown severity for ${pkg.id}: ${vulnerability?.severity}`);
      }
      return {
        package: pkg.id,
        id: vulnerability.advisoryurl?.split("/").at(-1) ?? "unknown",
        severity,
      };
    }));
}

function npmBothTrees(target, runCommand) {
  // npm is a .cmd file on Windows, so it needs the shell; the command itself is fixed.
  const audit = (tree) => {
    const flag = tree === "production" ? "--omit=dev" : "--include=dev";
    return parseNpmReport(runCommand(`npm audit ${flag} --json`, [], { cwd: target, shell: true }), target, tree);
  };
  const production = audit("production");
  const seen = new Set(production.map((advisory) => `${advisory.package} ${advisory.id}`));
  const developmentOnly = audit("full")
    .filter((advisory) => !seen.has(`${advisory.package} ${advisory.id}`))
    .map((advisory) => ({ ...advisory, tree: "development" }));
  return [...production, ...developmentOnly];
}

function dotnetAdvisories(target, runCommand) {
  const args = ["list", target, "package", "--vulnerable", "--include-transitive", "--format", "json"];
  return parseDotnetReport(runCommand("dotnet", args), target);
}

/** Runs the npm or .NET dependency audit against the dated exception list and returns whether it passed. */
export function runAudit({
  tool,
  target,
  exceptions,
  today = new Date().toISOString().slice(0, 10),
  runCommand = defaultRun,
  log = console.log,
  error = console.error,
}) {
  validateExceptions(exceptions, today);
  const advisories = tool === "npm" ? npmBothTrees(target, runCommand) : dotnetAdvisories(target, runCommand);
  const severe = advisories.filter((advisory) => ["high", "critical"].includes(advisory.severity));
  const unique = [...new Map(severe.map((advisory) => [`${advisory.package} ${advisory.id}`, advisory])).values()];
  const used = new Set();
  const disallowed = [];

  for (const advisory of unique) {
    const entry = exceptions.find(
      (candidate) => candidate.id === advisory.id && candidate.package === advisory.package,
    );
    if (entry) {
      used.add(entry);
      log(`Allowed until ${entry.expires}: ${advisory.package} ${advisory.id} (${entry.removeBy})`);
    } else {
      const where = advisory.tree === "development" ? " (development dependency)" : "";
      error(`Not allowed: ${advisory.severity} ${advisory.package} ${advisory.id}${where}`);
      disallowed.push(advisory);
    }
  }
  for (const entry of exceptions.filter((candidate) => !used.has(candidate))) {
    log(`Not seen in this audit: ${entry.package} ${entry.id}. Remove it once no audit reports it.`);
  }
  log(`${tool} audit of ${target}: ${advisories.length} advisories, ${unique.length} high or critical.`);
  return { ok: disallowed.length === 0, advisories, severe: unique, disallowed };
}

if (process.argv[1] && resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  const [tool, target] = process.argv.slice(2);
  if (!["npm", "dotnet"].includes(tool) || !target) {
    console.error("Usage: node scripts/audit-check.mjs npm <folder> | dotnet <solution-or-project>");
    process.exit(2);
  }
  const exceptions = JSON.parse(readFileSync(new URL("./audit-exceptions.json", import.meta.url), "utf8"));
  const outcome = runAudit({ tool, target, exceptions });
  if (!outcome.ok) process.exitCode = 1;
}
