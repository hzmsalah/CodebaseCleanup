"""Read only the issue tables from the three legacy Arabic review workbooks.

Never extract members, evaluate formulas, fetch links, or trust workflow marks as
test results. Keep the combined register authoritative over its supporting sheets.
"""
from pathlib import Path
import re
from xml.etree import ElementTree as ET
from zipfile import BadZipFile, ZipFile, ZIP_STORED, ZIP_DEFLATED
import zlib


_REGISTER = "سجل المتابعة"
_REVIEW = "المشاكل"
_PERFORMANCE = "أولويات العمل"
# Header row, expected headers, field positions. Read by cell reference, since
# merged cells and blank columns are frequently absent from worksheet XML.
_LAYOUTS = {
    _REGISTER: (3, "الرقم|المجال|المشكلة|حالة الإصلاح|المصدر الأصلي|الأثر والقيود|الحل المقترح|طريقة التحقق|دليل إضافي من الأداء", "ABCFGH"),
    _REVIEW: (3, "الرقم|التأثير|المجال|المشكلة|إمتى بتحصل؟|الأثر المتوقع|الحل المقترح|إزاي نتأكد؟|الدليل|الثقة", "ACDFGH"),
    _PERFORMANCE: (4, "رقم|النطاق|المشكلة|الدليل|سيناريو التكرار|التأثير والحدود|الحل المقترح|اختبار القبول|الرجوع الآمن", "ABCFGH"),
}
_FIELDS = ("id", "area", "title", "impact", "fix", "check")
_REL = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"


def _xml(book, part):
    # The exports use UTF-8. Decode first so DTD rejection also covers attempts
    # to bypass a byte-level ASCII check through an alternative encoding.
    xml = book.read(part).decode("utf-8-sig")
    if "\x00" in xml or "<!DOCTYPE" in xml or "<!ENTITY" in xml:
        raise ValueError("Unsafe XLSX XML")
    return ET.fromstring(xml)


def _text(element):
    if element is None:
        return ""
    # Plain text or rich text runs, excluding pronunciation and annotations.
    nodes = element.findall("{*}t") + element.findall("{*}r/{*}t")
    value = "".join(n.text or "" for n in nodes).strip()
    if len(value) > 32767:
        raise ValueError("Oversized XLSX cell")
    return value


def _sheets(book):
    parts = {}
    for rel in _xml(book, "xl/_rels/workbook.xml.rels"):
        if rel.get("Type") != _REL + "/worksheet":
            continue
        target = rel.get("Target", "")
        key = rel.get("Id")
        if (not key or key in parts or rel.get("TargetMode", "Internal") != "Internal"
                or not re.fullmatch(r"(?:/xl/)?worksheets/sheet[0-9]+\.xml", target)):
            raise ValueError("Invalid XLSX worksheet relationship")
        parts[key] = target[1:] if target.startswith("/") else "xl/" + target

    sheets = {}
    for sheet in _xml(book, "xl/workbook.xml").findall("{*}sheets/{*}sheet"):
        name = sheet.get("name")
        if name in sheets:
            raise ValueError("Duplicate XLSX worksheet name")
        sheets[name] = parts[sheet.get("{" + _REL + "}id")]
    return sheets


def _rows(book, part, shared):
    previous = 0
    for row in _xml(book, part).findall("{*}sheetData/{*}row"):
        number = int(row.get("r", "0"))
        if number <= previous:
            raise ValueError("Invalid XLSX row sequence")
        previous = number
        values = {}
        for cell in row.findall("{*}c"):
            ref = re.fullmatch(r"([A-Z]+)([1-9][0-9]*)", cell.get("r", ""))
            if not ref or int(ref[2]) != number or ref[1] in values:
                raise ValueError("Invalid XLSX cell reference")
            if cell.find("{*}f") is not None:
                raise ValueError("Formulas are not supported in legacy issue tables")
            kind = cell.get("t")
            raw = cell.findtext("{*}v", "")
            if kind == "inlineStr":
                text = _text(cell.find("{*}is"))
            elif kind == "s" and raw.isdecimal() and int(raw) < len(shared):
                text = shared[int(raw)]
            elif kind is None and not raw:
                text = ""
            else:
                raise ValueError("Expected a literal XLSX text cell")
            values[ref[1]] = text
        yield number, values


