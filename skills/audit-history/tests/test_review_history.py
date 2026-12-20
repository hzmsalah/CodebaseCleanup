"""End-to-end history checks, isolated from user reports and repositories."""
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import review_history as h


def finding(n):
    return dict(batch="A", key=f"cart/price-{n}", area="cart", title=f"Price {n}", impact="wrong total",
                fix="round once", check="two items", evidence=f"calc.py:{n}")


def fixed(n):
    return dict(id=f"A-{n:02}", outcome="fixed", evidence="calc.py:20, repeated totals now match",
                test="test_total passed, two items", passed=True, all_cases=True)


class History(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.temp = Path(tmp.name)
        self.folder = self.temp / "reports"
        self.base = h.load(self.folder, "Demo")
        self.t = datetime(2026, 1, 1, tzinfo=timezone.utc)

    def run_review(self, checks=(), new=(), rev="v1"):
        delta = dict(h.template(self.base), revision=rev, scope="quick", checks=list(checks), new=list(new))
        return h.reconcile(self.base, delta, self.t)

    def seed(self, n=4):
        report = self.run_review(new=[finding(i) for i in range(n)])
        h.publish(self.folder, report)
        self.base = h.load(self.folder, "Demo")
        self.t = self.t.replace(microsecond=7)
        return report

    def test_all_five_states_and_no_silent_removal(self):
        self.seed()
        report = self.run_review([dict(id="A-01", outcome="present", evidence="calc.py:1"),
                                  dict(id="A-02", outcome="partial", evidence="cart now correct",
                                       remaining="tax still wrong"), fixed(3)], [finding(5)], "v2")
        self.assertEqual(report["counts"], dict.fromkeys(h.STATES, 1))
        self.assertEqual([i["status"] for i in report["issues"]],
                         [h.OPEN, h.PARTIAL, h.FIXED, h.UNKNOWN, h.NEW])
        self.assertEqual(report["issues"][3]["previous"], h.NEW)
        self.assertEqual(report["issues"][4]["id"], "A-05")
        self.assertEqual(report["issues"][4]["previous"], "")
        paths = h.publish(self.folder, report)
        self.assertEqual(len(paths), 4)
        self.assertEqual({Path(p).suffix for p in paths if "-Audit-Summary-" in p}, {".md", ".html"})
        self.assertEqual(len(list(self.folder.glob("*.json"))), 2)
        self.assertEqual(h.load(self.folder, "Demo")["issues"], report["issues"])

    def test_omitted_then_reopened(self):
        self.seed(1)
        result = self.run_review([fixed(1)], rev="v2")
        self.base["issues"] = result["issues"]
        missed = self.run_review(rev="v3")
        row = missed["issues"][0]
        self.assertEqual((row["status"], row["previous"], row["last_verified"]),
                         (h.UNKNOWN, h.FIXED, "v2"))
        self.assertFalse(row["test"])
        self.assertEqual(row["last_test"],fixed(1)["test"])
        self.base["issues"] = missed["issues"]
        reopened = self.run_review([dict(id="A-01", outcome="present", evidence="calc.py:10")], rev="v4")
        self.assertEqual(reopened["issues"][0]["id"], "A-01")
        self.assertIn("رجعت", reopened["issues"][0]["reason"])
        self.assertEqual(reopened["issues"][0]["status"], h.OPEN)

    def test_missing_test_or_evidence_never_means_fixed(self):
        self.seed(1)
        for delta in [dict(all_cases=False), dict(passed=False), dict(evidence=" "), dict(test=""), dict(evidence="—"), dict(test="n/a"),
                      dict(remaining="not mobile"), dict(outcome="partial", remaining=""),
                      dict(outcome="present", evidence="")]:
            with self.subTest(delta=delta):
                self.assertEqual(self.run_review([dict(fixed(1), **delta)])["counts"][h.UNKNOWN], 1)
        with self.assertRaises(ValueError):
            self.run_review([dict(fixed(1), passed="true")])

    def test_reject_duplicates_unknown_ids_and_unproven_new(self):
        self.seed(1)
        for issues in [[finding(0)], [dict(finding(0), title="title changed")],
                       [dict(finding(8), title="  PRICE    0 ")], [dict(finding(8), evidence="")]]:
            with self.assertRaises(ValueError):
                self.run_review(new=issues)
        for checks in [[fixed(2)], [fixed(1), fixed(1)], [dict(fixed(1), status=h.FIXED)]]:
            with self.assertRaises(ValueError):
                self.run_review(checks)
        with self.assertRaises(ValueError):
            h.parse(b'{"checks":[],"checks":[]}')

    def test_legacy_combined_wins_and_retains_old_ids(self):
        self.folder.mkdir()
        for kind in ["Combined-Review", "Performance-Audit", "Review"]:
            (self.folder / f"Demo-{kind}-2026-01-01-AR.xlsx").write_bytes(b"fixture")
        record = {k:v for k,v in finding(1).items() if k in h.FIELDS}
        with patch.object(h, "read_legacy", return_value=[dict(record, id="A-09")]):
            self.base = h.load(self.folder, "Demo")
            self.assertIn("Combined", self.base["baseline"])
            report = self.run_review(new=[finding(3)])
            self.assertEqual([r["id"] for r in report["issues"]], ["A-09","A-10"])
            self.assertEqual(report["issues"][0]["status"], h.UNKNOWN)
        (self.folder / "Demo-Review-2026-01-02-AR.xlsx").touch()
        with self.assertRaises(ValueError):
            h.load(self.folder, "Demo")

    def test_other_projects_and_older_mtime(self):
        self.seed(1)
        self.assertEqual(h.load(self.folder, "DemoOther")["issues"], [])
        older = self.folder / self.base["baseline"]
        h.publish(self.folder, self.run_review([fixed(1)]))
        os.utime(older, (1900000000, 1900000000))
        self.assertEqual(h.load(self.folder, "Demo")["issues"][0]["status"], h.FIXED)
        for invalid in ["../Demo", "*", ""]:
            with self.assertRaises(ValueError):
                h.load(self.folder, invalid)

    def test_incomplete_or_corrupt_latest_fails_closed(self):
        self.seed(1)
        path = self.folder / (h.filename("Demo", self.t) + ".json")
        path.write_bytes(b"broken")
        with self.assertRaises(ValueError):
            h.load(self.folder, "Demo")
        report = self.run_review()
        report["issues"][0]["title"] = "edited"
        path.write_text(h.dumps(report), encoding="utf-8")
        with self.assertRaises(ValueError):
            h.load(self.folder, "Demo")
        path.unlink()
        try:
            path.symlink_to(self.folder / self.base["baseline"])
        except OSError as exc:
            if getattr(exc, "winerror", None) != 1314:
                raise
        else:
            with self.assertRaises(ValueError):
                h.load(self.folder, "Demo")

    def test_no_fallback_when_newest_json_missing_or_legacy_is_newer(self):
        self.seed(1)
        sibling = self.folder / (h.filename("Demo", self.t) + ".md")
        sibling.touch()
        with self.assertRaises(ValueError):
            h.load(self.folder, "Demo")
        sibling.unlink()
        (self.folder / "Demo-Review-2026-03-01-AR.xlsx").touch()
        with self.assertRaises(ValueError):
            h.load(self.folder, "Demo")

    def test_stale_input_and_publish_cannot_drop_a_concurrent_review(self):
        old = dict(h.template(self.base), revision="old", scope="full")
        self.seed()
        with self.assertRaises(ValueError):
            h.reconcile(self.base, old, self.t)
        pending = self.run_review()
        h.publish(self.folder, self.run_review(new=[finding(10)]))
        with self.assertRaises(ValueError):
            h.publish(self.folder, pending)
        self.assertEqual(len(h.load(self.folder,"Demo")["issues"]), 5)

    def test_preview_and_start_are_read_only(self):
        cmd = [sys.executable, "-B", "-S", h.__file__]
        opts = ["--reports", str(self.folder), "--project", "Demo"]
        start = json.loads(subprocess.check_output(cmd + ["start"] + opts))
        changes = dict(start["template"], revision="v1", scope="full", new=[finding(1)])
        path = self.temp / "changes.json"
        path.write_text(h.dumps(changes), encoding="utf-8")
        end = cmd + ["finish"] + opts + ["--input", str(path)]
        preview = json.loads(subprocess.check_output(end + ["--preview"]))
        self.assertFalse(self.folder.exists())
        self.assertEqual(preview["counts"][h.NEW], 1)
        snapshot = json.loads(subprocess.check_output(end))
        self.assertEqual(snapshot["total"], 1)
        next_start = json.loads(subprocess.check_output(cmd + ["start"] + opts))
        self.assertEqual(next_start["issues"], preview["issues"])

    def test_errors_cannot_publish_partial_history(self):
        self.seed(1)
        before = set(self.folder.iterdir())
        with patch("history_excel.write_excel", side_effect=ImportError("optional")):
            with self.assertRaises(ImportError):
                h.publish(self.folder, self.run_review(), True)
        self.assertEqual(set(self.folder.iterdir()), before)
        (self.temp / ".git").mkdir()
        (self.temp / ".git/HEAD").touch()
        with self.assertRaises(ValueError):
            h.publish(self.folder, self.run_review())
        self.assertEqual(set(self.folder.iterdir()), before)


if __name__ == "__main__":
    unittest.main()
