#!/usr/bin/env node
// Applies an approved documentation-segmentation plan to an existing repository:
// moves files via `git mv` (preserving history), prepends non-normative headers idempotently,
// and rewrites relative Markdown links across the repository so links stay intact.
//
//   node scripts/segment-docs.mjs --target <dir> --plan <triage.json> [--dry-run]
//
// Plan JSON: array of { "from": "OLD.md", "to": "docs/history/old.md", "kind": "history|guide|brief|keep",
//                       "supersededBy": "docs/spec/06-api.md" (optional) }
import { bundledFile, localPath } from "./repo-paths.mjs";
import { execFileSync } from "node:child_process";
import { existsSync, mkdirSync, readdirSync, readFileSync, renameSync, writeFileSync } from "node:fs";
import { dirname, join, posix, relative, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { parseArgs } from "node:util";

const validKinds = new Set(["history", "guide", "brief", "keep"]);
const ignoredDirs = new Set([".git", "node_modules", "dist", "build", ".next", "bin", "obj", "target", ".venv"]);

function toPosix(filePath) {
  return filePath.replaceAll("\\", "/");
}

function safeRelative(root, rawPath, label) {
  if (typeof rawPath !== "string" || !rawPath.trim()) throw new Error(`Missing "${label}" in plan action.`);
  const full = resolve(root, rawPath);
  const rel = toPosix(relative(root, full));
  if (!rel || rel.startsWith("..") || rel.includes(":")) {
    throw new Error(`Path "${rawPath}" (${label}) escapes target directory.`);
  }
  if (rel.split("/").includes(".git") || bundledFile(rel)) throw new Error("Protected path.");
  localPath(root, full);
  return { rel, full };
}

function listMarkdownFiles(dir, root = dir, out = []) {
  for (const entry of readdirSync(dir, { withFileTypes: true })) {
    if (entry.isDirectory()) {
      if (ignoredDirs.has(entry.name) || bundledFile(toPosix(relative(root, join(dir, entry.name))))) continue;
      listMarkdownFiles(join(dir, entry.name), root, out);
    } else if (entry.isFile() && entry.name.endsWith(".md")) {
      out.push(toPosix(relative(root, join(dir, entry.name))));
    }
  }
  return out;
}

function isGitTracked(root, relPath) {
  try {
    execFileSync("git", ["ls-files", "--error-unmatch", "--", relPath], { cwd: root, stdio: "ignore" });
    return true;
  } catch {
    return false;
  }
}

function buildHeader(kind, destRel, supersededBy) {
  if (kind === "keep") return "";
  if (kind === "history") {
    let header = "History, not specification.\n\n";
    if (supersededBy) {
      const relTarget = posix.relative(posix.dirname(destRel), supersededBy) || posix.basename(supersededBy);
      header += `> Superseded by [\`${supersededBy}\`](${relTarget}).\n\n`;
    }
    return header;
  }
  if (kind === "guide") {
    return "> Guide, not specification. Where this differs from `SPEC.md`, `SPEC.md` wins.\n\n";
  }
  return "> Background, not specification. Where this differs from `SPEC.md`, `SPEC.md` wins.\n\n";
}

function prependHeaderIdempotent(content, kind, destRel, supersededBy) {
  const header = buildHeader(kind, destRel, supersededBy);
  if (!header) return { content, added: false };
  const preview = content.split(/\r?\n/).slice(0, 5).join("\n");
  if (/^(?:>\s*)?(History|Guide|Background), not specification\./im.test(preview)) {
    return { content, added: false };
  }
  return { content: `${header}${content}`, added: true };
}

function rewriteLinks(content, oldFileRel, newFileRel, movedMap) {
  let rewrites = 0;
  const oldDir = posix.dirname(oldFileRel);
  const newDir = posix.dirname(newFileRel);
  const updated = content.replace(/(!?\[[^\]]*\]\()([^)\s]+)(\))/g, (full, prefix, rawTarget, suffix) => {
    if (/^(?:[a-z][a-z0-9+.-]*:|#|\/)/i.test(rawTarget)) return full;
    const hashIndex = rawTarget.indexOf("#");
    const targetPath = hashIndex >= 0 ? rawTarget.slice(0, hashIndex) : rawTarget;
    const anchor = hashIndex >= 0 ? rawTarget.slice(hashIndex) : "";
    if (!targetPath) return full;

    const resolvedOld = posix.normalize(posix.join(oldDir, targetPath));
    const resolvedNew = movedMap.get(resolvedOld) ?? resolvedOld;
    if (resolvedNew === resolvedOld && oldDir === newDir) return full;

    let nextRelative = posix.relative(newDir, resolvedNew);
    if (!nextRelative) nextRelative = posix.basename(resolvedNew);
    const replacement = `${nextRelative}${anchor}`;
    if (replacement === rawTarget) return full;
    rewrites++;
    return `${prefix}${replacement}${suffix}`;
  });
  return { content: updated, rewrites };
}

/** Validates and applies a documentation-segmentation plan inside targetDir. */
export function segmentDocs({ target = process.cwd(), actions, dryRun = false }) {
  const root = resolve(target);
  if (!existsSync(root)) throw new Error(`Target directory does not exist: ${root}`);
  if (!Array.isArray(actions) || actions.length === 0) {
    throw new Error("Plan must be a non-empty array of { from, to, kind } actions.");
  }

  const seenFrom = new Set();
  const seenTo = new Set();
  const plan = actions.map((action) => {
    const from = safeRelative(root, action?.from, "from");
    const to = safeRelative(root, action?.to, "to");
    const kind = action?.kind ?? "keep";
    if (!validKinds.has(kind)) throw new Error(`Invalid kind "${kind}" for ${from.rel}.`);
    if (!existsSync(from.full)) throw new Error(`Source doc not found: ${from.rel}`);
    if (from.rel !== to.rel && existsSync(to.full)) {
      throw new Error(`Destination already exists (refusing to overwrite): ${to.rel}`);
    }
    if (seenFrom.has(from.rel)) throw new Error(`Duplicate source path in plan: ${from.rel}`);
    if (seenTo.has(to.rel)) throw new Error(`Duplicate destination path in plan: ${to.rel}`);
    seenFrom.add(from.rel);
    seenTo.add(to.rel);
    const supersededBy = action?.supersededBy ? safeRelative(root, action.supersededBy, "supersededBy").rel : null;
    return { from: from.rel, fromFull: from.full, to: to.rel, toFull: to.full, kind, supersededBy };
  });

  const movedMap = new Map(plan.map((item) => [item.from, item.to]));
  const hasGit = existsSync(join(root, ".git"));
  const allMdBefore = listMarkdownFiles(root);
  for (const item of plan) {
    if (!allMdBefore.includes(item.from) || !item.to.endsWith(".md")) {
      throw new Error("Choose Markdown files included in the inventory.");
    }
  }
  const originalContent = new Map(
    allMdBefore.map((rel) => [rel, readFileSync(localPath(root, rel), "utf8").replace(/\r\n/g, "\n")]),
  );

  const moved = [];
  const headersAdded = [];
  const linksUpdated = [];

  for (const item of plan) {
    const useGitMv = hasGit && item.from !== item.to && isGitTracked(root, item.from);
    if (!dryRun && item.from !== item.to) {
      mkdirSync(dirname(item.toFull), { recursive: true });
      if (useGitMv) execFileSync("git", ["mv", "--", item.from, item.to], { cwd: root, stdio: "ignore" });
      else renameSync(item.fromFull, item.toFull);
    }
    moved.push({ from: item.from, to: item.to, via: item.from === item.to ? "in-place" : useGitMv ? "git mv" : "mv" });
  }

  for (const oldRel of allMdBefore) {
    const newRel = movedMap.get(oldRel) ?? oldRel;
    const planItem = plan.find((item) => item.from === oldRel);
    let content = originalContent.get(oldRel);
    const rewritten = rewriteLinks(content, oldRel, newRel, movedMap);
    content = rewritten.content;
    if (rewritten.rewrites > 0) linksUpdated.push({ file: newRel, count: rewritten.rewrites });

    let headerAdded = false;
    if (planItem) {
      const stamped = prependHeaderIdempotent(content, planItem.kind, newRel, planItem.supersededBy);
      content = stamped.content;
      headerAdded = stamped.added;
      if (headerAdded) headersAdded.push(newRel);
    }

    if (!dryRun && (rewritten.rewrites > 0 || headerAdded)) {
      writeFileSync(join(root, newRel), content);
    }
  }

  return { root, dryRun, moved, headersAdded, linksUpdated };
}

if (process.argv[1] && resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  const { values } = parseArgs({
    options: {
      target: { type: "string", default: process.cwd() },
      plan: { type: "string" },
      "dry-run": { type: "boolean", default: false },
    },
  });
  if (!values.plan) {
    console.error("Usage: node scripts/segment-docs.mjs --target <dir> --plan <triage.json> [--dry-run]");
    process.exit(2);
  }
  try {
    const raw = JSON.parse(readFileSync(resolve(values.plan), "utf8"));
    const actions = Array.isArray(raw) ? raw : raw?.actions;
    const result = segmentDocs({ target: values.target, actions, dryRun: values["dry-run"] });
    const verb = result.dryRun ? "Would process" : "Processed";
    console.log(
      `${verb} ${result.moved.length} doc(s) in ${result.root}: `
      + `${result.headersAdded.length} header(s) added, ${result.linksUpdated.length} file(s) with rewritten links.`,
    );
    for (const item of result.moved) console.log(`  - ${item.from} -> ${item.to} (${item.via})`);
  } catch (error) {
    console.error(error.message);
    process.exit(2);
  }
}
