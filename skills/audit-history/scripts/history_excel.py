"""Optional Arabic/English Excel view of a review. JSON remains the source of truth."""
from collections import Counter
from math import ceil
from pathlib import Path
import re
import tempfile

# Canonical status key, display labels (ar/en), text colour, background, interpretation (ar/en)
STATES = (
    ("لسه موجودة", "923626", "FCE9E3", "الدليل الحالي بيأكد إن المشكلة لسه بتحصل أو رجعت."),
    ("اتصلحت جزئيًا", "8A490A", "FFF0D3", "فيه جزء اتصلح وجزء تاني لسه محتاج شغل."),
    ("اتصلحت واتختبرت", "075B43", "DAF3E7", "الإصلاح اتراجع والاختبار المرتبط بالمشكلة نجح."),
    ("مشكلة جديدة", "66398D", "F2E9FC", "بند ظهر لأول مرة في المراجعة دي."),
    ("محتاجة تحقق", "45566B", "E9EFF4", "الأدلة المتاحة ما تكفيش للحكم على الحالة الحالية."),
)
STATES_EN = (
    ("لسه موجودة", "Still Open", "923626", "FCE9E3", "Current evidence confirms the issue still reproduces or recurred."),
    ("اتصلحت جزئيًا", "Partially Fixed", "8A490A", "FFF0D3", "Part of the defect is fixed; remaining cases still need work."),
    ("اتصلحت واتختبرت", "Fixed & Verified", "075B43", "DAF3E7", "Fix was verified with a targeted passing regression check covering all cases."),
    ("مشكلة جديدة", "New Issue", "66398D", "F2E9FC", "Newly discovered issue recorded for the first time in this audit."),
    ("محتاجة تحقق", "Needs Verification", "45566B", "E9EFF4", "Available evidence is insufficient to confirm current status."),
)
STATUS_EN = {key: label for key, label, _, _, _ in STATES_EN}
COLOURS = {label: (fg, bg) for label, fg, bg, _ in STATES}
COLUMNS = (
    ("id", "رقم البند", 16),
    ("status", "الحالة الحالية", 23),
    ("previous", "الحالة السابقة", 23),
    ("area", "المجال", 27),
    ("title", "المشكلة", 43),
    ("reason", "سبب التصنيف", 41),
    ("evidence", "الدليل الحالي", 48),
    ("test", "نتيجة الاختبار", 41),
    ("remaining", "اللي لسه مطلوب", 42),
    ("impact", "التأثير", 47),
    ("fix", "الحل المقترح", 51),
    ("check", "طريقة التحقق", 51),
    ("last_status", "آخر حالة مؤكدة", 24),
    ("last_verified", "إصدار آخر تحقق", 29),
    ("extra", "تفاصيل مرتبطة", 46),
    ("last_evidence", "آخر دليل موثّق", 44),
    ("last_test", "آخر اختبار موثّق", 41),
    ("last_remaining", "المتبقي وقت آخر تحقق", 42),
    ("source_refs", "مراجع التقرير الأصلي", 76),
)
COLUMNS_EN = (
    ("id", "ID", 16),
    ("status", "Current Status", 23),
    ("previous", "Previous Status", 23),
    ("area", "Area", 27),
    ("title", "Issue", 43),
    ("reason", "Classification Reason", 41),
    ("evidence", "Current Evidence", 48),
    ("test", "Test Result", 41),
    ("remaining", "Remaining Work", 42),
    ("impact", "Impact", 47),
    ("fix", "Proposed Fix", 51),
    ("check", "Verification Check", 51),
    ("last_status", "Last Verified Status", 24),
    ("last_verified", "Last Verified Revision", 29),
    ("extra", "Related Details", 46),
    ("last_evidence", "Last Verified Evidence", 44),
    ("last_test", "Last Verified Test", 41),
    ("last_remaining", "Last Remaining Work", 42),
    ("source_refs", "Original Report Refs", 76),
)
DARK = "104638"
GOLD = "FFE091"
_INVALID_XML = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\ud800-\udfff\ufffe\uffff]")


def _text(value, *, lang="ar"):
    """Make untrusted text XML-safe, flagging overflow before Excel truncates it."""
    cleaned = _INVALID_XML.sub("\ufffd", value)
    if len(cleaned.encode("utf-16-le")) > 65534:
        prefix = cleaned.encode("utf-16-le")[:65400].decode("utf-16-le", "ignore")
        suffix = "… truncated; see JSON register" if lang == "en" else "… باقي النص في سجل JSON"
        return prefix + suffix
    return cleaned


