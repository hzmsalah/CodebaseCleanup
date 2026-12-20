import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import { fileURLToPath } from "node:url";
import test from "node:test";
import { parseDotnetReport, parseNpmReport, runAudit, validateExceptions } from "../../scripts/audit-check.mjs";

const script = fileURLToPath(new URL("../../scripts/audit-check.mjs", import.meta.url));
const today = "2026-12-05";

function dotnetJson(projects, problems = []) {
  return JSON.stringify({ version: 1, problems, projects });
}

function dotnetProject(path, { topLevelPackages = [], transitivePackages = [], problems } = {}) {
  const project = { path, frameworks: [{ framework: "net10.0", topLevelPackages, transitivePackages }] };
  if (problems) project.problems = problems;
  return project;
}

function npmJson({ vulnerabilities = {}, prod = 10, dev = 5, error } = {}) {
  return JSON.stringify({
    ...(error ? { error } : {}),
    vulnerabilities,
    metadata: { dependencies: { prod, dev } },
  });
}

function npmAdvisory(name, id, severity) {
  return { via: [{ name, url: `https://github.com/advisories/${id}`, severity }] };
}

test("CLI rejects missing or unknown arguments with exit 2", () => {
  const missing = spawnSync(process.execPath, [script], { encoding: "utf8" });
  assert.equal(missing.status, 2);
  assert.match(missing.stderr, /Usage:/);

  const unknown = spawnSync(process.execPath, [script, "pip", "app"], { encoding: "utf8" });
  assert.equal(unknown.status, 2);
});

test("validateExceptions accepts active dates and rejects expired, missing or impossible dates", () => {
  validateExceptions([{
    id: "GHSA-1111-2222-3333", package: "example", reason: "Waiting on major upgrade",
    removeBy: "Phase 4", expires: "2026-12-31",
  }], today);

  assert.throws(() => validateExceptions([{
    id: "GHSA-1111-2222-3333", package: "example", reason: "Expired",
    removeBy: "Phase 4", expires: "2026-12-05",
  }], today), /expired/i);

  assert.throws(() => validateExceptions([{
    id: "GHSA-1111-2222-3333", package: "example", reason: "Bad date",
    removeBy: "Phase 4", expires: "2026-02-30",
  }], today), /invalid expiry date/i);

  assert.throws(() => validateExceptions([{
    id: "GHSA-1111-2222-3333", package: "example", expires: "2026-12-31",
  }], today), /missing: reason, removeBy/);
});

test("dotnet audit fails closed on errors, missing advisory data, empty projects and missing frameworks", () => {
  const cleanProject = dotnetProject("backend/App.Api/App.Api.csproj");

  assert.deepEqual(parseDotnetReport({ status: 0, stdout: dotnetJson([cleanProject]), stderr: "" }, "app.sln"), []);

  assert.throws(() => parseDotnetReport({ status: 1, stdout: "", stderr: "restore needed" }, "app.sln"), /failed/);
  assert.throws(() => parseDotnetReport({ status: 0, stdout: "", stderr: "" }, "app.sln"), /no JSON output/);
  assert.throws(() => parseDotnetReport({ status: 0, stdout: "not json", stderr: "" }, "app.sln"), /invalid JSON/);
  assert.throws(() => parseDotnetReport({ status: 0, stdout: dotnetJson([]), stderr: "" }, "app.sln"), /incomplete/);

  assert.throws(() => parseDotnetReport({
    status: 0,
    stdout: dotnetJson([cleanProject], [{ level: "warn", text: "NU1900: Audit source had no vulnerability data." }]),
    stderr: "",
  }, "app.sln"), /NU1900/);

  assert.throws(() => parseDotnetReport({
    status: 0,
    stdout: dotnetJson([dotnetProject("backend/App.Api/App.Api.csproj", {
      problems: [{ level: "warn", text: "NU1905: Audit source did not provide any vulnerability data." }],
    })]),
    stderr: "",
  }, "app.sln"), /NU1905/);

  assert.throws(() => parseDotnetReport({
    status: 0,
    stdout: dotnetJson([{ path: "backend/App.Api/App.Api.csproj", frameworks: [] }]),
    stderr: "",
  }, "app.sln"), /no audited frameworks/);

  assert.throws(() => parseDotnetReport({
    status: 0,
    stdout: dotnetJson([cleanProject]),
    stderr: "  warn : Audit source did not provide any vulnerability data.",
  }, "app.sln"), /audit warnings or errors/);

  assert.throws(() => parseDotnetReport({
    status: 0,
    stdout: dotnetJson([dotnetProject("backend/App.Api/App.Api.csproj", {
      topLevelPackages: [{
        id: "Pkg",
        vulnerabilities: [{ severity: "Severe", advisoryurl: "https://github.com/advisories/GHSA-1" }],
      }],
    })]),
    stderr: "",
  }, "app.sln"), /unknown severity/);
});

