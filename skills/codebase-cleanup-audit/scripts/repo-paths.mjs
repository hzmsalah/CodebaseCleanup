// Keep bundled templates passive and prevent project paths from following symlinks.
import { lstatSync } from "node:fs";
import { isAbsolute, join, relative, resolve, sep } from "node:path";

export function bundledFile(path) {
  return /(?:^|\/)(?:(?:\.agents|\.claude|\.codex|\.cursor)\/skills|skills)\/(?:codebase-cleanup-audit|api-server-performance|android-vitals|audit-history|project-audit)(?:\/|$)/.test(path);
}

export function localPath(root, path) {
  const rel = relative(root, resolve(root, path));
  if (!rel || isAbsolute(rel) || rel.split(sep).includes("..")) {
    throw new Error("Expected a path inside the selected folder.");
  }
  let current = root;
  for (const part of rel.split(sep)) {
    current = join(current, part);
    const info = lstatSync(current, { throwIfNoEntry: false });
    if (!info) break;
    if (info.isSymbolicLink() || !(info.isFile() || info.isDirectory())) {
      throw new Error("Skipped a symbolic link or special file.");
    }
    if (info.isFile() && info.nlink > 1) throw new Error("Skipped a shared hard link.");
  }
  return resolve(root, path);
}

export function specName(value) {
  if (typeof value !== "string" || !/^[A-Za-z0-9._-]+\.md$/.test(value)) {
    throw new Error("Use a plain Markdown spec filename.");
  }
  return value;
}
