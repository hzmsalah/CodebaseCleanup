"""Portable installer checks. Never use the real home or review state."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
NAME = "codebase-cleanup-audit"


class InstallTest(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.home = Path(work.name).resolve() / "home directory"
        self.home.mkdir()
        self.env = dict(os.environ, HOME=str(self.home), USERPROFILE=str(self.home),
                        XDG_STATE_HOME=str(self.home / "state"))
        self.env.pop("CODEBASE_AUDIT_REPORTS", None)
        self.dest = self.home / ".agents/skills" / NAME

    def install(self, *args, success=True):
        p = subprocess.run([sys.executable, "-B", ROOT / "install.py", *args], env=self.env,
                           cwd=self.home, text=True, capture_output=True)
        self.assertEqual(p.returncode == 0, success, p.stdout + p.stderr)
        return p.stdout + p.stderr

    def test_preview_and_idempotent_install(self):
        self.install("--dry-run")
        self.assertEqual(list(self.home.iterdir()), [])
        self.install()
        self.assertIn("Already installed", self.install())
        self.assertEqual(list(self.dest.rglob("SKILL.md")), [self.dest / "SKILL.md"])
        self.assertTrue((self.dest / "assets/template/.github/workflows/ci.yml").is_file())
        self.assertTrue((self.dest / "assets/template/.agents/skills/accessibility/SKILL.md.in").is_file())

    def test_existing_customizations_survive(self):
        self.install()
        marker = self.dest / "SKILL.md"
        marker.write_text("my changes", encoding="utf-8")
        self.install(success=False)
        self.assertEqual(marker.read_text(encoding="utf-8"), "my changes")

    def test_single_project_install(self):
        repo = self.home / "app"
        repo.mkdir()
        self.install("--project", repo)
        self.assertTrue((repo / ".agents/skills" / NAME / "SKILL.md").is_file())
        self.assertFalse(self.dest.exists())

    def test_same_install_separate_project_history(self):
        self.install()
        def command(label, *args):
            cmd = [sys.executable, "-B", "-S", self.dest / "scripts/review_history.py", *args,
                   "--project", label]
            return json.loads(subprocess.check_output(cmd, env=self.env, cwd=self.home))
        for label in ("acme-store", "other-store"):
            project = self.home / label
            project.mkdir()
            (project / "PROJECT.md").write_text("# Guide\n", encoding="utf-8")
            base = command(label, "start", "--repo", f"App={project}")
            self.assertEqual(base["baseline"], "")
            self.assertEqual(base["issues"], [])
            delta = dict(base["template"], revision="demo", scope="fixture",
                         new=[dict(batch="A", key="fixture/issue", area="fixture", title=label,
                                   impact="test", fix="test", check="test", evidence="fixture:2")])
            path = self.home / "delta.json"
            path.write_text(json.dumps(delta), encoding="utf-8")
            published = command(label, "finish", "--input", path)
            self.assertEqual(published["total"], 1)
            self.assertTrue(all(self.home / "state" in Path(p).parents for p in published["files"]))
            self.assertEqual(list(project.iterdir()), [project / "PROJECT.md"])
        for label in ("acme-store", "other-store"):
            self.assertEqual([r["title"] for r in command(label, "start")["issues"]], [label])
            self.assertEqual(command(label, "summary", "--format", "json")["project"], label)
