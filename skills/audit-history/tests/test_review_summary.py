"""Contract tests for the automatic summary and read-only reprints."""
from datetime import datetime, timezone
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from test_review_history import finding, fixed, h


def group(*ids):
    return dict(ids=list(ids), title="Checkout", problem="Total changes",
                solution="Round once", expected="One stable invoice amount",
                guard="Repeat checkout and reconcile with ledger")


class ReviewSummary(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.folder = Path(work.name) / "reports"
        self.base = h.load(self.folder, "Demo")
        self.day = 0

    def review(self, new=(), checks=(), plan=()):
        self.day += 1
        at = datetime(2026, 1, self.day, tzinfo=timezone.utc)
        delta = dict(h.template(self.base), revision=f"v{self.day}", scope="cart",
                     new=list(new), checks=list(checks), plan=list(plan))
        return h.reconcile(self.base, delta, at)

    def save(self, report):
        paths = h.publish(self.folder, report)
        self.base = h.load(self.folder, "Demo")
        return [Path(p) for p in paths]

    def test_grouped_plan_mixed_statuses_and_stable_keys(self):
        self.save(self.review(new=[finding(i) for i in range(1, 5)]))
        result = self.review(
            new=[finding(5)],
            checks=[dict(id="A-01", outcome="present", evidence="cart.py:4"),
                    dict(id="A-02", outcome="partial", evidence="tax fixed", remaining="fees"),
                    fixed(3)],
            plan=[group("A-02", "cart/price-5"), group("A-01")])
        brief = result["summary"]
        self.assertEqual(brief["counts"], dict.fromkeys(h.STATES, 1))
        self.assertEqual(brief["new_ids"], ["A-05"])
        self.assertEqual(brief["newly_fixed"], ["A-03"])
        self.assertEqual(brief["verify"][0]["id"], "A-04")
        self.assertEqual(brief["plan"][0]["ids"], ["A-02", "A-05"])
        self.assertEqual(brief["unlisted"], 0)
        self.assertEqual(len(brief["transitions"]), 4)
        paths = self.save(result)
        self.assertEqual(paths[-1].suffix, ".json")
        self.assertEqual(h.saved_summary(self.folder, self.base), brief)
        for fmt in ("html", "md"):
            output = subprocess.check_output([sys.executable, "-B", "-S", h.__file__, "summary",
                                              "--project", "Demo", "--reports", self.folder,
                                              "--format", fmt])
            file = next(p for p in paths if "-Summary-" in p.name and p.suffix == "." + fmt)
            self.assertEqual(output, file.read_bytes())
            self.assertIn(b"One stable invoice amount", output)
            self.assertIn(brief["transitions"][0].encode(), output)

    def test_legacy_snapshot_and_read_only_override(self):
        old = self.review(new=[finding(1)])
        del old["summary"]
        old["digest"] = h.digest(old)
        self.folder.mkdir()
        path = self.folder / "Demo-Audit-History-20260101T000000000000Z.json"
        raw = h.dumps(old).encode()
        path.write_bytes(raw)
        base = h.load(self.folder, "Demo")
        self.assertFalse(h.saved_summary(self.folder, base)["authored"])
        plan = dict(project="Demo", base_sha256=base["base_sha256"], plan=[group("A-01")])
        self.assertEqual(h.saved_summary(self.folder, base, plan)["plan"], plan["plan"])
        for change in (dict(project="Other"), dict(base_sha256="old")):
            with self.assertRaises(ValueError):
                h.saved_summary(self.folder, base, dict(plan, **change))
        self.assertEqual(list(self.folder.iterdir()), [path])
        self.assertEqual(path.read_bytes(), raw)

    def test_no_active_issues_and_no_assumed_fixes(self):
        self.save(self.review(new=[finding(1), finding(2)]))
        brief = self.review(checks=[fixed(1)])["summary"]
        self.assertEqual(brief["plan"], [])
        self.assertEqual(brief["newly_fixed"], ["A-01"])
        self.assertEqual(brief["verify"], [dict(id="A-02", title="cart", check="two items")])
        self.assertIn("A-02", h.render_html(brief))
        self.assertIn("A-02", h.summary_markdown(brief))

    def test_shortlist_limits_coverage_and_partial_progress(self):
        self.save(self.review(new=[finding(i) for i in range(1, 6)]))
        brief = self.review(new=[finding(i) for i in range(6, 18)],
                            checks=[dict(id="A-01", outcome="partial",
                                         evidence="tax fixed", remaining="fees")])["summary"]
        self.assertEqual(len(brief["plan"]), 5)
        self.assertEqual(brief["unlisted"], 8)
        self.assertEqual(len(brief["verify"]), 3)
        self.assertNotIn("A-17", h.render_html(brief))
        partial = self.review(checks=[dict(id="A-01", outcome="partial",
                                          evidence="tax fixed", remaining="fees")])["summary"]["plan"][0]
        self.assertIn("fees", partial["problem"])
        self.assertEqual(partial["solution"], "round once")

    def test_recurrence_after_skipped_review(self):
        self.save(self.review(new=[finding(1)]))
        self.save(self.review(checks=[fixed(1)]))
        self.save(self.review())
        brief = self.review(new=[finding(2)], checks=[
            dict(id="A-01", outcome="present", evidence="changed again")])["summary"]
        self.assertEqual(brief["reopened"], ["A-01"])
        self.assertEqual(brief["plan"][0]["ids"], ["A-01"])
        self.assertEqual(brief["new_ids"], ["A-02"])

    def test_reject_inactive_unknown_repeated_or_incomplete_groups(self):
        self.save(self.review(new=[finding(1), finding(2)]))
        for bad in ([group("A-01")], [group("A-02")], [group("A-99")],
                    [group("A-03"), group("cart/price-3")], [group()],
                    [dict(group("A-03"), guard="TBD")], [dict(group("A-03"), problem="x"*321)],
                    [group("A-03")]*13):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                self.review(new=[finding(3)], checks=[fixed(1)], plan=bad)

    def test_untrusted_text_is_inert(self):
        brief = self.review(new=[finding(1)], plan=[
            dict(group("cart/price-1"), solution='<script>alert("x")</script>')])["summary"]
        for output in (h.render_html(brief), h.summary_markdown(brief)):
            self.assertNotIn("<script>", output)
            self.assertIn("&lt;script&gt;", output)

    def test_failed_summary_never_publishes_partial_review(self):
        self.save(self.review(new=[finding(1)]))
        before = {p.name: p.read_bytes() for p in self.folder.iterdir()}
        with patch.object(h, "render_html", side_effect=ValueError("failed")), self.assertRaises(ValueError):
            self.save(self.review(new=[finding(2)]))
        self.assertEqual(before, {p.name: p.read_bytes() for p in self.folder.iterdir()})
        self.assertEqual(h.load(self.folder, "Demo"), self.base)

    def test_english_ltr_and_arabic_rtl_outputs(self):
        report = self.review(new=[finding(1)], plan=[group("cart/price-1")])
        brief_en = h.build_summary(report, [group("cart/price-1")], lang="en")
        html_en = h.render_html(brief_en, lang="en")
        md_en = h.summary_markdown(brief_en, lang="en")
        full_en = h.markdown(report, lang="en")
        self.assertIn('<html lang="en" dir="ltr">', html_en)
        self.assertIn("Priority Fixes", html_en)
        self.assertIn("# Audit Brief — Demo", md_en)
        self.assertIn("New Issue", md_en)
        self.assertIn("# Audit Register — Demo", full_en)
        html_ar = h.render_html(report["summary"], lang="ar")
        self.assertIn('<html lang="ar" dir="rtl">', html_ar)
