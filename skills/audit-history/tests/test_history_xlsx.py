"""Legacy migration fixtures kept separate from real review data."""
from pathlib import Path
import sys
import tempfile
import unittest
import unittest.mock
from zipfile import ZipFile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from history_xlsx import read_legacy


REGISTER = "سجل المتابعة"
REVIEW = "المشاكل"
PERF = "أولويات العمل"
SHEETS = {
    REGISTER: (3, "الرقم|المجال|المشكلة|حالة الإصلاح|المصدر الأصلي|الأثر والقيود|الحل المقترح|طريقة التحقق|دليل إضافي من الأداء"),
    REVIEW: (3, "الرقم|التأثير|المجال|المشكلة|إمتى بتحصل؟|الأثر المتوقع|الحل المقترح|إزاي نتأكد؟|الدليل|الثقة"),
    PERF: (4, "رقم|النطاق|المشكلة|الدليل|سيناريو التكرار|التأثير والحدود|الحل المقترح|اختبار القبول|الرجوع الآمن"),
}
REL = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
A = "A-01|area|title|تم التحقق|A-01|impact|fix|check|—"
B = "B-10|area|delay|تم التحقق|B-10|impact|fix|response|B03 • polling"
ORIGINAL = "A-01|high|area|title|trigger|impact|fix|check|proof|high"
POLL = "B03|app|polling|simulation|duplicate timers|network|single timer|max four|restore"


class TestLegacy(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name, "legacy.xlsx")

    def write(self, tables, shared=False, replace=None):
        sheets, relations, strings, xml = [], [], [], {}
        for i, (title, rows) in enumerate(tables.items(), 1):
            number, headings = SHEETS[title]
            sheets.append(f'<sheet name="{title}" r:id="rId{i}"/>')
            name = f"worksheets/sheet{i}.xml"
            target = name if shared else "/xl/" + name
            relations.append(f'<Relationship Id="rId{i}" Type="{REL}/worksheet" Target="{target}"/>')
            body = []
            for n, row in enumerate([headings, *rows], number):
                cells = []
                for col, value in enumerate(row.split("|")):
                    ref = f"{chr(65 + col)}{n}"
                    if not value:
                        continue
                    if shared:
                        data = f't="s"><v>{len(strings)}</v>'
                        strings.append(f"<si><t>{value}</t></si>")
                    else:
                        data = f't="inlineStr"><is><t>{value}</t></is>'
                    cells.append(f'<c r="{ref}" {data}</c>')
                body.append(f'<row r="{n}">{"".join(cells)}</row>')
            xml["xl/" + name] = f'<worksheet><sheetData>{"".join(body)}</sheetData></worksheet>'
        xml["xl/workbook.xml"] = f'<workbook xmlns:r="{REL}"><sheets>{"".join(sheets)}</sheets></workbook>'
        xml["xl/_rels/workbook.xml.rels"] = f'<Relationships>{"".join(relations)}</Relationships>'
        if shared:
            xml["xl/sharedStrings.xml"] = f'<sst>{"".join(strings)}</sst>'
        with ZipFile(self.path, "w") as book:
            for key, data in xml.items():
                book.writestr(key, data.replace(*replace) if replace else data)

    def test_authoritative_register_preserves_extra_criteria_and_ignores_user_labels(self):
        self.write({REVIEW: [ORIGINAL], PERF: [POLL], REGISTER: [A, B]})
        first, second = read_legacy(self.path)
        self.assertEqual(first, dict(id="A-01", area="area", title="title",
                                     impact="impact", fix="fix", check="check", extra="trigger"))
        self.assertEqual(second["id"], "B-10")
        self.assertEqual(second["check"], "response")
        self.assertIn("B03", second["extra"])
        self.assertIn("max four", second["extra"])
        self.assertIn("duplicate timers", second["extra"])

    def test_import_keeps_original_and_linked_references(self):
        with unittest.mock.patch.dict(SHEETS, {
            "الأدلة": (3, "id|repo|sha|path|lines"),
            "مراجع الكود": (4, "id|repo|path|lines|title"),
        }):
            self.write({REVIEW: [ORIGINAL], PERF: [POLL], REGISTER: [A, B],
                        "الأدلة": ["A-01|store|123|book.js|5-19"],
                        "مراجع الكود": ["B03|mobile|timer.ts|7-21|polling"]})
            first, second = read_legacy(self.path)
            self.assertIn("book.js", first["source_refs"])
            self.assertIn("timer.ts", second["source_refs"])

    def test_shared_string_tables(self):
        self.write({REVIEW: [ORIGINAL]}, shared=True)
        item, = read_legacy(self.path)
        self.assertEqual(item["id"], "A-01")
        self.assertEqual(item["extra"], "trigger")
        self.write({PERF: [POLL]}, shared=True)
        item, = read_legacy(self.path)
        self.assertEqual(item["id"], "P-03")
        self.assertEqual(item["check"], "max four")
        self.assertIn("restore", item["extra"])

    def test_missing_items_or_unrecognized_structure_rejected(self):
        for case in [
            {REGISTER: []}, {REGISTER: [A, A]}, {REGISTER: [A, B.replace("impact", "")]},
            {REGISTER: [B], REVIEW: [ORIGINAL]}, {REGISTER: [A], PERF: [POLL]},
            {REGISTER: [A, B], PERF: [POLL.replace("B03", "B10")]},
            {PERF: [POLL], REVIEW: [ORIGINAL]}, {},
        ]:
            with self.subTest(case=case), self.assertRaises(ValueError):
                self.write(case)
                read_legacy(self.path)

    def test_unsafe_content_rejected(self):
        for change in [
            ("<workbook", "<!DOCTYPE workbook><workbook"),
            ('Target="/xl/', 'TargetMode="External" Target="/xl/'),
            ('Target="/xl/worksheets/', 'Target="/xl/../'),
            ("<is><t>title", "<f>1+1</f><is><t>title"),
            ("المشكلة", "عنوان آخر"),
        ]:
            with self.subTest(change=change), self.assertRaises(ValueError):
                self.write({REGISTER: [A]}, replace=change)
                read_legacy(self.path)

    def test_no_follow_symlinks_or_corrupt_fallback(self):
        self.write({REGISTER: [A]})
        link = self.path.with_name("link.xlsx")
        try:
            link.symlink_to(self.path)
        except OSError as exc:
            if getattr(exc, "winerror", None) != 1314:
                raise
        else:
            with self.assertRaises(ValueError):
                read_legacy(link)
        self.path.write_bytes(b"corrupt file")
        with self.assertRaises(ValueError):
            read_legacy(self.path)


if __name__ == "__main__":
    unittest.main()
