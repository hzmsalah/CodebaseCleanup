import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import { mkdirSync, mkdtempSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import test from "node:test";

const script = fileURLToPath(new URL("../../scripts/check-line-length.mjs", import.meta.url));
const longLine = "x".repeat(121); // One past the Section 11.5, CQ-02 limit.

function repository(t, initial = "short\n") {
  const directory = mkdtempSync(join(tmpdir(), "line-length-"));
  t.after(() => rmSync(directory, { recursive: true, force: true }));
  const git = (...args) => {
    const result = spawnSync("git", args, { cwd: directory, encoding: "utf8" });
    assert.equal(result.status, 0, result.stderr);
    return result.stdout;
  };
  const write = (content, file = "source.js") => {
    mkdirSync(dirname(join(directory, file)), { recursive: true });
    writeFileSync(join(directory, file), content);
  };
  const commit = () => {
    git("add", ".");
    git("commit", "-m", "Save fixture");
  };
  const check = (...args) => spawnSync(process.execPath, [script, ...args], {
    cwd: directory,
    encoding: "utf8",
  });
  git("init", "--initial-branch=main");
  git("config", "user.email", "fixture@example.invalid");
  git("config", "user.name", "Line length fixture");
  git("config", "core.autocrlf", "false");
  git("config", "commit.gpgsign", "false");
  write(initial);
  commit();
  git("switch", "-c", "feature");
  return { git, write, commit, check };
}

function assertChanged(result, { failures = "", lines = 1, files = 1 } = {}) {
  assert.equal(result.status, failures ? 1 : 0, result.stderr);
  const scope = `${lines} changed lines in ${files} files`;
  if (failures) {
    assert.equal(result.stdout.trim(), failures);
    const count = failures.split("\n").length;
    assert.equal(result.stderr.trim(), `${count} lines exceed 120 characters (${scope}).`);
  } else {
    assert.equal(result.stdout.trim(), `Line length check passed (${scope}).`);
    assert.equal(result.stderr, "");
  }
}

test("a committed long line added by the branch fails", (t) => {
  const repo = repository(t);
  repo.write(`short\n${longLine}\n`);
  repo.commit();
  assertChanged(repo.check("--changed"), { failures: "source.js:2 (121)" });
});

test("an old long line passes when the branch changes another line in its file", (t) => {
  const repo = repository(t, `${longLine}\nshort\n`);
  repo.write(`${longLine}\nchanged\n`);
  repo.commit();
  assertChanged(repo.check("--changed"));
});

test("a short line changed into a long line fails", (t) => {
  const repo = repository(t);
  repo.write(`${longLine}\n`);
  repo.commit();
  assertChanged(repo.check("--changed"), { failures: "source.js:1 (121)" });
});

test("an uncommitted long line fails", (t) => {
  const repo = repository(t);
  repo.write(`short\n${longLine}\n`);
  assertChanged(repo.check("--changed"), { failures: "source.js:2 (121)" });
});

test("every line of an untracked file is checked", (t) => {
  const repo = repository(t);
  repo.write(`short\n${longLine}\n`, "untracked.js");
  assertChanged(repo.check("--changed"), { failures: "untracked.js:2 (121)", lines: 2 });
});

test("a renamed file with no new long line passes", (t) => {
  const repo = repository(t, `${longLine}\nshort\n`);
  repo.git("mv", "source.js", "renamed file.js");
  repo.commit();
  assertChanged(repo.check("--changed"), { lines: 0, files: 0 });
});

test("without --changed an old long line still fails", (t) => {
  const repo = repository(t, `${longLine}\n`);
  const result = repo.check();
  assert.equal(result.status, 1);
  assert.equal(result.stdout.trim(), "source.js:1 (121)");
  assert.equal(result.stderr.trim(), "1 lines exceed 120 characters (all tracked files).");
});

test("a working-tree insertion shifts a committed long line to its current line number", (t) => {
  const repo = repository(t, "first\nlast\n");
  repo.write(`first\n${longLine}\nlast\n`);
  repo.commit();
  repo.write(`inserted\nfirst\n${longLine}\nlast\n`);
  assertChanged(repo.check("--changed"), { failures: "source.js:3 (121)", lines: 2 });
});

test("a working-tree deletion shifts a committed long line without checking its old neighbour", (t) => {
  const repo = repository(t, `first\nsecond\n${longLine}\nlast\n`);
  repo.write(`first\nsecond\n${longLine}\n${longLine}\nlast\n`);
  repo.commit();
  repo.write(`second\n${longLine}\n${longLine}\nlast\n`);
  assertChanged(repo.check("--changed"), { failures: "source.js:3 (121)" });
});

test("deleting the only committed addition leaves no changed lines to check", (t) => {
  const repo = repository(t, `${longLine}\nshort\n`);
  repo.write(`${longLine}\nshort\n${longLine}\n`);
  repo.commit();
  repo.write(`${longLine}\nshort\n`);
  assertChanged(repo.check("--changed"), { lines: 0, files: 0 });
});

test("a pure deletion never treats the new-side hunk start as a changed line", (t) => {
  const repo = repository(t, `${longLine}\nremove\n`);
  repo.write(`${longLine}\n`);
  repo.commit();
  assertChanged(repo.check("--changed"), { lines: 0, files: 0 });
});

test("staged and unstaged edits are both included and overlapping edits count once", (t) => {
  const repo = repository(t, "first\nsecond\nthird\n");
  repo.write("committed\nsecond\nthird\n");
  repo.commit();
  repo.write("staged\nsecond\nthird\n");
  repo.git("add", ".");
  repo.write(`staged\nsecond\n${longLine}\n`);
  assertChanged(repo.check("--changed"), { failures: "source.js:3 (121)", lines: 2 });
});

test("a staged rename preserves the committed addition's path and line selection", (t) => {
  const repo = repository(t, `${longLine}\nshort\n`);
  repo.write(`${longLine}\nshort\n${longLine}\n`);
  repo.commit();
  repo.git("mv", "source.js", "renamed file.js");
  assertChanged(repo.check("--changed"), { failures: "renamed file.js:3 (121)" });
});

test("--base uses the merge base with the requested ref", (t) => {
  const repo = repository(t);
  repo.write(`short\n${longLine}\n`);
  repo.commit();
  repo.git("branch", "accepted");
  repo.write(`short\n${longLine}\nnew short line\n`);
  repo.commit();
  assertChanged(repo.check("--changed", "--base", "accepted"));
});

test("spaces and Unicode paths work with CRLF and no final newline", (t) => {
  const repo = repository(t, "first\r\nsecond\r\n");
  repo.git("mv", "source.js", "source café.js");
  repo.commit();
  repo.write(`first\r\n${longLine}`, "source café.js");
  assertChanged(repo.check("--changed"), { failures: "source café.js:2 (121)" });
});

test("the 120 character boundary counts Unicode code points", (t) => {
  const repo = repository(t);
  repo.write(`${"🍳".repeat(120)}\n${"🍳".repeat(121)}\n`);
  assertChanged(repo.check("--changed"), { failures: "source.js:2 (121)", lines: 2 });
});

test("untracked files retain the existing source and generated-file filters", (t) => {
  const repo = repository(t);
  for (const file of ["notes.md", "source.min.js", "next-env.d.ts", "package-lock.js"]) {
    repo.write(`${longLine}\n`, file);
  }
  assertChanged(repo.check("--changed"), { lines: 0, files: 0 });
});

test("a deleted tracked file contributes no lines", (t) => {
  const repo = repository(t, `${longLine}\n`);
  repo.git("rm", "source.js");
  assertChanged(repo.check("--changed"), { lines: 0, files: 0 });
});

test("Git inter-hunk context cannot include an untouched long line", (t) => {
  const repo = repository(t, `first\n${longLine}\nlast\n`);
  repo.git("config", "diff.interHunkContext", "1");
  repo.write(`changed first\n${longLine}\nchanged last\n`);
  repo.commit();
  assertChanged(repo.check("--changed"), { lines: 2 });
});

test("a non-source patch larger than 1 MiB cannot overflow the checker", (t) => {
  const repo = repository(t);
  repo.write("{}\n", "package-lock.json");
  repo.commit();
  repo.write(`${"large lockfile entry\n".repeat(60000)}`, "package-lock.json");
  repo.write("changed\n");
  assertChanged(repo.check("--changed"));
  repo.commit();
  assertChanged(repo.check("--changed"));
});

test("submodule log output cannot shift a source patch", (t) => {
  const repo = repository(t);
  const first = repo.git("rev-parse", "HEAD").trim();
  repo.git("update-index", "--add", "--cacheinfo", `160000,${first},a-submodule`);
  repo.git("commit", "-m", "Add fixture gitlink");
  const second = repo.git("rev-parse", "HEAD").trim();
  repo.git("update-index", "--cacheinfo", `160000,${second},a-submodule`);
  repo.write(`${longLine}\n`);
  repo.git("add", "source.js");
  repo.git("commit", "-m", "Change fixture gitlink and source");
  repo.git("config", "diff.submodule", "log");
  assertChanged(repo.check("--changed"), { failures: "source.js:1 (121)" });
});

test("a tracked source with NUL bytes checks long lines in both modes", (t) => {
  const repo = repository(t, "nul\0byte\nshort\n");
  repo.write(`changed\0byte\n${longLine}\n`);
  repo.commit();
  assertChanged(repo.check("--changed"), { failures: "source.js:2 (121)", lines: 2 });
  const full = repo.check();
  assert.equal(full.status, 1);
  assert.equal(full.stdout.trim(), "source.js:2 (121)");
  assert.equal(full.stderr.trim(), "1 lines exceed 120 characters (all tracked files).");
});

test("restoring an inherited long line to main leaves no changed lines", (t) => {
  const repo = repository(t, `${longLine}\nshort\n`);
  repo.write("edited\nshort\n");
  repo.commit();
  repo.git("checkout", "main", "--", "source.js");
  assertChanged(repo.check("--changed"), { lines: 0, files: 0 });
});

test("renaming an unchecked extension to source checks every destination line", (t) => {
  const repo = repository(t);
  repo.write(`${longLine}\n`, "notes.md");
  repo.commit();
  repo.git("branch", "-f", "main", "HEAD");
  repo.git("mv", "notes.md", "notes.js");
  repo.commit();
  assertChanged(repo.check("--changed"), { failures: "notes.js:1 (121)" });
});

test("multiple failing lines across subdirectories report every current location", (t) => {
  const repo = repository(t);
  repo.write(`${longLine}\nshort\n${longLine}\n`, "app/products/[id]/page.tsx");
  repo.write(`${longLine}\n`, "lib/policy.js");
  repo.commit();
  assertChanged(repo.check("--changed"), {
    failures: "app/products/[id]/page.tsx:1 (121)\napp/products/[id]/page.tsx:3 (121)\nlib/policy.js:1 (121)",
    lines: 4,
    files: 2,
  });
});

test("restoring base content follows committed and working-tree renames", (t) => {
  const anchors = "unchanged anchor\n".repeat(30);
  const repo = repository(t, `${longLine}\n${anchors}`);
  repo.git("mv", "source.js", "committed.js");
  repo.write(`edited\n${anchors}`, "committed.js");
  repo.commit();
  repo.git("mv", "committed.js", "working.js");
  repo.write(`${longLine}\n${anchors}`, "working.js");
  assertChanged(repo.check("--changed"), { lines: 0, files: 0 });
});

test("an uncommitted rename from an unchecked extension checks the destination", (t) => {
  const repo = repository(t);
  repo.write(`${longLine}\n`, "notes.md");
  repo.commit();
  repo.git("branch", "-f", "main", "HEAD");
  repo.git("mv", "notes.md", "notes.js");
  assertChanged(repo.check("--changed"), { failures: "notes.js:1 (121)" });
});
