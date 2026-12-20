// Gate step 0b (Section 11.5, CQ-02): no source line over 120 characters.
//
//   node scripts/check-line-length.mjs                  every tracked file (the default)
//   node scripts/check-line-length.mjs --changed        only lines added or changed since the merge base of main,
//                                                       including uncommitted lines and every untracked line (D-23)
//   node scripts/check-line-length.mjs --changed --base <ref>   compare with another base
//
// Use --changed in an existing project until its quality pass brings old code into line (README, "Applying it to
// an existing project"). In CI it needs the full history: `fetch-depth: 0` on checkout.
// Add the project's source extensions and generated folders below.
import { execFileSync, spawnSync } from "node:child_process";
import { existsSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { extname, join, resolve } from "node:path";

const limit = 120;
const extensions = new Set([".cs", ".ts", ".tsx", ".mjs", ".cjs", ".js", ".jsx"]);
const generatedFolders = ["Migrations", "node_modules"];
const gitOptions = { encoding: "utf8", maxBuffer: 64 * 1024 * 1024 };
const gitOutput = (...args) => execFileSync("git", args, gitOptions);
const git = (...args) => gitOutput(...args).split("\0").filter(Boolean);
const patchOptions = [
  "--text", "--unified=0", "--inter-hunk-context=0", "--submodule=short",
  "--no-relative", "--no-color", "--no-ext-diff", "--no-textconv",
];

function rawFiles(output) {
  // NUL-delimited raw records keep spaces, Unicode and quoted characters out of path parsing.
  const fields = output.split("\0");
  const files = [];
  let index = 0;
  while (fields[index]) {
    const status = fields[index++].split(" ").at(-1);
    const oldFile = fields[index++];
    const file = /^[RC]/.test(status) ? fields[index++] : oldFile;
    files.push({ oldFile, file, status });
  }
  return { files, patch: fields.slice(index + 1).join("\0") };
}

function patchHunks(patch) {
  return [...patch.matchAll(/^@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@/gm)]
    .map((match) => ({
      newStart: Number(match[3]), newCount: Number(match[4] ?? 1),
    }));
}

function diffFiles(...revisions) {
  const args = ["diff", "--raw", "-z", "--find-renames", ...patchOptions, ...revisions, "--"];
  const candidates = rawFiles(gitOutput(...args)).files.filter(({ file }) => isCheckedPath(file));
  // Discover paths without patches first: lockfiles and other unchecked diffs can be very large.
  const paths = [...new Set(candidates.flatMap(({ oldFile, file }) => [oldFile, file]).filter(isCheckedPath))];
  if (!paths.length) return [];
  const { files, patch } = rawFiles(gitOutput(...args.slice(0, -1), "--patch", "--",
    ...paths.map((file) => `:(literal)${file}`)));
  const patches = patch.split(/^diff --git /m).slice(1);
  if (patches.length !== files.length) {
    throw new Error(`Git diff returned ${files.length} files but ${patches.length} patches.`);
  }
  return files.map((file, index) => ({
    ...file, hunks: patchHunks(patches[index]),
  }));
}

function addedLines(hunks) {
  const lines = new Set();
  for (const { newStart, newCount } of hunks) {
    for (let line = newStart; line < newStart + newCount; line++) lines.add(line);
  }
  return lines;
}

function allLines(file) {
  const content = readFileSync(file, "utf8").split(/\r?\n/);
  if (content.at(-1) === "") content.pop();
  return new Set(content.map((_, index) => index + 1));
}

function linesFromOrigin(base, baseFile, file) {
  // Follow renames in both diffs before comparing content: a net diff can lose a heavily edited rename.
  // Comparing the original blob also excludes branch edits restored to base in the working tree.
  const directory = mkdtempSync(join(tmpdir(), "line-origin-"));
  try {
    const original = join(directory, "original");
    writeFileSync(original, gitOutput("show", `${base}:${baseFile}`));
    const result = spawnSync("git", [
      "diff", "--no-index", ...patchOptions, "--", original, resolve(file),
    ], gitOptions);
    // --no-index returns 1 for an ordinary content difference, and >1 for an error.
    if (result.error) throw result.error;
    if (result.status !== 0 && result.status !== 1) throw new Error(result.stderr || "Git content diff failed.");
    return addedLines(patchHunks(result.stdout));
  } finally {
    rmSync(directory, { recursive: true, force: true });
  }
}

function changedLines() {
  const baseIndex = process.argv.indexOf("--base");
  const hasLocalMain = gitOutput("branch", "--list", "main").trim();
  const baseRef = baseIndex > -1 ? process.argv[baseIndex + 1] : hasLocalMain ? "main" : "origin/main";
  const base = gitOutput("merge-base", "HEAD", baseRef).trim();
  const files = new Map();
  for (const { oldFile, file, status, hunks } of diffFiles(base, "HEAD")) {
    if (status === "D") continue;
    const baseFile = status === "A" || !isCheckedPath(oldFile) ? null : oldFile;
    const lines = addedLines(hunks);
    files.set(file, { baseFile, lines });
  }
  for (const { oldFile, file, status } of diffFiles("HEAD")) {
    const committed = files.get(oldFile);
    files.delete(oldFile);
    if (status === "D" || !isChecked(file)) continue;
    const baseFile = committed ? committed.baseFile : status === "A" || !isCheckedPath(oldFile) ? null : oldFile;
    const lines = baseFile === null ? allLines(file) : linesFromOrigin(base, baseFile, file);
    files.set(file, { baseFile, lines });
  }
  for (const file of git("ls-files", "-z", "--others", "--exclude-standard")) {
    if (!isChecked(file)) continue;
    files.set(file, { baseFile: null, lines: allLines(file) });
  }
  return new Map([...files]
    .filter(([file, { lines }]) => lines.size && isChecked(file))
    .map(([file, { lines }]) => [file, lines]));
}

function isCheckedPath(file) {
  const name = file.split("/").at(-1);
  return (
    extensions.has(extname(file)) &&
    !file.split("/").some((part) => generatedFolders.includes(part)) &&
    !file.endsWith(".Designer.cs") &&
    !file.endsWith("ModelSnapshot.cs") &&
    !file.endsWith(".min.js") &&
    name !== "next-env.d.ts" &&
    !/(?:^|[.-])lock(?:file)?(?:[.-]|$)/i.test(name)
  );
}

function isChecked(file) {
  return isCheckedPath(file) && existsSync(file);
}

const changedOnly = process.argv.includes("--changed");
const changes = changedOnly ? changedLines() : null;
const files = changes ? [...changes.keys()] : git("ls-files", "-z").filter(isChecked);
let failures = 0;
let checkedLines = 0;
for (const file of files) {
  readFileSync(file, "utf8")
    .split(/\r?\n/)
    .forEach((line, index) => {
      if (changes && !changes.get(file).has(index + 1)) return;
      checkedLines++;
      const length = [...line].length;
      if (length > limit) {
        console.log(`${file}:${index + 1} (${length})`);
        failures++;
      }
    });
}
const scope = changedOnly ? `${checkedLines} changed lines in ${files.length} files` : "all tracked files";
if (failures) console.error(`${failures} lines exceed ${limit} characters (${scope}).`);
else console.log(`Line length check passed (${scope}).`);
process.exitCode = failures ? 1 : 0;
