#!/usr/bin/env python3
"""Install one or all modular skills from CodebaseCleanup without touching other settings."""
import argparse
import os
from pathlib import Path
import shutil
import sys
import tempfile

SKILLS_ROOT = Path(__file__).resolve().parent / "skills"
ALL_SKILLS = (
    "codebase-cleanup-audit",
    "api-server-performance",
    "android-vitals",
    "audit-history",
    "project-audit",
)
REQUIRED_FILES = {
    "codebase-cleanup-audit": ("SKILL.md", "LICENSE", "scripts/inventory.mjs", "references/lane-checklists.md"),
    "api-server-performance": ("SKILL.md", "LICENSE", "scripts/api_window.py", "scripts/compare_windows.py"),
    "android-vitals": ("SKILL.md", "LICENSE", "scripts/android_vitals.py", "references/android-vitals.md"),
    "audit-history": (
        "SKILL.md",
        "LICENSE",
        "LICENSE-ProjectDocs",
        "scripts/review_history.py",
        "assets/template/.github/workflows/ci.yml",
        "assets/template/.agents/skills/accessibility/SKILL.md.in",
    ),
    "project-audit": ("SKILL.md", "LICENSE"),
}
IGNORED = shutil.ignore_patterns(".git", "__pycache__", "*.pyc", ".DS_Store", ".pytest_cache")


def contents(folder):
    """Compare actual files, including hidden template data, without following symlinks."""
    result = {}
    for parent, dirs, files in os.walk(folder):
        excluded = IGNORED(parent, dirs + files)
        dirs[:] = [entry for entry in dirs if entry not in excluded]
        for name in dirs + files:
            current = Path(parent) / name
            if name in excluded:
                continue
            if current.is_symlink():
                raise ValueError(f"Refusing to copy or overwrite a symbolic link at {current}")
            if name in files:
                if not current.is_file():
                    raise ValueError(f"Expected regular file at {current}")
                result[current.relative_to(folder)] = current.read_bytes()
    return result


def install_one(name, root, dry_run):
    source_dir = SKILLS_ROOT / name
    if not source_dir.is_dir():
        raise ValueError(f"Unknown or missing skill directory: {name}")
    destination = root / ".agents" / "skills" / name
    if source_dir in destination.resolve().parents:
        raise ValueError("Choose a project outside the installed skill.")
    source = contents(source_dir)
    for rel in REQUIRED_FILES.get(name, ("SKILL.md",)):
        if Path(rel) not in source:
            raise ValueError(f"Missing {name}/{rel}. Extract the whole package including hidden files.")
    if destination.is_symlink() or destination.is_file():
        raise ValueError(f"Existing path left unchanged at {destination}")
    if destination.exists():
        if contents(destination) == source:
            return f"Already installed: {destination}"
        raise ValueError(f"Different copy left unchanged. Move it outside the skills folder before installing: {destination}")
    if dry_run:
        return f"Would install {name} ({len(source)} files) at {destination}"
    destination.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=destination.parent) as work:
        stage = Path(work) / name
        shutil.copytree(source_dir, stage, ignore=IGNORED, symlinks=True)
        if contents(stage) != source or os.path.lexists(destination):
            raise ValueError(f"Files changed during installation of {name}. Retry from a clean copy.")
        stage.rename(destination)
    return f"Installed {name} at {destination}"


def install(root, dry_run, selected=None):
    if not root.is_dir():
        raise ValueError(f"Choose an existing directory. Missing {root}")
    names = tuple(dict.fromkeys(selected)) if selected else ALL_SKILLS
    for name in names:
        if name not in ALL_SKILLS:
            raise ValueError(f"Unknown skill '{name}'. Choose from: {', '.join(ALL_SKILLS)}")
    # Pre-validate every requested skill before writing any directory so partial installs cannot occur.
    messages = []
    for name in names:
        messages.append(install_one(name, root, dry_run=True))
    if dry_run:
        return "\n".join(messages)
    results = [install_one(name, root, dry_run=False) for name in names]
    if any(line.startswith("Installed ") for line in results):
        results.append(
            "Open a new session and run /project-audit (full suite) or /codebase-cleanup-audit (lean code audit)."
        )
    return "\n".join(results)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", type=Path, help="Install only in this existing project. Default is the current user's home.")
    parser.add_argument("--skill", action="append", choices=ALL_SKILLS,
                        help="Install only specific skill(s) (repeatable). Default installs all 5 skills.")
    parser.add_argument("--dry-run", action="store_true", help="Show destinations without writing.")
    args = parser.parse_args()
    if sys.version_info < (3, 10):
        parser.error("Use Python 3.10 or later.")
    try:
        print(install((args.project or Path.home()).expanduser().resolve(), args.dry_run, args.skill))
    except (OSError, ValueError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
