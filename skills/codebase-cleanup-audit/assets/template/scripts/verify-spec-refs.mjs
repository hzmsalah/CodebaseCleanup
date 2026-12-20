#!/usr/bin/env node
// Checks that the split specification still hangs together (SPEC.md Section 0):
// every spec file is listed in the index, every "Section N" reference points to a real heading,
// and every relative link in the spec resolves. Uses Node built-ins only, so it runs offline.
import { existsSync, readdirSync, readFileSync } from "node:fs";
import { dirname, join, relative, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const root = resolve(dirname(fileURLToPath(import.meta.url)), "..");
const specDir = join(root, "docs", "spec");
const indexPath = join(root, "SPEC.md"); // Rename here if the index is renamed.
const problems = [];
const report = (file, line, message) => problems.push(`${relative(root, file)}:${line}: ${message}`);
const read = (file) => readFileSync(file, "utf8");

function markdownFiles(dir) {
  if (!existsSync(dir)) return [];
  return readdirSync(dir, { withFileTypes: true }).flatMap((entry) => {
    const path = join(dir, entry.name);
    if (entry.isDirectory()) return markdownFiles(path);
    return entry.name.endsWith(".md") ? [path] : [];
  });
}

// 1. Collect every numbered heading ("## 7.", "### 7.4", "#### …" are not numbered).
const specFiles = markdownFiles(specDir).sort();
const headings = new Map();
for (const file of [indexPath, ...specFiles]) {
  read(file)
    .split("\n")
    .forEach((text, i) => {
      const match = text.match(/^#{2,3} (\d+(?:\.\d+)?)[. ]/);
      if (!match) return;
      const number = match[1];
      if (headings.has(number))
        report(file, i + 1, `Section ${number} is also defined in ${headings.get(number)}`);
      else headings.set(number, relative(root, file));
    });
}

// 2. Each spec file holds the section its name says, and the index lists every file.
const index = read(indexPath);
for (const file of specFiles) {
  const name = relative(root, file).replaceAll("\\", "/");
  const prefix = Number(name.match(/docs\/spec\/(\d+)-/)?.[1]);
  if (Number.isNaN(prefix))
    report(file, 1, "Spec file names must start with their section number, e.g. 07-domain.md");
  else if (headings.get(String(prefix)) !== relative(root, file))
    report(file, 1, `Expected the "## ${prefix}." heading in this file`);
  if (!index.includes(`(${name})`)) report(indexPath, 1, `The index does not link ${name}`);
}

// 3. Every "Section N" reference resolves, in the spec, AGENTS.md and the skills.
const referencePattern = /Sections? (\d+(?:\.\d+)?)((?:(?:, | and |–| or )\d+(?:\.\d+)?)*)/g;
const referencingFiles = [
  indexPath,
  ...specFiles,
  join(root, "AGENTS.md"),
  ...markdownFiles(join(root, ".agents")),
];
for (const file of referencingFiles) {
  read(file)
    .split("\n")
    .forEach((text, i) => {
      for (const match of text.matchAll(referencePattern)) {
        const numbers = [match[1], ...(match[2].match(/\d+(?:\.\d+)?/g) ?? [])];
        for (const number of numbers)
          if (!headings.has(number)) report(file, i + 1, `"Section ${number}" has no matching heading`);
      }
    });
}

// 4. Section numbers in the reading map exist.
const readingMap = index.split("## Reading map")[1] ?? "";
readingMap.split("\n").forEach((row) => {
  const cells = row.split("|").map((cell) => cell.trim());
  if (cells.length < 4 || !/^[\d., ]+$/.test(cells[2] ?? "")) return;
  for (const number of cells[2]
    .split(",")
    .map((n) => n.trim())
    .filter(Boolean))
    if (!headings.has(number))
      report(indexPath, 1, `Reading map lists Section ${number}, which has no heading`);
});

// 5. Relative links in the spec point to files that exist.
for (const file of [indexPath, ...specFiles]) {
  read(file)
    .split("\n")
    .forEach((text, i) => {
      for (const [, target] of text.matchAll(/\]\(([^)#\s]+)(?:#[^)]*)?\)/g)) {
        if (/^[a-z]+:/i.test(target)) continue;
        if (!existsSync(resolve(dirname(file), target))) report(file, i + 1, `Broken link: ${target}`);
      }
    });
}

if (problems.length > 0) {
  console.error(`Spec reference check failed (${problems.length}):\n${problems.join("\n")}`);
  process.exit(1);
}
console.log(`Spec references OK: ${headings.size} sections in ${specFiles.length + 1} files.`);
