#!/usr/bin/env node
// Checks whether a specification is ready for Phase 1 (or the next phase):
// reports remaining `<!-- TEMPLATE: ... -->` comments, unresolved `{{...}}` placeholders,
// open questions in Section 15 that block work, and unmapped rows in Section 2 traceability.
// Uses Node built-ins only, so it runs offline.
//
//   node scripts/check-spec-ready.mjs [--spec-file SPEC.md] [--report] [--json]
import { existsSync, readdirSync, readFileSync } from "node:fs";
import { dirname, join, relative, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { parseArgs } from "node:util";

const defaultRoot = resolve(dirname(fileURLToPath(import.meta.url)), "..");

function markdownFiles(dir) {
  if (!existsSync(dir)) return [];
  return readdirSync(dir, { withFileTypes: true })
    .sort((a, b) => a.name.localeCompare(b.name))
    .flatMap((entry) => {
      const fullPath = join(dir, entry.name);
      if (entry.isDirectory()) return markdownFiles(fullPath);
      return entry.name.endsWith(".md") ? [fullPath] : [];
    });
}

function detectSpecFile(root, explicit) {
  if (explicit) return explicit;
  const manifestPath = join(root, ".project-spec.json");
  if (existsSync(manifestPath)) {
    try {
      const parsed = JSON.parse(readFileSync(manifestPath, "utf8"));
      if (typeof parsed?.specFile === "string" && parsed.specFile.trim()) return parsed.specFile.trim();
    } catch {
      // Fall back to verify-spec-refs.mjs or SPEC.md.
    }
  }
  const verifyPath = join(root, "scripts", "verify-spec-refs.mjs");
  if (existsSync(verifyPath)) {
    const match = readFileSync(verifyPath, "utf8").match(/join\(root,\s*"([^"]+\.md)"\)/);
    if (match) return match[1];
  }
  return "SPEC.md";
}

function collectPlaceholders(root, files) {
  const templateNotes = [];
  const rawTokens = [];
  for (const file of files) {
    const rel = relative(root, file).replaceAll("\\", "/");
    const lines = readFileSync(file, "utf8").split(/\r?\n/);
    lines.forEach((line, index) => {
      if (/<!--\s*TEMPLATE:/i.test(line)) {
        templateNotes.push({ file: rel, line: index + 1, text: line.trim().slice(0, 100) });
      }
      const tokenMatch = line.match(/\{\{[A-Za-z0-9 _-]+\}\}/);
      if (tokenMatch) {
        rawTokens.push({ file: rel, line: index + 1, token: tokenMatch[0] });
      }
    });
  }
  return { templateNotes, rawTokens };
}

function collectOpenQuestions(risksFile) {
  if (!existsSync(risksFile)) return [];
  const lines = readFileSync(risksFile, "utf8").split(/\r?\n/);
  const openQuestions = [];
  let inTable = false;
  for (let i = 0; i < lines.length; i++) {
    const line = lines[i].trim();
    if (/^\*\*Open questions\*\*/i.test(line)) {
      inTable = true;
      continue;
    }
    if (inTable && /^\*\*/.test(line)) break;
    if (!inTable || !line.startsWith("|")) continue;
    const cells = line.split("|").slice(1, -1).map((cell) => cell.trim());
    if (cells.length < 4 || !/^Q-\d+/i.test(cells[0])) continue;
    const status = cells[3];
    if (/^open\b/i.test(status)) {
      openQuestions.push({
        id: cells[0],
        question: cells[1],
        blocks: cells[2] || "(unspecified)",
        line: i + 1,
      });
    }
  }
  return openQuestions;
}

function collectUnmappedTraceability(reqFile) {
  if (!existsSync(reqFile)) return [];
  const lines = readFileSync(reqFile, "utf8").split(/\r?\n/);
  const unmapped = [];
  let inTable = false;
  for (let i = 0; i < lines.length; i++) {
    const line = lines[i].trim();
    if (/^\|\s*Requirement\b/i.test(line)) {
      inTable = true;
      continue;
    }
    if (inTable && !line.startsWith("|")) break;
    if (!inTable || /^\|\s*-+/.test(line)) continue;
    const cells = line.split("|").slice(1, -1).map((cell) => cell.trim());
    if (cells.length < 3) continue;
    const [requirement, specifiedIn, provenBy] = cells;
    if (!requirement || /<!--\s*TEMPLATE:/i.test(requirement)) {
      unmapped.push({ line: i + 1, requirement: requirement || "(empty row)", reason: "placeholder or empty row" });
    } else if (!specifiedIn || !provenBy) {
      unmapped.push({ line: i + 1, requirement, reason: "missing Specified In or Proven By" });
    }
  }
  return unmapped;
}

/** Audits the specification in root and returns readiness counts and itemized findings. */
export function checkSpecReadiness({ root = defaultRoot, specFile } = {}) {
  const resolvedRoot = resolve(root);
  const indexName = detectSpecFile(resolvedRoot, specFile);
  const indexPath = join(resolvedRoot, indexName);
  const specDir = join(resolvedRoot, "docs", "spec");
  if (!existsSync(indexPath)) throw new Error(`Specification index not found: ${indexName}`);

  const files = [indexPath, ...markdownFiles(specDir)];
  const { templateNotes, rawTokens } = collectPlaceholders(resolvedRoot, files);
  const openQuestions = collectOpenQuestions(join(specDir, "15-risks.md"));
  const unmappedTraceability = collectUnmappedTraceability(join(specDir, "02-requirements.md"));

  const ready = templateNotes.length === 0
    && rawTokens.length === 0
    && openQuestions.length === 0
    && unmappedTraceability.length === 0;

  return {
    root: resolvedRoot,
    specFile: indexName,
    filesChecked: files.length,
    ready,
    templateNotes,
    rawTokens,
    openQuestions,
    unmappedTraceability,
  };
}

/** Formats a checkSpecReadiness() result as human-readable text. */
export function formatReadiness(result) {
  if (result.ready) {
    return `Spec readiness OK: ${result.filesChecked} files checked (${result.specFile}), 0 blockers.`;
  }
  const lines = [
    `Spec readiness incomplete (${result.filesChecked} files checked):`,
    `- Remaining TEMPLATE notes: ${result.templateNotes.length}`,
    `- Unreplaced {{...}} tokens: ${result.rawTokens.length}`,
    `- Open questions (Section 15): ${result.openQuestions.length}`,
    `- Unmapped Section 2 traceability rows: ${result.unmappedTraceability.length}`,
  ];
  if (result.rawTokens.length) {
    lines.push("", "Unreplaced tokens:");
    for (const item of result.rawTokens) lines.push(`  - ${item.file}:${item.line} (${item.token})`);
  }
  if (result.openQuestions.length) {
    lines.push("", "Open questions:");
    for (const item of result.openQuestions) {
      lines.push(`  - ${item.id} (line ${item.line}, blocks ${item.blocks}): ${item.question}`);
    }
  }
  if (result.unmappedTraceability.length) {
    lines.push("", "Section 2 traceability gaps:");
    for (const item of result.unmappedTraceability) {
      lines.push(`  - docs/spec/02-requirements.md:${item.line}: ${item.reason} (${item.requirement})`);
    }
  }
  if (result.templateNotes.length) {
    const byFile = new Map();
    for (const item of result.templateNotes) {
      byFile.set(item.file, (byFile.get(item.file) ?? 0) + 1);
    }
    lines.push("", "Remaining TEMPLATE notes by file:");
    for (const [file, count] of byFile) lines.push(`  - ${file}: ${count}`);
  }
  return lines.join("\n");
}

if (process.argv[1] && resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  const { values } = parseArgs({
    options: {
      "spec-file": { type: "string" },
      report: { type: "boolean", default: false },
      json: { type: "boolean", default: false },
    },
  });
  try {
    const result = checkSpecReadiness({ specFile: values["spec-file"] });
    console.log(values.json ? JSON.stringify(result, null, 2) : formatReadiness(result));
    if (!result.ready && !values.report) process.exitCode = 1;
  } catch (error) {
    console.error(error.message);
    process.exit(2);
  }
}
