"""End-to-end coverage from inert inputs through each output format."""
from datetime import datetime, timezone
import importlib.util
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import review_history as h


def analysis(ratio):
    info = dict(uncompressedDexSizeBytes=12_000_000, r8Json=dict(
        version="8.12.22", r8DexChecksumStatus="EXACT_MATCH",
        stats=dict(shrinkingRatio=.9, optimizationRatio=ratio, obfuscationRatio=.83)))
    return dict(results=[dict(artifactPath="private/path/app.aab",
                              optimization=dict(bundleAnalysisResult=info))])


class Combined(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.root = Path(work.name)
        self.reports = self.root / "reports"
        self.app = self.root / "web folder"
        self.app.mkdir()
        self.base = h.load(self.reports, "Demo")

    def cli(self, *args):
        return subprocess.check_output([sys.executable, "-B", h.__file__, *args,
                                        "--project", "Demo", "--reports", self.reports])

    @unittest.skipUnless(shutil.which("node"), "requires Node 20+")
    def test_readonly_to_combined_outputs(self):
        (self.app / "docs/spec").mkdir(parents=True)
        (self.app / ".project-spec.json").write_text('{"specFile":"Guide.md"}')
        (self.app / "Guide.md").write_text("{{UNPUBLISHED}}")
        (self.app / "docs/spec/15-risks.md").write_text("**Open questions**\n| Q-1 | Why | x | Open |")
        (self.app / "docs/spec/02-requirements.md").write_text("| Requirement | Specified | Proven |\n| X | y | |")
        (self.app / "scripts").mkdir()
        (self.app / "scripts/check-spec-ready.mjs").write_text("throw Error('never execute')")
        (self.app / "scripts/verify-spec-refs.mjs").write_text("throw Error('never execute')")
        installed = self.app / ".agents/skills/codebase-cleanup-audit/assets/template"
        installed.mkdir(parents=True)
        (installed / "Extra.md").write_text("ignored")
        other = self.root / "other"
        other.mkdir()
        (other / "PROJECT.md").write_text("handbook")
        for name, ratio in [("before", .7), ("after", .84)]:
            (self.root / name).write_text(json.dumps(analysis(ratio)))
        def files():
            return {p: p.read_bytes() for p in self.root.rglob("*") if p.is_file()}
        before = files()
        start = json.loads(self.cli("start", "--web", "--repo", f"Web={self.app}",
                                    "--repo", f"Staff={other}", "--android-before", self.root / "before",
                                    "--android-json", self.root / "after"))
        delta = start["template"]
        self.assertNotIn("UNPUBLISHED", str(delta))
        self.assertNotIn("private/path", str(delta))
        self.assertNotIn(str(self.app), str(delta))
        a, b = delta["documentation"]
        self.assertEqual([a[k] for k in ("files", "tokens", "questions", "gaps", "state")],
                         [3, 1, 1, 1, "partial"])
        self.assertEqual((b["state"], b["guides"]), ("missing", 1))
        self.assertEqual(files(), before)
        delta.update(scope="web", revision="a2")
        delta["web"]["html"] = dict(coverage="reviewed", note="<button> demo.html line 10")
        evidence = self.root / "evidence"
        evidence.write_text(h.dumps(delta), encoding="utf-8")
        preview = json.loads(self.cli("finish", "--preview", "--input", evidence))
        self.assertFalse(self.reports.exists())
        self.assertEqual(sum(preview["counts"].values()), 0)
        self.assertEqual(preview["summary"]["plan"], [])
        self.assertIn("+14.00", str(preview["summary"]["android"]))
        excel = importlib.util.find_spec("openpyxl")
        saved = json.loads(self.cli("finish", "--input", evidence, *(["--excel"] if excel else [])))
        self.assertEqual(saved["total"], 0)
        for file in sorted(self.reports.iterdir()):
            if file.suffix in (".md", ".html"):
                content = file.read_text(encoding="utf-8")
                for value in ("W3Schools", "84.00%", "Staff", "Web", "&lt;button&gt;"):
                    self.assertIn(value, content)
                self.assertNotIn("<button>", content)
            elif file.suffix == ".xlsx":
                from openpyxl import load_workbook
                book = load_workbook(file)
                self.assertEqual(book.sheetnames[2:], ["توثيق المشروع", "الويب وSQL",
                                                        "Android DEX", "الحلول والتغييرات"])
                self.assertIn("84.00%", book["Android DEX"]["A3"].value)
                self.assertEqual(book["الويب وSQL"]["A2"].data_type, "s")
                book.close()
        self.assertEqual(json.loads(self.cli("summary", "--format", "json")), saved["summary"])
        fresh = json.loads(self.cli("start"))["template"]
        self.assertEqual((fresh["web"], fresh["android"], fresh["documentation"]), ({}, [], []))

    def test_explicit_android_target_round_trip(self):
        current = self.root / "current.json"
        current.write_text(json.dumps(analysis(.80)))
        start = json.loads(self.cli("start", "--android-json", current, "--android-target", "80"))
        delta = dict(start["template"], scope="Mobile", revision="a3")
        self.assertEqual(delta["android_target"], 80)
        evidence = self.root / "evidence"
        evidence.write_text(h.dumps(delta), encoding="utf-8")
        preview = json.loads(self.cli("finish", "--preview", "--input", evidence))
        self.assertIn("ما اتحققش", preview["summary"]["android"][3])
        saved = json.loads(self.cli("finish", "--input", evidence))
        self.assertEqual(saved["summary"]["android"], preview["summary"]["android"])
        self.assertIn("تعدّي 80%", self.cli("summary").decode())
        fresh = json.loads(self.cli("start", "--android-json", current))["template"]
        self.assertIsNone(fresh["android_target"])
        for override in ({"android_target": 100}, {"android": []}):
            with self.assertRaises(ValueError):
                h.reconcile(self.base, dict(delta, **override), datetime.now(timezone.utc))

    @unittest.skipUnless(shutil.which("node"), "requires Node 20+")
    def test_unsafe_spec_and_coverage(self):
        (self.app / ".project-spec.json").write_text('{"specFile":"../outside.md"}')
        (self.root / "outside.md").write_text("{{secret}}")
        for n in range(202):
            (self.app / f"d{n}.md").write_text("# hello")
        result = h.inspect_docs([f"Web={self.app}"])[0]
        self.assertEqual((result["files"], result["state"]), (202, "unchecked"))
        (self.app / ".project-spec.json").unlink()
        try:
            (self.app / "SPEC.md").symlink_to(self.root / "outside.md")
        except OSError as exc:
            if getattr(exc, "winerror", None) != 1314:
                raise
        else:
            self.assertEqual(h.inspect_docs([f"App={self.app}"])[0]["state"], "unchecked")
        self.assertEqual(h.inspect_docs([f"App={self.app / 'missing'}"])[0]["state"], "unavailable")

    def test_unverified_web_topics_and_modified_counters(self):
        delta = dict(h.template(self.base, web=True), revision="v1", scope="web")
        def run():
            return h.reconcile(self.base, delta, datetime.now(timezone.utc))
        self.assertTrue(all("محتاج فحص" in s for s in run()["summary"]["web"]))
        for row in (dict(coverage="reviewed", note=""), dict(coverage="outside", note="TBD"),
                    dict(coverage="fixed", note="checked"), dict(coverage="pending", other="x")):
            delta["web"]["sql"] = row
            with self.assertRaises(ValueError):
                run()
        delta["web"] = {}
        for invalid in ([dict(state="missing", name="Web")], [dict(state="unknown", name="Web")],
                        [dict(state="unavailable", name="x")]*2, [{}]):
            delta["documentation"] = invalid
            with self.assertRaises(ValueError):
                run()

    def test_comparison_handles_missing_values_and_wrong_categories(self):
        current = self.root / "current"
        current.write_text(json.dumps(analysis(.91)))
        data = h.read_vitals(current)
        previous = dict(data, source="heuristic", optimization=None, shrinking=None, obfuscation=.012)
        lines = " ".join(h.android_lines([previous, data]))
        self.assertIn("غير قابل للمقارنة", lines)
        self.assertIn("1.20%", lines)
        self.assertNotIn("هدف المشروع", lines)
        with self.assertRaises(ValueError):
            h.android_lines([dict(previous, kind="game"), data])
        with self.assertRaises(ValueError):
            h.android_lines([dict(previous, artifact="apk"), data])
