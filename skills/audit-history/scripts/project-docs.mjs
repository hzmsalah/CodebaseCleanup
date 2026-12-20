// Aggregate-only inspection. No target program, Git command or generated command runs.
import { existsSync, lstatSync, readdirSync, readFileSync, realpathSync } from "node:fs";
import { join, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { parseArgs } from "node:util";
import { checkSpecReadiness } from "../assets/template/scripts/check-spec-ready.mjs";
import { inspectRepo } from "./inspect-repo.mjs";
import { localPath, specName } from "./repo-paths.mjs";

function specCounters(root) {
  // Only pass regular files under this explicit target to the bundled checker.
  let bytes = 0;
  function checkFile(file) {
    const info = lstatSync(localPath(root, file));
    bytes += info.size;
    if (!info.isFile() || info.size > 2 * 1024 * 1024 || bytes > 16 * 1024 * 1024) {
      throw new Error("Specification outside inspection limits");
    }
    return info.size;
  }
  const manifest = localPath(root, ".project-spec.json");
  let specFile = "SPEC.md";
  if (existsSync(manifest)) {
    checkFile(manifest);
    specFile = specName(JSON.parse(readFileSync(manifest, "utf8")).specFile ?? specFile);
  }
  const index = localPath(root, specFile);
  if (!existsSync(index)) return { state: "missing" };
  let incomplete = !checkFile(index);
  const specDir = localPath(root, "docs/spec");
  const sections = new Set();
  function walk(dir) {
    for (const item of readdirSync(dir, { withFileTypes: true })) {
      const file = join(dir, item.name);
      if (item.isDirectory()) walk(file);
      else if (item.name.endsWith(".md")) {
        if (!checkFile(file)) incomplete = true;
        if (dir === specDir) sections.add(item.name);
      }
    }
  }
  if (existsSync(specDir)) walk(specDir);
  const check = checkSpecReadiness({ root, specFile });
  const expected = readdirSync(fileURLToPath(new URL("../assets/template/docs/spec/", import.meta.url)));
  const missing = expected.filter((item) => item.endsWith(".md") && !sections.has(item)).length;
  return {
    state: incomplete || missing ? "partial" : check.ready ? "clear" : "draft",
    missing, notes: check.templateNotes.length, tokens: check.rawTokens.length,
    questions: check.openQuestions.length, gaps: check.unmappedTraceability.length,
  };
}

export function projectDocs(target) {
  const root = realpathSync(target);
  const report = inspectRepo(root, { countsOnly: true });
  const inventory = {
    files: report.documentCount, guides: report.buckets["operational-guide"] ?? 0,
    triage: report.buckets["triage-needed"] ?? 0,
    archives: report.buckets["archive-history"] ?? 0,
  };
  try {
    return { ...inventory, ...specCounters(root) };
  } catch {
    return { ...inventory, state: "unchecked" };
  }
}

if (process.argv[1] && resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  const { values } = parseArgs({ options: { target: { type: "string" } } });
  if (!values.target) throw new Error("Provide --target <scope-directory>.");
  console.log(JSON.stringify(projectDocs(values.target)));
}
