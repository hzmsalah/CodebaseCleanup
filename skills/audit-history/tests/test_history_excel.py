"""Synthetic checks for the optional spreadsheet view."""
from pathlib import Path
import sys
import tempfile
import unittest

try:
    import openpyxl
except ImportError:
    openpyxl = None

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import history_excel as excel


@unittest.skipIf(openpyxl is None, "optional openpyxl unavailable")
class HistoryExcelTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.output = Path(tmp.name) / "report.xlsx"
        self.report = dict(project="Example", revision="r2", created="2026-01-01T00:00:00Z",
                           scope="all", baseline="", issues=[])

    def render(self):
        before = tempfile.tempdir
        excel.write_excel(self.report, self.output)
        self.assertEqual(tempfile.tempdir, before)
        self.assertEqual(list(self.output.parent.iterdir()), [self.output])
        book = openpyxl.load_workbook(self.output)
        self.addCleanup(book.close)
        return book.worksheets

    def test_five_states_and_evidence(self):
        for i, status in enumerate(excel.COLOURS):
            self.report["issues"].append(dict(id=f"A-{i+1:02d}", status=status, title="بند",
                                              previous="محتاجة تحقق", last_verified="r1",
                                              last_status="لسه موجودة", check="راجع", test="جرب",
                                              remaining="...", evidence="test.log", reason="متابعة"))
        summary, sheet = self.render()
        self.assertTrue(summary.sheet_view.rightToLeft)
        self.assertTrue(sheet.sheet_view.rightToLeft)
        self.assertEqual([summary.cell(r, 2).value for r in range(9, 15)], [1]*5 + [5])
        self.assertEqual(sheet.auto_filter.ref, "A2:S7")
        self.assertEqual(sheet.freeze_panes, "C3")
        for expected, row in zip(self.report["issues"], list(sheet.values)[2:], strict=True):
            for (key, _, _), value in zip(excel.COLUMNS, row, strict=True):
                self.assertEqual(value, expected.get(key, "—"))

    def test_first_empty_audit(self):
        summary, sheet = self.render()
        self.assertEqual([summary.cell(r, 2).value for r in range(9, 15)], [0]*6)
        self.assertEqual(sheet.max_row, 2)

    def test_action_sheet_is_last_with_observed_and_proposed_changes(self):
        states = [*excel.COLOURS]
        self.report["issues"] = [dict(id=f"A-{n:02d}", status=s) for n, s in enumerate(states, 1)]
        self.report["summary"] = dict(
            total=5, counts=dict.fromkeys(states, 1), newly_fixed=["A-03"], reopened=["A-01"],
            new_ids=["A-04"], unlisted=1,
            plan=[dict(title="سعر الحجز", ids=["A-01", "A-04"], problem="السعر بيتكرر",
                       solution="سعر واحد", expected="=A1", guard="راجع الفاتورة")],
            verify=[dict(id="A-05", title="بطء", check="#REF!")])
        overview, tracker, plan = self.render()
        self.assertEqual(overview["B14"].value, 5)
        self.assertEqual(tracker.max_row, 7)
        self.assertEqual(plan.title, "الحلول والتغييرات")
        self.assertTrue(plan.sheet_view.rightToLeft)
        self.assertEqual(plan.freeze_panes, "C5")
        self.assertIn("A-03", plan["A2"].value)
        self.assertIn("A-01", plan["C2"].value)
        self.assertIn("A-04", plan["E2"].value)
        self.assertIn("المقترحة", plan["A3"].value)
        self.assertEqual(plan["A5"].value, 1)
        self.assertIn("A-01 · A-04", plan["B5"].value)
        self.assertEqual([c.value for c in plan[5][2:]], ["السعر بيتكرر", "سعر واحد", "=A1", "راجع الفاتورة"])
        self.assertIn("إضافية", plan["A6"].value)
        self.assertIn("A-05", plan["A8"].value)
        self.assertEqual(plan["D8"].value, "#REF!")
        self.assertEqual(plan["D8"].data_type, "s")
        self.assertEqual(plan["E5"].data_type, "s")

    def test_no_proposals_or_pending_cases(self):
        self.report["summary"] = dict(total=0, counts={}, newly_fixed=[], reopened=[],
                                      new_ids=[], unlisted=0, plan=[], verify=[])
        _, _, plan = self.render()
        self.assertIn("مفيش", plan["A4"].value)
        self.assertEqual(plan.max_row, 4)

    def test_untrusted_text(self):
        self.report.update(project="=1+2", revision="#DIV/0!", baseline="=HYPERLINK(A1)")
        self.report["issues"].append(dict(status="مشكلة جديدة", title="=A1", area="+123",
                                          id="@SUM(1)", impact="\x00invalid", reason="🟠"*17000))
        summary, sheet = self.render()
        for ws in (summary, sheet):
            for row in ws:
                for cell in row:
                    self.assertNotIn(cell.data_type, ("f", "e"))
                    self.assertIsNone(cell.hyperlink)
        self.assertEqual(sheet["E3"].value, "=A1")
        self.assertIn("JSON", sheet["F3"].value)
        self.assertEqual(summary["B2"].value, "=1+2")
        self.assertEqual(summary["B3"].value, "#DIV/0!")
        self.assertEqual(sheet["J3"].value, "�invalid")

    def test_bad_state_and_existing_file(self):
        self.report["issues"] = [dict(status="unknown")]
        with self.assertRaises(ValueError):
            excel.write_excel(self.report, self.output)
        self.assertFalse(self.output.exists())
        self.report["issues"] = []
        self.output.write_bytes(b"existing")
        with self.assertRaises(FileExistsError):
            excel.write_excel(self.report, self.output)
        self.assertEqual(self.output.read_bytes(), b"existing")

    def test_english_ltr_workbook(self):
        states = [*excel.COLOURS]
        self.report["issues"] = [dict(id="A-01", status="مشكلة جديدة", title="Double submit")]
        self.report["summary"] = dict(
            total=1, counts=dict.fromkeys(states, 0) | {"مشكلة جديدة": 1},
            newly_fixed=[], reopened=[], new_ids=["A-01"], unlisted=0,
            plan=[dict(ids=["A-01"], title="Checkout", problem="Double submit",
                       solution="Disable button", expected="Single submit", guard="Replay test")],
            transitions=[], verify=[],
        )
        out = self.output.with_name("english.xlsx")
        excel.write_excel(self.report, out, lang="en")
        book = openpyxl.load_workbook(out)
        self.addCleanup(book.close)
        self.assertEqual(book.sheetnames, ["Audit Summary", "Issue Tracker", "Solutions & Changes"])
        self.assertFalse(book["Audit Summary"].sheet_view.rightToLeft)
        self.assertEqual(book["Issue Tracker"]["B3"].value, "New Issue")