def _table(book, sheets, shared, name):
    header, labels, columns = _LAYOUTS[name]
    headings = labels.split("|")
    seen_header = False
    items = {}
    for number, row in _rows(book, sheets[name], shared):
        if number < header:
            continue
        if number == header:
            if [row.get(chr(65 + i)) for i in range(len(headings))] != headings:
                raise ValueError(f"Unexpected XLSX headers for {name}")
            seen_header = True
            continue
        if not any(row.values()):
            continue
        item = dict(zip(_FIELDS, (row.get(c, "") for c in columns)))
        key = item["id"]
        if not seen_header or not all(item.values()):
            raise ValueError(f"Incomplete XLSX issue table at {name} row {number}")
        if name == _PERFORMANCE:
            if not re.fullmatch(r"B[0-9]{2,}", key):
                raise ValueError("Invalid legacy performance ID")
            item["id"] = "P-" + key[1:]
            extras = [key, row.get("E"), row.get("I")]
        elif name == _REVIEW:
            extras = [row.get("E")]
        else:
            extras = [row.get("I")]
        key = item["id"]
        if not re.fullmatch(r"[ABCP]-[0-9]{2,}", key) or key in items:
            raise ValueError(f"Invalid or repeated ID in {name} row {number}")
        detail = " • ".join(x for x in extras if x and x != "—")
        if detail:
            item["extra"] = detail
        items[key] = item
    if not items:
        raise ValueError(f"Empty XLSX issue table for {name}")
    return items


def _import(book):
    names = book.namelist()
    if (len(names) > 256 or len(names) != len(set(names))
            or sum(p.file_size for p in book.infolist()) > 16_000_000
            or any(p.flag_bits & 1 or p.file_size > 4_000_000
                   or p.compress_type not in (ZIP_STORED, ZIP_DEFLATED)
                   or p.filename.startswith("/") or ".." in p.filename.split("/")
                   or "\\" in p.filename or p.filename.lower().endswith(".bin")
                   for p in book.infolist())):
        raise ValueError("Unsafe or oversized XLSX archive")
    sheets = _sheets(book)
    shared = []
    if "xl/sharedStrings.xml" in names:
        shared = [_text(s) for s in _xml(book, "xl/sharedStrings.xml").findall("{*}si")]
    available = [name for name in _LAYOUTS if name in sheets]
    if not available or (len(available) > 1 and _REGISTER not in sheets):
        raise ValueError("Missing or ambiguous legacy issue table")
    items = _table(book, sheets, shared, available[0])
    original, performance = {}, {}
    if _REGISTER in sheets and _REVIEW in sheets:
        original = _table(book, sheets, shared, _REVIEW)
        if original.keys() - items.keys():
            raise ValueError("Register is missing earlier review items")
    aliases = {}
    if _REGISTER in sheets and _PERFORMANCE in sheets:
        # The combined workbook groups some performance cases under earlier
        # issue IDs. Keep their distinct acceptance checks without new issues.
        performance = _table(book, sheets, shared, _PERFORMANCE)
        accounted_for = set(items)
        for item in items.values():
            detail = item.get("extra", "")
            match = re.match(r"B([0-9]{2,})\b", detail)
            if match:
                key = "P-" + match[1]
                aliases.setdefault(key, []).append(item["id"])
                linked = performance[key]
                accounted_for.add(key)
                evidence = linked["extra"].partition(" • ")[2]
                item["extra"] = " • ".join([detail, evidence, linked["check"]])
        if performance.keys() - accounted_for:
            raise ValueError("Register is missing earlier performance items")
    for name, sources in ((_REVIEW, original),
                          (_PERFORMANCE, performance)):
        for key in items.keys() & sources.keys():
            row = items[key]
            source = sources[key]
            if row["title"] != source["title"]:
                raise ValueError(f"Different titles for {key} in {name}")
            row["extra"] = " • ".join(filter(None, (source.get("extra"), row.get("extra"))))
    # Keep original relative code locations available for the next recheck.
    for sheet, header, cols in (("الأدلة", 3, "BCDE"), ("مراجع الكود", 4, "BCD")):
        if sheet not in sheets:
            continue
        for number, row in _rows(book, sheets[sheet], shared):
            if number <= header or not any(row.values()):
                continue
            code = row.get("A", "")
            key = "P-" + code[1:] if header == 4 else code
            if key not in items and key not in aliases:
                raise ValueError("Unmatched legacy source reference")
            source = " • ".join([code] + [row[c] for c in cols])
            for target in aliases.get(key, [key]):
                item = items[target]
                item["source_refs"] = (item.get("source_refs", "") + "\n" + source).strip()
    return list(items.values())


def read_legacy(path: Path) -> list[dict]:
    """Return every historical issue or raise ValueError. Never silently reseed."""
    path = Path(path)
    try:
        if path.is_symlink() or not path.is_file() or path.stat().st_size > 8_000_000:
            raise ValueError("Unsafe or oversized XLSX file")
        with ZipFile(path) as book:
            return _import(book)
    except (BadZipFile, OSError, KeyError, RuntimeError, EOFError, zlib.error, ET.ParseError) as exc:
        raise ValueError("Cannot read legacy XLSX report") from exc