def _write_summary(book, brief, put, *, lang="ar"):
    """Keep observed changes separate from work proposed for the next release."""
    en = lang == "en"
    sheet = book.create_sheet("Solutions & Changes" if en else "الحلول والتغييرات")
    sheet.sheet_view.rightToLeft = not en
    sheet.sheet_view.showGridLines = False
    sheet.sheet_view.zoomScale = 80
    sheet.sheet_properties.tabColor = "D2A033"
    sheet.sheet_properties.pageSetUpPr.fitToPage = True
    sheet.page_setup.orientation = "landscape"
    sheet.page_setup.fitToWidth = 1
    sheet.page_setup.fitToHeight = 0
    widths = (11, 29, 35, 38, 38, 38)
    for name, width in zip("ABCDEF", widths):
        sheet.column_dimensions[name].width = width

    def band(row, text, bg=DARK, fg="FFFFFF", size=13):
        sheet.merge_cells(start_row=row, start_column=1, end_row=row, end_column=6)
        sheet.row_dimensions[row].height = 36
        put(sheet, row, 1, text, bg, fg, strong=True, size=size)

    band(1, (f"Solutions & Changes Summary   /   Total Issues   {brief['total']}" if en
             else f"ملخص الحلول والتغييرات   /   إجمالي البنود في المراجعة   {brief['total']}"), size=16)
    sheet.row_dimensions[2].height = 57
    cards = (
        ("newly_fixed", "Fixed & Verified This Run", "075B43", "DAF3E7"),
        ("reopened", "Reopened After Fix", "923626", "FCE9E3"),
        ("new_ids", "Newly Discovered", "66398D", "F2E9FC"),
    ) if en else (
        ("newly_fixed", "اتصلحت واتختبرت المرة دي", "075B43", "DAF3E7"),
        ("reopened", "رجعت بعد الإصلاح", "923626", "FCE9E3"),
        ("new_ids", "ظهرت لأول مرة", "66398D", "F2E9FC"),
    )
    for col, (key, title, fg, bg) in enumerate(cards):
        ids = brief[key]
        preview = " · ".join(ids[:3]) + (" …" if len(ids) > 3 else "")
        sheet.merge_cells(start_row=2, start_column=2*col+1, end_row=2, end_column=2*col+2)
        put(sheet, 2, 2*col+1, f"{title}   {len(ids)}\n{preview or '—'}", bg, fg,
            strong=True, center=True)

    band(3, ("Prioritized Proposed Fixes   /   Expected Impact If Implemented" if en
             else "الحلول المقترحة حسب الأولوية   /   التأثير المتوقع لو نفّذنا كل حل"), "215C4F", GOLD)
    row = 4
    if brief["plan"]:
        sheet.freeze_panes = "C5"
        sheet.print_title_rows = "1:4"
        sheet.row_dimensions[row].height = 33
        headers = (("Priority", "Area & Issue IDs", "Current Problem", "Proposed Fix",
                    "Expected Change", "Acceptance Check") if en else
                   ("الأولوية", "الموضوع وأرقام البنود", "المشكلة دلوقتي",
                    "الحل المقترح", "إيه اللي هيتغيّر؟", "إزاي نحافظ على سلامة الشغل؟"))
        for col, title in enumerate(headers, 1):
            put(sheet, row, col, title, "E3EFE9", strong=True, center=True)
        row += 1
        for rank, group in enumerate(brief["plan"], 1):
            label = group["title"] + "\n" + " · ".join(group["ids"])
            values = (rank, label, group["problem"], group["solution"], group["expected"], group["guard"])
            lines = 1
            for col, (value, width) in enumerate(zip(values, widths), 1):
                bg = "F1F7F4" if rank % 2 else "FFFFFF"
                put(sheet, row, col, value, "FFF3D9" if col == 5 else bg,
                    strong=col in (1, 2), center=col == 1)
                lines = max(lines, sum(max(1, ceil(len(s) / (width * 0.75))) for s in str(value).splitlines()))
            sheet.row_dimensions[row].height = min(400, 20 + 18 * lines)
            row += 1
    else:
        band(row, "No proposed fixes in this brief." if en else "مفيش حلول مقترحة في الملخص ده.", "F1F7F4", DARK)
        row += 1
    if brief["unlisted"]:
        band(row, (f"Additional open issues in 'Issue Tracker'   {brief['unlisted']}" if en
                   else f"بنود مفتوحة إضافية في ورقة «متابعة البنود»   {brief['unlisted']}"), "FFF3D9", "6C4811")
        row += 1
    pending = brief["counts"].get("محتاجة تحقق", 0)
    if pending:
        band(row, (f"Issues needing verification   {pending}   /   See 'Issue Tracker' for details" if en
                   else f"بنود محتاجة تحقق   {pending}   /   تفاصيل كل بند في ورقة «متابعة البنود»"), "45566B")
        for case in brief["verify"]:
            row += 1
            sheet.merge_cells(start_row=row, start_column=1, end_row=row, end_column=3)
            sheet.merge_cells(start_row=row, start_column=4, end_row=row, end_column=6)
            put(sheet, row, 1, f"{case['id']}   {case['title']}", "E9EFF4", strong=True)
            put(sheet, row, 4, case["check"], "F4F8F6")
            sheet.row_dimensions[row].height = min(400, 24 + 18 * max(
                2, ceil(len(case["title"]) / 50), ceil(len(case["check"]) / 80)))


