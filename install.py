#!/usr/bin/env python3
"""Install one complete, standalone Codex skill without changing any other settings."""
import argparse
import os
from pathlib import Path
import shutil
import sys
import tempfile

NAME = "codebase-cleanup-audit"
SOURCE = Path(__file__).resolve().parent / "skills" / NAME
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


def install(root, dry_run):
    if not root.is_dir():
        raise ValueError(f"Choose an existing directory. Missing {root}")
    destination = root / ".agents" / "skills" / NAME
    if SOURCE in destination.resolve().parents:
        raise ValueError("Choose a project outside the installed skill.")
    source = contents(SOURCE)
    for path in ("SKILL.md", "scripts/review_history.py", "assets/template/.github/workflows/ci.yml",
                 "assets/template/.agents/skills/accessibility/SKILL.md.in", "LICENSE", "LICENSE-ProjectDocs"):
        if Path(path) not in source:
            raise ValueError(f"Missing {path}. Extract the whole package including hidden files.")
    if destination.is_symlink() or destination.is_file():
        raise ValueError(f"Existing path left unchanged at {destination}")
    if destination.exists():
        if contents(destination) == source:
            return f"Already installed at {destination}"
        raise ValueError(f"Different copy left unchanged. Move it outside the skills folder before installing. {destination}")
    if dry_run:
        return f"Would install {len(source)} files at {destination}"
    destination.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=destination.parent) as work:
        stage = Path(work) / NAME
        shutil.copytree(SOURCE, stage, ignore=IGNORED, symlinks=True)
        if contents(stage) != source or os.path.lexists(destination):
            raise ValueError("Files changed during installation. Retry from a clean copy.")
        stage.rename(destination)
    return f"Installed at {destination}\nOpen a new Codex session and ask $codebase-cleanup-audit to review your project."


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", type=Path, help="Install only in this existing project. Default is the current user's home.")
    parser.add_argument("--dry-run", action="store_true", help="Show the destination without writing.")
    args = parser.parse_args()
    if sys.version_info < (3, 10):
        parser.error("Use Python 3.10 or later.")
    try:
        print(install((args.project or Path.home()).expanduser().resolve(), args.dry_run))
    except (OSError, ValueError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