test("npm audit fails closed on missing reports, registry errors and missing prod or dev dependency counts", () => {
  assert.deepEqual(parseNpmReport({ status: 0, stdout: npmJson(), stderr: "" }, "frontend", "production"), []);

  assert.throws(() => parseNpmReport({ status: 1, stdout: "", stderr: "ENOTFOUND" }, "frontend", "production"),
    /no JSON output/);
  assert.throws(() => parseNpmReport({
    status: 1,
    stdout: npmJson({ error: { summary: "offline registry unreachable" } }),
    stderr: "",
  }, "frontend", "production"), /offline registry unreachable/);
  assert.throws(() => parseNpmReport({
    status: 0, stdout: npmJson({ prod: 0, dev: 5 }), stderr: "",
  }, "frontend", "production"), /no production dependencies/);
  assert.throws(() => parseNpmReport({
    status: 0, stdout: npmJson({ prod: 10, dev: 0 }), stderr: "",
  }, "frontend", "full"), /no development dependencies/);
});

test("runAudit enforces high/critical findings in both npm trees and honours unexpired exceptions", () => {
  const logs = [];
  const errors = [];
  const stub = (command) => {
    if (command.includes("--omit=dev")) {
      return {
        status: 1,
        stdout: npmJson({
          vulnerabilities: {
            "prod-mod": npmAdvisory("prod-mod", "GHSA-mod-1", "moderate"),
            "prod-high": npmAdvisory("prod-high", "GHSA-high-1", "high"),
          },
        }),
        stderr: "",
      };
    }
    return {
      status: 1,
      stdout: npmJson({
        vulnerabilities: {
          "prod-mod": npmAdvisory("prod-mod", "GHSA-mod-1", "moderate"),
          "prod-high": npmAdvisory("prod-high", "GHSA-high-1", "high"),
          "dev-crit": npmAdvisory("dev-crit", "GHSA-crit-2", "critical"),
        },
      }),
      stderr: "",
    };
  };

  const blocked = runAudit({
    tool: "npm", target: "frontend", exceptions: [], today,
    runCommand: stub, log: (line) => logs.push(line), error: (line) => errors.push(line),
  });
  assert.equal(blocked.ok, false);
  assert.equal(blocked.disallowed.length, 2);
  assert.ok(errors.some((line) => line.includes("prod-high") && !line.includes("development dependency")));
  assert.ok(errors.some((line) => line.includes("dev-crit") && line.includes("(development dependency)")));

  logs.length = 0;
  errors.length = 0;
  const allowed = runAudit({
    tool: "npm",
    target: "frontend",
    exceptions: [
      { id: "GHSA-high-1", package: "prod-high", reason: "Not reachable", removeBy: "Phase 3", expires: "2026-12-20" },
      { id: "GHSA-crit-2", package: "dev-crit", reason: "Upstream fix pending", removeBy: "Phase 3",
        expires: "2026-12-20" },
      { id: "GHSA-old-9", package: "old-pkg", reason: "Already removed", removeBy: "Phase 2", expires: "2026-12-20" },
    ],
    today,
    runCommand: stub,
    log: (line) => logs.push(line),
    error: (line) => errors.push(line),
  });
  assert.equal(allowed.ok, true);
  assert.equal(errors.length, 0);
  assert.ok(logs.some((line) => line.includes("Not seen in this audit: old-pkg GHSA-old-9")));
});

test("runAudit reports high and critical .NET advisories from top-level and transitive packages", () => {
  const errors = [];
  const outcome = runAudit({
    tool: "dotnet",
    target: "backend/App.sln",
    exceptions: [],
    today,
    runCommand: () => ({
      status: 0,
      stdout: dotnetJson([
        dotnetProject("backend/App.Api/App.Api.csproj", {
          topLevelPackages: [{
            id: "LowPkg",
            vulnerabilities: [{ severity: "Moderate", advisoryurl: "https://github.com/advisories/GHSA-mod-1" }],
          }],
          transitivePackages: [{
            id: "DeepPkg",
            vulnerabilities: [{ severity: "High", advisoryurl: "https://github.com/advisories/GHSA-deep-1" }],
          }],
        }),
      ]),
      stderr: "",
    }),
    log: () => {},
    error: (line) => errors.push(line),
  });
  assert.equal(outcome.ok, false);
  assert.equal(outcome.disallowed.length, 1);
  assert.match(errors[0], /high DeepPkg GHSA-deep-1/);
});
