"""Carry ProjectDocs aggregate observations into the audit without storing paths."""
from pathlib import Path
import json
import os
import re
import subprocess


INVENTORY = {"files", "guides", "triage", "archives"}
READINESS = {"missing", "notes", "tokens", "questions", "gaps"}
CHECKED = ("partial", "draft", "clear")
LABELS = {
    "missing": "ملف المواصفات مش موجود في النطاق ده. راجع دليل المشروع الحالي.",
    "unchecked": "تعذّر فحص المواصفات. راجع المسار والحجم والروابط وإعدادات القالب.",
    "unavailable": "تعذّر فحص التوثيق. راجع توفر Node.js 20+ ومسار المجلد وصلاحيات القراءة.",
    "partial": "تغطية قالب المواصفات جزئية. راجع الأقسام الناقصة أو الفاضية.",
    "draft": "راجع مسودة المواصفات قبل التنفيذ.",
    "clear": "الفحص الآلي ما لقاش ملاحظات في القالب. طابق المحتوى مع الكود والاختبارات.",
}


def validate_docs(items):
    if not isinstance(items, list) or len(items) > 32:
        raise ValueError("Expected up to 32 documentation scopes")
    names = set()
    for item in items:
        if not isinstance(item, dict):
            raise ValueError("Invalid documentation entry")
        name, state = item.get("name"), item.get("state")
        if (not isinstance(name, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,47}", name)
                or name.casefold() in names or not isinstance(state, str) or state not in LABELS):
            raise ValueError("Use unique short documentation scope names")
        names.add(name.casefold())
        keys = set() if state == "unavailable" else INVENTORY
        if state in CHECKED:
            keys = keys | READINESS
        if set(item) != keys | {"name", "state"} or any(
                type(item[k]) is not int or not 0 <= item[k] <= 10**9 for k in keys):
            raise ValueError("Invalid documentation counts")
        if keys and sum(item[k] for k in INVENTORY - {"files"}) > item["files"]:
            raise ValueError("Documentation inventory mismatch")
        if state == "clear" and any(item[k] for k in READINESS):
            raise ValueError("Inconsistent specification status")
    return items


def inspect_docs(targets):
    result = []
    script = Path(__file__).resolve().with_name("project-docs.mjs")
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith("NODE_")}
    for pair in targets:
        name, _, path = pair.partition("=")
        if not path:
            raise ValueError("Use --repo Label=/path/to/repo")
        validate_docs(result + [dict(name=name, state="unavailable")])
        command = ["node", str(script), "--target", str(Path(path).expanduser().resolve())]
        try:
            raw = subprocess.check_output(command, timeout=60, cwd=script.parent, env=env,
                                          stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL)
            values = json.loads(raw)
        except (OSError, subprocess.SubprocessError, ValueError):
            values = dict(state="unavailable")
        result.append(dict(values, name=name))
    return validate_docs(result)


def describe_docs(items):
    lines = []
    for item in validate_docs(items):
        state = item["state"]
        text = item["name"] + " — "
        if state != "unavailable":
            text += (f'{item["files"]} ملف توثيق، منهم {item["guides"]} دليل محتمل، '
                     f'{item["triage"]} محتاج تصنيف و{item["archives"]} مرشّح للأرشفة. ')
        text += LABELS[state]
        if state in ("draft", "partial"):
            text += (f' أقسام ناقصة {item["missing"]}، ملاحظات قالب {item["notes"]}، '
                     f'خانات فاضية {item["tokens"]}، أسئلة مفتوحة {item["questions"]}، '
                     f'متطلبات ناقصة الربط {item["gaps"]}.')
        lines.append(text)
    return lines
