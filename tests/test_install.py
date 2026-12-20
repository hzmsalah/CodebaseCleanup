"""Portable multi-skill installer checks. Never use the real home or review state."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
ALL_SKILLS = (
    "codebase-cleanup-audit",
    "api-server-performance",
    "android-vitals",
    "audit-history",
    "project-audit",
)


class InstallTest(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.home = Path(work.name).resolve() / "home directory"
        self.home.mkdir()
        self.env = dict(os.environ, HOME=str(self.home), USERPROFILE=str(self.home),
                        XDG_STATE_HOME=str(self.home / "state"))
        self.env.pop("CODEBASE_AUDIT_REPORTS", None)
        self.skills_dir = self.home / ".agents" / "skills"

    def install(self, *args, success=True):
        p = subprocess.run([sys.executable, "-B", ROOT / "install.py", *args], env=self.env,
                           cwd=self.home, text=True, encoding="utf-8", capture_output=True)
        self.assertEqual(p.returncode == 0, success, p.stdout + p.stderr)
        return p.stdout + p.stderr

    def test_preview_and_idempotent_full_suite_install(self):
        self.install("--dry-run")
        self.assertEqual(list(self.home.iterdir()), [])
        self.install()
        self.assertIn("Already installed", self.install())
        for name in ALL_SKILLS:
            dest = self.skills_dir / name
            self.assertEqual(list(dest.rglob("SKILL.md")), [dest / "SKILL.md"])
        hist = self.skills_dir / "audit-history"
        self.assertTrue((hist / "assets/template/.github/workflows/ci.yml").is_file())
        self.assertTrue((hist / "assets/template/.agents/skills/accessibility/SKILL.md.in").is_file())

    def test_single_skill_install_isolated(self):
        self.install("--skill", "codebase-cleanup-audit")
        self.assertEqual([p.name for p in self.skills_dir.iterdir()], ["codebase-cleanup-audit"])
        self.assertTrue((self.skills_dir / "codebase-cleanup-audit/SKILL.md").is_file())

    def test_existing_customizations_survive(self):
        self.install("--skill", "codebase-cleanup-audit")
        marker = self.skills_dir / "codebase-cleanup-audit/SKILL.md"
        marker.write_text("my changes", encoding="utf-8")
        self.install(success=False)
        self.assertEqual(marker.read_text(encoding="utf-8"), "my changes")
        # Pre-validation prevents partial writes of other skills when one conflicts.
        self.assertFalse((self.skills_dir / "project-audit").exists())

    def test_single_project_install(self):
        repo = self.home / "app"
        repo.mkdir()
        self.install("--project", repo, "--skill", "api-server-performance")
        self.assertTrue((repo / ".agents/skills/api-server-performance/SKILL.md").is_file())
        self.assertFalse(self.skills_dir.exists())

    def test_same_install_separate_project_history(self):
        self.install()
        hist_script = self.skills_dir / "audit-history/scripts/review_history.py"
        def command(label, *args):
            cmd = [sys.executable, "-B", "-S", hist_script, *args, "--project", label]
            return json.loads(subprocess.check_output(cmd, env=self.env, cwd=self.home, encoding="utf-8"))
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
            published = command(label, "finish", "--input", path, "--lang", "en")
            self.assertEqual(published["total"], 1)
            self.assertTrue(all(self.home / "state" in Path(p).parents for p in published["files"]))
            self.assertEqual(list(project.iterdir()), [project / "PROJECT.md"])
        for label in ("acme-store", "other-store"):
            self.assertEqual([r["title"] for r in command(label, "start")["issues"]], [label])
            self.assertEqual(command(label, "summary", "--lang", "en", "--format", "json")["project"], label)