def write_excel(report: dict, path: Path, *, lang: str = "ar") -> None:
    """Create a new workbook in the CLI's private staging directory."""
    if lang not in ("ar", "en"):
        raise ValueError("Unsupported language")
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.utils import get_column_letter

    en = lang == "en"
    counts = Counter(issue["status"] for issue in report["issues"])
    if counts.keys() - COLOURS.keys():
        raise ValueError("Unsupported review status")

    book = Workbook()
    summary = book.active
    summary.title = "Audit Summary" if en else "ملخص المراجعة"
    tracker = book.create_sheet("Issue Tracker" if en else "متابعة البنود")

    def put(sheet, row, col, value, bg, fg=DARK, *, strong=False, size=12, center=False):
        cell = sheet.cell(row, col)
        if isinstance(value, str):
            cell.value = _text(value, lang=lang)
            # Keep even leading '=' and Excel error literals as passive text.
            cell.data_type = "s"
        else:
            cell.value = value
        cell.font = Font(name="Arial", size=size, bold=strong, color=fg)
        cell.fill = PatternFill("solid", fgColor=bg)
        horiz = "center" if center else ("left" if en else "right")
        cell.alignment = Alignment(horizontal=horiz,
                                   vertical="center", wrap_text=True, indent=0 if center else 1)

    headers_pair = (
        (summary, 3, "Audit Summary   /   Cross-Revision Issue Register"),
        (tracker, 5, "Issue Tracker   /   Filter by Status or Area"),
    ) if en else (
        (summary, 3, "ملخص المراجعة   /   متابعة البنود بين الإصدارات"),
        (tracker, 5, "متابعة البنود   /   فلتر حسب الحالة أو المجال"),
    )
    for sheet, width, heading in headers_pair:
        sheet.sheet_view.rightToLeft = not en
        sheet.sheet_view.showGridLines = False
        sheet.sheet_properties.tabColor = DARK
        sheet.merge_cells(start_row=1, start_column=1, end_row=1, end_column=width)
        sheet.row_dimensions[1].height = 42
        put(sheet, 1, 1, heading, DARK, "FFFFFF", size=17, strong=True)

    for name, width in zip("ABC", (28, 15, 78)):
        summary.column_dimensions[name].width = width
    meta_rows = (
        ("Project", "project"), ("Revision", "revision"), ("Audit Scope", "scope"),
        ("Audit Timestamp (UTC)", "created"), ("Previous Baseline", "baseline"),
    ) if en else (
        ("المشروع", "project"), ("الإصدار", "revision"), ("نطاق المراجعة", "scope"),
        ("وقت المراجعة UTC", "created"), ("التقرير السابق", "baseline"),
    )
    for row, (label, field) in enumerate(meta_rows, 2):
        summary.merge_cells(start_row=row, start_column=2, end_row=row, end_column=3)
        summary.row_dimensions[row].height = 32
        put(summary, row, 1, label, "E3EFE9", strong=True)
        put(summary, row, 2, report.get(field) or "—", "F4F8F6")
    summary.row_dimensions[8].height = 30
    state_hdr = ("Status", "Count", "Meaning in This Audit") if en else ("الحالة", "العدد", "معنى الحالة في المراجعة دي")
    for col, label in enumerate(state_hdr, 1):
        put(summary, 8, col, label, DARK, GOLD, strong=True, center=col == 2)
    if en:
        for row, (key, label, fg, bg, meaning) in enumerate(STATES_EN, 9):
            summary.row_dimensions[row].height = 39
            put(summary, row, 1, label, bg, fg, strong=True)
            put(summary, row, 2, counts[key], bg, fg, strong=True, center=True, size=16)
            put(summary, row, 3, meaning, "F4F8F6")
    else:
        for row, (state, fg, bg, meaning) in enumerate(STATES, 9):
            summary.row_dimensions[row].height = 39
            put(summary, row, 1, state, bg, fg, strong=True)
            put(summary, row, 2, counts[state], bg, fg, strong=True, center=True, size=16)
            put(summary, row, 3, meaning, "F4F8F6")
    summary.row_dimensions[14].height = 37
    total_row = (("Total", len(report["issues"]), "See the 'Issue Tracker' sheet for full details.") if en
                 else ("الإجمالي", len(report["issues"]), "تفاصيل كل بند موجودة في ورقة «متابعة البنود»."))
    for col, value in enumerate(total_row, 1):
        put(summary, 14, col, value, DARK, GOLD if col == 2 else "FFFFFF", strong=True, center=col == 2)
    summary.merge_cells("A16:C16")
    summary.row_dimensions[16].height = 39
    put(summary, 16, 1,
        ("Omission from scope never proves a fix. The JSON snapshot remains the source of truth for the next audit." if en
         else "غياب بند عن نطاق المراجعة ما يثبتش إصلاحه. سجل JSON هو مرجع المراجعة الجاية."),
        "FFF3D9", "6C4811", strong=True)

    cols = COLUMNS_EN if en else COLUMNS
    tracker.freeze_panes = "C3"
    tracker.sheet_view.zoomScale = 85
    tracker.row_dimensions[2].height = 32
    for col, (_, heading, width) in enumerate(cols, 1):
        tracker.column_dimensions[get_column_letter(col)].width = width
        put(tracker, 2, col, heading, "215C4F", GOLD, strong=True)
    for row, issue in enumerate(report["issues"], 3):
        lines = 1
        for col, (field, _, width) in enumerate(cols, 1):
            raw_val = issue.get(field) or "—"
            value = STATUS_EN.get(raw_val, raw_val) if (en and field in {"status", "previous", "last_status"}) else raw_val
            fg, bg = DARK, "F1F7F4" if row % 2 else "FFFFFF"
            if field == "status":
                fg, bg = COLOURS[raw_val]
            put(tracker, row, col, value, bg, fg, strong=field in {"id", "status", "title"},
                center=field in {"id", "status", "previous", "last_status"})
            lines = max(lines, sum(max(1, ceil(len(part) / (width * 0.8))) for part in value.splitlines()))
        tracker.row_dimensions[row].height = min(240, 18 + 17 * lines)
    tracker.auto_filter.ref = f"A2:{get_column_letter(len(cols))}{2 + len(report['issues'])}"

    if isinstance(report.get("summary"), dict):
        extra_sheets = (
            ("documentation", "Project Docs", "Documentation & Spec Check   /   Initial File Classification"),
            ("web", "Web & SQL", "Web & SQL Review Coverage   /   W3Schools"),
            ("android", "Android DEX", "Android Code Optimization   /   Local DEX Analysis"),
        ) if en else (
            ("documentation", "توثيق المشروع", "فحص التوثيق والمواصفات   /   التصنيف المبدئي للملفات"),
            ("web", "الويب وSQL", "تغطية مراجعة الويب وSQL   /   W3Schools"),
            ("android", "Android DEX", "تحسين كود Android   /   نتائج تحليل ملفات DEX محليًا"),
        )
        for key, title, heading in extra_sheets:
            notes = report["summary"].get(key, [])
            if not notes:
                continue
            docs = book.create_sheet(title)
            docs.sheet_view.rightToLeft = not en
            docs.column_dimensions["A"].width = 105
            docs.row_dimensions[1].height = 38
            put(docs, 1, 1, heading, DARK, GOLD, strong=True)
            for row, note in enumerate(notes, 2):
                docs.row_dimensions[row].height = 102
                put(docs, row, 1, note, "E3EFE9" if row % 2 else "F4F8F6")
        _write_summary(book, report["summary"], put, lang=lang)
        trans_label = "Status Change" if en else "تغيّر التصنيف"
        for row, change in enumerate(report["summary"].get("transitions", []), 17):
            summary.row_dimensions[row].height = 30
            summary.merge_cells(start_row=row, start_column=2, end_row=row, end_column=3)
            put(summary, row, 1, trans_label, "E3EFE9", strong=True)
            put(summary, row, 2, change, "F4F8F6")

    # openpyxl internally spools worksheets via tempfile. Keep its staging files
    # private to this single-process CLI invocation and never overwrite a report.
    old_tempdir = tempfile.tempdir
    with tempfile.TemporaryDirectory(dir=path.parent) as work:
        try:
            tempfile.tempdir = work
            with path.open("xb") as stream:
                book.save(stream)
        finally:
            tempfile.tempdir = old_tempdir
            book.close()
