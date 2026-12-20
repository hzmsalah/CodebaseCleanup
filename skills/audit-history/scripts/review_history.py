"""Reconcile verified review evidence with a project's last complete audit.

start and summary read only. finish writes full reports and a separate summary.
Optional --repo scopes use the bundled read-only Node.js documentation checker.
"""
import argparse
from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import sys
import tempfile
import unicodedata

from android_vitals import compare_vitals, read_vitals, validate_vitals, validate_target
from project_docs import describe_docs, inspect_docs, validate_docs
from summary_view import render_html

from history_xlsx import read_legacy

OPEN = "لسه موجودة"
PARTIAL = "اتصلحت جزئيًا"
FIXED = "اتصلحت واتختبرت"
NEW = "مشكلة جديدة"
UNKNOWN = "محتاجة تحقق"
STATES = (OPEN, PARTIAL, FIXED, NEW, UNKNOWN)
STATUS_DISPLAY = {
    "ar": {state: state for state in STATES},
    "en": {
        OPEN: "Still Open",
        PARTIAL: "Partially Fixed",
        FIXED: "Fixed & Verified",
        NEW: "New Issue",
        UNKNOWN: "Needs Verification",
    },
}
SCHEMA = "cleanup-history/1"
MAX_SIZE = 32 * 1024 * 1024
FIELDS = ("area", "title", "impact", "fix", "check")
ID = re.compile(r"[ABCP]-[0-9]{2,6}")
STAMP = "%Y%m%dT%H%M%S%fZ"


def expect(condition, msg):
    if not condition:
        raise ValueError(msg)


def field(obj, key, *, optional=False):
    v = obj.get(key, "") if optional else obj.get(key)
    expect(isinstance(v, str) and len(v) <= 16000 and (optional or v.strip())
           and all(ch >= " " or ch in "\t\n\r" for ch in v), f"Invalid or missing {key}")
    return v.strip()


def shape(obj, allowed):
    expect(isinstance(obj, dict) and obj.keys() <= set(allowed), "Unexpected input fields")


def unique_keys(pairs):
    obj = dict(pairs)
    expect(len(pairs) == len(obj), "Duplicate JSON field")
    return obj


def parse(raw):
    expect(len(raw) <= MAX_SIZE, "JSON exceeds limit")
    obj = json.loads(raw.decode("utf-8-sig"), object_pairs_hook=unique_keys)
    expect(isinstance(obj, dict), "Expected JSON object")
    return obj


def dumps(obj):
    return json.dumps(obj, ensure_ascii=False, indent=2, allow_nan=False) + "\n"


def default_dir():
    configured = os.environ.get("CODEBASE_AUDIT_REPORTS")
    if configured:
        return Path(configured).expanduser()
    return Path(os.environ.get("XDG_STATE_HOME") or Path.home() / ".local/state") / "codebase-audit"


def project_id(project):
    expect(re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,79}", project), "Invalid project slug")
    return project


def label(issue):
    return tuple(" ".join(unicodedata.normalize("NFKC", field(issue, k)).casefold().split())
                 for k in ("area", "title"))


def validate_issues(rows):
    expect(isinstance(rows, list), "Expected issues list")
    ids, keys, labels = set(), set(), set()
    for row in rows:
        expect(isinstance(row, dict), "Invalid issue")
        name = field(row, "id")
        key = field(row, "key")
        expect(ID.fullmatch(name) and int(name[2:]) and name not in ids,
               f"Invalid or repeated issue ID {name}")
        expect(key not in keys and label(row) not in labels, f"Duplicate cause or title for {name}")
        for k in FIELDS:
            field(row, k)
        for k in ("extra", "reason", "remaining", "source_refs", "evidence", "test", "last_verified",
                  "last_evidence", "last_test", "last_remaining"):
            field(row, k, optional=True)
        expect(row.get("status") in STATES and row.get("previous") in (*STATES, "")
               and row.get("last_status") in (*STATES, ""), f"Invalid state for {name}")
        ids.add(name)
        keys.add(key)
        labels.add(label(row))


def counts(rows):
    return {state: sum(i["status"] == state for i in rows) for state in STATES}


def discover(folder, project):
    """Use report dates, never filesystem modification time or another project's report."""
    prefix = re.escape(project_id(project))
    current = re.compile(prefix + r"-Audit-History-(\d{8}T\d{12}Z)\.json")
    old = re.compile(prefix + r"-(Combined-Review|Review|Performance-Audit)-(\d{4}-\d{2}-\d{2})-AR\.xlsx")
    snapshots, legacy, unsupported = [], [], []
    sibling = re.compile(prefix + r"-Audit-History-(\d{8}T\d{12}Z)\.(?:md|xlsx)")
    if not folder.exists():
        return None
    for path in folder.iterdir():
        if match := current.fullmatch(path.name):
            snapshots.append((datetime.strptime(match[1], STAMP), path))
        elif match := sibling.fullmatch(path.name):
            snapshots.append((datetime.strptime(match[1], STAMP), path.with_suffix(".json")))
        elif match := old.fullmatch(path.name):
            legacy.append((datetime.strptime(match[2], "%Y-%m-%d"), match[1], path))
        elif re.match(prefix + r"-(?:Combined-Review|Review|Performance-Audit|Audit-History)-", path.name):
            unsupported.append(path)
    if snapshots:
        # Every published JSON is cumulative. Never replace it with a partial sheet.
        stamp, latest = max(snapshots)
        expect(latest.is_file(), "Latest audit is missing its JSON. Restore it before continuing.")
        expect(not legacy or max(legacy)[0] <= stamp,
               "A newer legacy review needs reconciliation with the existing history")
        return latest
    if legacy:
        # A partial review must never hide an earlier register.
        combined = [r for r in legacy if r[1] == "Combined-Review"]
        if combined:
            best = max(combined)
            expect(best[0] == max(legacy)[0], "Newer standalone review found. Reconcile it with the combined register first.")
            return best[2]
        expect(len(legacy) == 1, "Multiple standalone reviews need an explicit combined register")
        return legacy[0][2]
    expect(not unsupported, "Missing JSON or supported XLSX for existing report. Restore the register.")
    return None


def read_bytes(path):
    expect(not path.is_symlink() and path.is_file() and path.stat().st_size <= MAX_SIZE,
           "Expected a regular local file of at most 32 MiB")
    return path.read_bytes()


def load(folder, project):
    path = discover(folder, project)
    if path is None:
        return dict(project=project, baseline="", base_sha256="", issues=[])
    raw = read_bytes(path)
    base = dict(project=project, baseline=path.name, base_sha256=hashlib.sha256(raw).hexdigest())
    if path.suffix == ".json":
        report = parse(raw)
        expect(report.get("schema") == SCHEMA and report.get("project") == project,
               "History schema or project mismatch")
        created = datetime.strptime(field(report, "created"), "%Y-%m-%dT%H:%M:%S.%fZ")
        expect(path.name == filename(project, created) + ".json", "History timestamp mismatch")
        rows = report.get("issues")
        validate_issues(rows)
        expect(counts(rows) == report.get("counts"), "History counts do not reconcile")
        expect(report.get("digest") == digest(report), "History content changed. Restore the last complete version.")
    else:
        rows = read_legacy(path)
        expect(rows and raw == read_bytes(path), "Empty workbook or workbook changed during import")
        for row in rows:
            row.update(key="legacy/" + row["id"], status=UNKNOWN, previous="",
                       last_status="", last_verified="")
        validate_issues(rows)
    return dict(base, issues=rows)


def digest(report):
    content = {k: v for k, v in report.items() if k != "digest"}
    return hashlib.sha256(json.dumps(content, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


WEB = {"html": "HTML والنماذج", "css": "CSS", "mobile": "الموبايل واتجاه الصفحة",
       "accessibility": "إتاحة الاستخدام", "javascript": "JavaScript والأداء", "sql": "استعلامات SQL"}
WEB_EN = {"html": "HTML & Forms", "css": "CSS", "mobile": "Mobile & Page Direction",
          "accessibility": "Accessibility", "javascript": "JavaScript & Performance", "sql": "SQL Queries"}
COVERAGE = {"pending": "محتاج فحص", "reviewed": "اتراجع", "outside": "خارج النطاق"}
COVERAGE_EN = {"pending": "Needs Check", "reviewed": "Reviewed", "outside": "Out of Scope"}


def web_lines(web, *, lang="ar"):
    expect(lang in ("ar", "en"), "Unsupported language")
    if web == {}:
        return []
    expect(isinstance(web, dict) and web.keys() == WEB.keys(), "Keep all six web topics")
    topic_map = WEB_EN if lang == "en" else WEB
    cov_map = COVERAGE_EN if lang == "en" else COVERAGE
    notes = []
    for topic, label in topic_map.items():
        row = web[topic]
        shape(row, ("coverage", "note"))
        status, note = field(row, "coverage"), field(row, "note", optional=True)
        expect(status in COVERAGE and len(note) <= 240 and (status == "pending" or usable(note)),
               "Give concise evidence for reviewed topics and reasons for exclusions")
        notes.append(f"{label} · {cov_map[status]}" + (" — " + " ".join(note.split()) if note else ""))
    return notes


def template(base, documentation=None, android=None, web=False, android_target=None):
    expect(android_target is None or android, "An Android target requires an analysis")
    return dict(project=base["project"], base_sha256=base["base_sha256"],
                revision="", scope="", checks=[], new=[], plan=[],
                documentation=documentation or [], android=android or [],
                android_target=validate_target(android_target),
                web={topic: dict(coverage="pending", note="") for topic in WEB} if web else {})


def usable(text):
    return text.casefold() not in {"", "—", "-", "?", "n/a", "none", "unknown", "tbd", "...", "غير معروف"}


def update(row, check, revision):
    """Derive statuses from the auditor's current evidence, never from absence."""
    prev = row["status"]
    result = dict(row, previous=prev, evidence="", test="", remaining="", reopened=False,
                  reason="مفيش دليل جديد في نطاق المراجعة دي.", status=UNKNOWN)
    if check is None:
        return result
    shape(check, ["id", "outcome", "evidence", "test", "remaining", "passed", "all_cases", "note"])
    outcome = field(check, "outcome")
    proof = field(check, "evidence", optional=True)
    test = field(check, "test", optional=True)
    left = field(check, "remaining", optional=True)
    for k in ("passed", "all_cases"):
        expect(k not in check or type(check[k]) is bool, f"{k} must be a boolean")
    result.update(evidence=proof, test=test, remaining=left)
    state, reason = UNKNOWN, "الدليل الحالي غير كافي لتأكيد الحالة."
    if outcome == "unknown":
        reason = field(check, "note", optional=True) or reason
    elif outcome == "present":
        if usable(proof):
            state = OPEN
            reason = ("المشكلة رجعت بعد إصلاح موثّق." if row["last_status"] == FIXED
                      else "الدليل الحالي بيأكد استمرار المشكلة.")
    elif outcome == "partial":
        if usable(proof) and usable(left):
            state, reason = PARTIAL, "اتأكد جزء من الإصلاح، ولسه فيه جزء محتاج شغل."
        else:
            reason = "محتاج دليل على الجزء اللي اتصلح ووصف الجزء المتبقي."
    elif outcome == "fixed":
        if (usable(proof) and usable(test) and check.get("passed")
                and check.get("all_cases") and not left):
            state, reason = FIXED, "فيه دليل على الإصلاح واختبار ناجح لكل حالات البند على النسخة المراجعة."
        else:
            reason = "إثبات الإصلاح محتاج دليل واختبار ناجح لكل الحالات بدون جزء متبقّي."
    else:
        raise ValueError("Unknown check outcome")
    result.update(status=state, reason=reason, reopened=state == OPEN and row["last_status"] == FIXED)
    if state != UNKNOWN:
        result.update(last_verified=revision, last_status=state, last_evidence=proof,
                      last_test=test, last_remaining=left)
    return result


def reconcile(base, delta, now, *, lang="ar"):
    expect(lang in ("ar", "en"), "Unsupported language")
    shape(delta, template(base))
    expect(delta.get("project") == base["project"] and delta.get("base_sha256") == base["base_sha256"],
           "Wrong project or stale review. Reload the latest history and reconcile again.")
    revision, scope = field(delta, "revision"), field(delta, "scope")
    expect(usable(revision) and usable(scope), "Provide a concrete revision and scope")
    expect(isinstance(delta.get("checks"), list) and isinstance(delta.get("new"), list),
           "checks and new must be lists")
    ids = {r["id"] for r in base["issues"]}
    checks = {}
    for ch in delta["checks"]:
        expect(isinstance(ch, dict), "Expected a check object")
        name = field(ch, "id")
        expect(name in ids and name not in checks, f"Unknown or repeated check {name}")
        checks[name] = ch
    rows = [update(r, checks.get(r["id"]), revision) for r in base["issues"]]
    for finding in delta["new"]:
        shape(finding, (*FIELDS, "batch", "key", "evidence", "extra"))
        batch, key = field(finding, "batch"), field(finding, "key")
        expect(batch in ("A", "B", "C", "P") and re.fullmatch(r"[a-z0-9][a-z0-9._/-]{1,119}", key)
               and not key.startswith("legacy/"), "Expected A/B/C/P and a stable lowercase cause key")
        expect(usable(field(finding, "evidence")), "A new finding needs evidence")
        number = max((int(i[2:]) for i in ids if i.startswith(batch+"-")), default=0) + 1
        name = f"{batch}-{number:02d}"
        ids.add(name)
        rows.append(dict({k: field(finding, k) for k in FIELDS}, id=name, key=key,
                         extra=field(finding, "extra", optional=True),
                         evidence=field(finding, "evidence"), test="", remaining="",
                         previous="", status=NEW, reason="أول ظهور موثّق في السجل.",
                         last_status=NEW, last_verified=revision, last_evidence=field(finding, "evidence")))
    validate_issues(rows)
    report = dict(base, schema=SCHEMA, created=now.strftime("%Y-%m-%dT%H:%M:%S.%fZ"),
                  revision=revision, scope=scope, issues=rows, counts=counts(rows))
    report["web"] = delta.get("web", {})
    report["documentation"] = validate_docs(delta.get("documentation", []))
    report["android"] = validate_android(delta.get("android", []))
    report["android_target"] = delta.get("android_target")
    report["summary"] = build_summary(report, delta.get("plan"), lang=lang)
    report["digest"] = digest(report)
    expect(len(dumps(report).encode()) <= MAX_SIZE, "Snapshot too large to reload")
    return report


def filename(project, now):
    return project + "-Audit-History-" + now.strftime(STAMP)


def md(value):
    text = " ".join(value.split())
    for c in "\\|*_\x60[]~!":
        text = text.replace(c, "\\" + c)
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;") or "—"


def validate_android(items):
    expect(isinstance(items, list) and len(items) <= 2, "Use current Android analysis and optionally a baseline")
    for item in items:
        validate_vitals(item)
    if len(items) == 2:
        expect(all(items[0][k] == items[1][k] for k in ("kind", "artifact")),
               "Compare Android analyses for the same artifact type and category")
    return items


def android_lines(items, target=None, *, lang="ar"):
    expect(lang in ("ar", "en"), "Unsupported language")
    validate_android(items)
    return compare_vitals(items, target=target, lang=lang)


def build_summary(report, plan=None, *, lang="ar"):
    """One source for the printable report, spreadsheet and chat handoff."""
    expect(lang in ("ar", "en"), "Unsupported language")
    en = lang == "en"
    status_map = STATUS_DISPLAY[lang]
    rows = report["issues"]
    active = {r["id"]: r for r in rows if r["status"] in (OPEN, PARTIAL, NEW)}
    by_key = {r["key"]: r["id"] for r in active.values()}
    reopened = [r["id"] for r in rows if r.get("reopened") or
                (r["status"] == OPEN and r.get("previous") == FIXED)]
    fixed = [r["id"] for r in rows if r["status"] == FIXED and r["previous"] != FIXED]
    changes = Counter((r["previous"], r["status"]) for r in rows
                      if r["previous"] and r["previous"] != r["status"])
    if en:
        transitions = [f'{n} from "{status_map.get(old, old)}" to "{status_map.get(current, current)}"'
                       for (old, current), n in changes.most_common()]
    else:
        transitions = [f'{n} من «{old}» إلى «{current}»'
                       for (old, current), n in changes.most_common()]
    groups, covered = [], set()
    if plan is None:
        plan = []
    expect(isinstance(plan, list) and len(plan) <= 12, "Use at most twelve priority groups")
    keys = ("title", "problem", "solution", "expected", "guard")
    for group in plan:
        shape(group, (*keys, "ids"))
        refs = group.get("ids")
        expect(isinstance(refs, list) and refs, "Each priority needs active issue IDs or cause keys")
        ids = []
        for ref in refs:
            expect(isinstance(ref, str), "Invalid priority reference")
            name = by_key.get(ref, ref)
            expect(name in active and name not in covered, "Unknown, inactive or duplicate priority reference")
            ids.append(name)
            covered.add(name)
        card = {k: field(group, k) for k in keys}
        expect(all(usable(v) and len(v) <= 320 for v in card.values()),
               "Use concise priority text (1–320 characters per field)")
        groups.append(dict(card, ids=ids))

    # Older evidence files have no authored plan. Derive a shortlist using
    # verified issues only, without guessing a promised improvement or ETA.
    if not groups:
        def priority(r):
            return (r["id"] not in reopened, "ABPC".index(r["id"][0]),
                    r["status"] != NEW, int(r["id"][2:]))

        for r in sorted(active.values(), key=priority)[:5]:
            problem = r["title"]
            if r["status"] == PARTIAL:
                problem += (" · Remaining — " if en else " · المتبقي — ") + r["remaining"]
            groups.append(dict(ids=[r["id"]], title=r["area"], problem=problem,
                               solution=r["fix"],
                               expected=("Target outcome: avoid " if en else "الهدف تفادي الأثر ده — ") + r["impact"],
                               guard=r["check"]))
            covered.add(r["id"])
    pending = [r for r in rows if r["status"] == UNKNOWN]
    pending.sort(key=lambda r: not bool(r.get("evidence")))
    return dict(project=report["project"], revision=report["revision"], scope=report["scope"],
                created=report["created"], baseline=report["baseline"], total=len(rows),
                counts=counts(rows), new_ids=[r["id"] for r in rows if r["status"] == NEW],
                reopened=reopened, newly_fixed=fixed, unlisted=len(active) - len(covered),
                documentation=describe_docs(report.get("documentation", []), lang=lang),
                web=web_lines(report.get("web", {}), lang=lang),
                android=android_lines(report.get("android", []), report.get("android_target"), lang=lang),
                authored=bool(plan), plan=groups, transitions=transitions,
                verify=[dict(id=r["id"], title=r["area"], check=r["check"])
                        for r in pending[:3]])


def summary_markdown(brief, *, lang="ar"):
    expect(lang in ("ar", "en"), "Unsupported language")
    en = lang == "en"
    status_map = STATUS_DISPLAY[lang]
    if en:
        lines = [f"# Audit Brief — {md(brief['project'])}", "",
                 f"**{md(brief['revision'])}** · {md(brief['created'][:10])} UTC",
                 "", md(brief["scope"]), "", "## Audit Summary", "",
                 "| " + " | ".join(status_map[s] for s in STATES) + " | Total |",
                 "| " + " | ".join(["---:"] * (len(STATES) + 1)) + " |",
                 "| " + " | ".join(str(brief["counts"][s]) for s in STATES) + f" | {brief['total']} |", ""]
        lines.append("Compared against " + md(brief["baseline"]) if brief["baseline"]
                     else "First recorded audit for this project.")
        if brief["transitions"]:
            lines.extend(["", "**Previous status changes**", ""])
            lines.extend("- " + change for change in brief["transitions"])
        for key, label in (("new_ids", "Newly found"), ("reopened", "Reopened after fix"),
                           ("newly_fixed", "Verified fixed")):
            ids = brief[key]
            if ids:
                lines.append(f"- **{label}** ({len(ids)}): " + ", ".join(ids[:8]) +
                             (" … see full register" if len(ids) > 8 else ""))
        lines.extend(["", "Test status applies to the reviewed revision only. Release requires separate approval."])
        if brief["plan"]:
            lines.extend(["", "## Prioritized Fixes & Expected Changes", ""])
            for i, row in enumerate(brief["plan"], 1):
                lines.extend([f"### {i}. {md(row['title'])} · " + ", ".join(row["ids"]), "",
                              md(row["problem"]), "",
                              "- **Proposed Fix** — " + md(row["solution"]),
                              "- **Expected Change** — " + md(row["expected"]),
                              "- **Acceptance Check** — " + md(row["guard"]), ""])
            if brief["unlisted"]:
                lines.append(f"{brief['unlisted']} additional open issue(s) remain in the detailed report.")
        else:
            lines.extend(["", "No confirmed open issues require proposed fixes within this review scope."])
        if brief.get("web"):
            lines.extend(["", "## Web & SQL Review · W3Schools", ""])
            lines.extend("- " + md(note) for note in brief["web"])
        if brief.get("android"):
            lines.extend(["", "## Android Code Optimization & DEX", ""])
            lines.extend("- " + md(note) for note in brief["android"])
        if brief.get("documentation"):
            lines.extend(["", "## Project Documentation", ""])
            lines.extend("- " + md(note) for note in brief["documentation"])
        if brief["verify"]:
            lines.extend(["", "## Remaining Verification Checks", ""])
            for r in brief["verify"]:
                lines.append(f"- **{r['id']} · {md(r['title'])}** — {md(r['check'])}")
            if brief["counts"][UNKNOWN] > len(brief["verify"]):
                lines.append("See the detailed register for all remaining verification checks.")
        return "\n".join(lines) + "\n"

    lines = [f"# ملخص مراجعة {md(brief['project'])}", "",
             f"**{md(brief['revision'])}** · {md(brief['created'][:10])} UTC",
             "", md(brief["scope"]), "", "## نتيجة المراجعة", "",
             "| " + " | ".join(STATES) + " | الإجمالي |",
             "| " + " | ".join(["---:"] * (len(STATES) + 1)) + " |",
             "| " + " | ".join(str(brief["counts"][s]) for s in STATES) + f" | {brief['total']} |", ""]
    if brief["baseline"]:
        lines.append("المقارنة مع " + md(brief["baseline"]))
    else:
        lines.append("دي أول مراجعة مسجّلة للمشروع.")
    if brief["transitions"]:
        lines.extend(["", "**تغيّر تصنيف البنود السابقة**", ""])
        lines.extend("- " + change for change in brief["transitions"])
    for key, label in (("new_ids", "ظهرت لأول مرة"), ("reopened", "رجعت بعد إصلاح"),
                       ("newly_fixed", "انتقلت لحالة اتصلحت واتختبرت")):
        ids = brief[key]
        if ids:
            lines.append(f"- **{label}** ({len(ids)})  " + "، ".join(ids[:8]) +
                         (" … والباقي في السجل" if len(ids) > 8 else ""))
    lines.extend(["", "حالة الاختبار تخص النسخة المراجعة. النشر محتاج تأكيد مستقل."])
    if brief["plan"]:
        lines.extend(["", "## الحلول المقترحة بالترتيب وإيه اللي هيتغيّر لو اتنفذت", ""])
        for i, row in enumerate(brief["plan"], 1):
            lines.extend([f"### {i}. {md(row['title'])} · " + "، ".join(row["ids"]), "",
                          md(row["problem"]), "",
                          "- **الحل المقترح** — " + md(row["solution"]),
                          "- **التغيير المتوقع** — " + md(row["expected"]),
                          "- **اختبار القبول** — " + md(row["guard"]), ""])
        if brief["unlisted"]:
            lines.append(f"فيه {brief['unlisted']} بند إضافي محتاج متابعة في التقرير التفصيلي.")
    else:
        lines.extend(["", "مفيش بنود مؤكدة مفتوحة نقدر نقترح لها إصلاح في نطاق المراجعة دي."])
    if brief.get("web"):
        lines.extend(["", "## مراجعة الويب وSQL · W3Schools", ""])
        lines.extend("- " + md(note) for note in brief["web"])
    if brief.get("android"):
        lines.extend(["", "## تحسين كود Android وملفات DEX", ""])
        lines.extend("- " + md(note) for note in brief["android"])
    if brief.get("documentation"):
        lines.extend(["", "## توثيق المشروع", ""])
        lines.extend("- " + md(note) for note in brief["documentation"])
    if brief["verify"]:
        lines.extend(["", "## إيه اللي لسه محتاج تحقق؟", ""])
        for r in brief["verify"]:
            lines.append(f"- **{r['id']} · {md(r['title'])}** — {md(r['check'])}")
        if brief["counts"][UNKNOWN] > len(brief["verify"]):
            lines.append("باقي خطوات التحقق موجودة في السجل التفصيلي.")
    return "\n".join(lines) + "\n"


def markdown(report, *, lang="ar"):
    expect(lang in ("ar", "en"), "Unsupported language")
    en = lang == "en"
    status_map = STATUS_DISPLAY[lang]
    if en:
        lines = [f"# Audit Register — {md(report['project'])}", "",
                 f"Reviewed revision **{md(report['revision'])}** · {md(report['scope'])}",
                 f"\nPrevious baseline `{report['baseline'] or '—'}` · {report['created']}", "",
                 f"Total tracked issues: **{len(report['issues'])}**. Unverified items remain in Needs Verification.",
                 "", "| Status | Count |", "| --- | ---: |"]
        lines.extend(f"| {status_map.get(s, s)} | {n} |" for s, n in report["counts"].items())
        lines += ["", "| ID | Issue | Previous | Current | Reason | Last Verified Status | Verified Revision |",
                  "| --- | --- | --- | --- | --- | --- | --- |"]
        for r in report["issues"]:
            vals = [status_map.get(r.get(k, ""), r.get(k, "")) if k in ("previous", "status", "last_status") else r.get(k, "")
                    for k in ("id", "title", "previous", "status", "reason", "last_status", "last_verified")]
            lines.append("| " + " | ".join(md(v) for v in vals) + " |")
        if report.get("web"):
            lines.extend(["", "## Web & SQL Review · W3Schools", ""])
            lines.extend("- " + md(note) for note in web_lines(report["web"], lang="en"))
            lines.extend(["", "Coverage records reviewed topics; confirmed defects carry their own IDs and states in the register."])
        if report.get("android"):
            lines.extend(["", "## Android Code Optimization & DEX", ""])
            lines.extend("- " + md(note) for note in android_lines(report["android"], report.get("android_target"), lang="en"))
            lines.extend(["", "[Android vitals](https://developer.android.com/topic/performance/vitals/code-optimization)"])
        if report.get("documentation"):
            lines.extend(["", "## Project Documentation & Specification Check", ""])
            lines.extend("- " + md(note) for note in describe_docs(report["documentation"], lang="en"))
            lines.extend(["", "Inventory buckets are heuristic; confirmed code-vs-doc mismatches are logged with evidence in the register."])
        lines += ["", "## Issue Details"]
        for r in report["issues"]:
            lines += ["", f"### {r['id']} · {md(r['area'])} · {md(r['title'])}", ""]
            if r["status"] == UNKNOWN and r.get("last_verified"):
                for k, title in (("last_evidence", "Last verified evidence"), ("last_test", "Last verified test"),
                                 ("last_remaining", "Remaining at last check")):
                    if r.get(k):
                        lines.append(f"- **{title}** — {md(r[k])}")
            for k, title in (("evidence", "Current evidence"), ("test", "Test result"), ("remaining", "Remaining"),
                             ("impact", "Impact"), ("fix", "Proposed fix"), ("check", "Acceptance check"),
                             ("extra", "Related details"), ("source_refs", "Original report refs")):
                if r.get(k):
                    lines.append(f"- **{title}** — {md(r[k])}")
        return "\n".join(lines) + "\n"

    lines = [f"# متابعة مراجعة {md(report['project'])}", "",
             f"النسخة المراجعة **{md(report['revision'])}** · {md(report['scope'])}",
             f"\nالسجل السابق `{report['baseline'] or '—'}` · {report['created']}", "",
             f"إجمالي البنود **{len(report['issues'])}**. أي بند من غير دليل حالي يفضل محتاج تحقق.",
             "", "| الحالة | العدد |", "| --- | ---: |"]
    lines.extend(f"| {s} | {n} |" for s, n in report["counts"].items())
    lines += ["", "| الرقم | المشكلة | السابقة | الحالية | السبب | آخر حالة مؤكدة | نسخة التحقق |",
              "| --- | --- | --- | --- | --- | --- | --- |"]
    for r in report["issues"]:
        lines.append("| " + " | ".join(md(r.get(k, "")) for k in
                     ("id", "title", "previous", "status", "reason", "last_status", "last_verified")) + " |")
    if report.get("web"):
        lines.extend(["", "## مراجعة الويب وSQL · W3Schools", ""])
        lines.extend("- " + md(note) for note in web_lines(report["web"], lang="ar"))
        lines.extend(["", "التغطية بتوضح إيه اللي اتراجع. البنود المؤكدة ليها أرقامها وحالاتها في السجل."])
    if report.get("android"):
        lines.extend(["", "## تحسين كود Android وملفات DEX", ""])
        lines.extend("- " + md(note) for note in android_lines(report["android"], report.get("android_target"), lang="ar"))
        lines.extend(["", "[Android vitals](https://developer.android.com/topic/performance/vitals/code-optimization)"])
    if report.get("documentation"):
        lines.extend(["", "## توثيق المشروع ومراجعة المواصفات", ""])
        lines.extend("- " + md(note) for note in describe_docs(report["documentation"], lang="ar"))
        lines.extend(["", "تصنيف الملفات تقديري. أي اختلاف مؤكّد مع الكود يتسجّل بدليله ورقمه في المتابعة."])
    lines += ["", "## تفاصيل كل بند"]
    for r in report["issues"]:
        lines += ["", f"### {r['id']} · {md(r['area'])} · {md(r['title'])}", ""]
        if r["status"] == UNKNOWN and r.get("last_verified"):
            for k, title in (("last_evidence", "آخر دليل موثّق"), ("last_test", "آخر اختبار موثّق"),
                             ("last_remaining", "المتبقي وقت آخر تحقق")):
                if r.get(k):
                    lines.append(f"- **{title}** — {md(r[k])}")
        for k, title in (("evidence", "الدليل الحالي"), ("test", "الاختبار"), ("remaining", "المتبقي"),
                         ("impact", "التأثير"), ("fix", "الحل المقترح"), ("check", "طريقة التحقق"),
                         ("extra", "تفاصيل مرتبطة"), ("source_refs", "مراجع التقرير الأصلي")):
            if r.get(k):
                lines.append(f"- **{title}** — {md(r[k])}")
    return "\n".join(lines) + "\n"


def publish(folder, report, excel=False, *, lang="ar"):
    expect(lang in ("ar", "en"), "Unsupported language")
    # Competing runs must not overwrite each other or advance a stale baseline.
    folder = folder.resolve()
    for parent in (folder, *folder.parents):
        expect(not (parent / ".git").is_file() and not (parent / ".git/HEAD").exists(),
               "Choose a private reports directory outside Git working trees.")
    project = report["project"]
    stem = filename(project, datetime.strptime(report["created"], "%Y-%m-%dT%H:%M:%S.%fZ"))
    folder.mkdir(parents=True, exist_ok=True, mode=0o700)
    lock = folder / f".{project}.review.lock"
    lock.mkdir(mode=0o700)
    written = []
    try:
        latest = load(folder, project)
        expect(latest["base_sha256"] == report["base_sha256"], "Baseline changed, reload before publishing")
        if latest["baseline"].endswith(".json"):
            expect(stem + ".json" > latest["baseline"], "Clock precedes latest report")
        with tempfile.TemporaryDirectory(dir=folder) as work:
            dest = Path(work)
            (dest / (stem + ".md")).write_text(markdown(report, lang=lang), encoding="utf-8")
            if excel:
                from history_excel import write_excel
                write_excel(report, dest / (stem + ".xlsx"), lang=lang)
            (dest / (stem + ".json")).write_text(dumps(report), encoding="utf-8")
            short = stem.replace("-Audit-History-", "-Audit-Summary-")
            brief = report["summary"]
            (dest / (short + ".md")).write_text(summary_markdown(brief, lang=lang), encoding="utf-8")
            (dest / (short + ".html")).write_text(render_html(brief, lang=lang), encoding="utf-8")
            # Publish JSON last. A failed export never replaces the previous report.
            for path in sorted(dest.iterdir(), key=lambda p: (p.suffix == ".json", p.name)):
                path.chmod(0o600)
                target = folder / path.name
                os.link(path, target)
                written.append(target)
    except Exception:
        for path in written:
            path.unlink(missing_ok=True)
        raise
    finally:
        lock.rmdir()
    return [str(p) for p in written]


def saved_summary(directory, base, proposal=None, *, lang="ar"):
    """Re-render a validated snapshot without creating a new review."""
    expect(lang in ("ar", "en"), "Unsupported language")
    expect(base["baseline"].endswith(".json"), "A saved JSON review is required")
    raw = read_bytes(directory / base["baseline"])
    expect(hashlib.sha256(raw).hexdigest() == base["base_sha256"], "Snapshot changed during read")
    report = parse(raw)
    if proposal is not None:
        shape(proposal, ("project", "base_sha256", "plan"))
        expect(proposal.get("project") == base["project"]
               and proposal.get("base_sha256") == base["base_sha256"] and "plan" in proposal,
               "Expected a plan for the selected project and snapshot")
        plan = proposal["plan"]
    else:
        saved = report.get("summary", {})
        plan = saved.get("plan") if saved.get("authored") else None
    return build_summary(report, plan, lang=lang)


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["start", "finish", "summary"])
    parser.add_argument("--web", action="store_true", help="start only, include W3Schools review topics")
    parser.add_argument("--android-json", type=Path, help="start only, existing android analyze JSON")
    parser.add_argument("--android-target", type=int, metavar="PERCENT",
                        help="optional project target each DEX score must exceed (integer 0–99)")
    parser.add_argument("--android-before", type=Path, help="optional earlier analysis for comparison")
    parser.add_argument("--android-kind", choices=["app", "game"], help="artifact category, defaults to app")
    parser.add_argument("--repo", action="append", default=[], metavar="Label=DIR",
                        help="start only, include read-only ProjectDocs counts for this directory (repeatable)")
    parser.add_argument("--format", choices=["md", "html", "json"], help="summary output to stdout")
    parser.add_argument("--lang", choices=["ar", "en"], default="ar",
                        help="Output language for finish/summary reports (ar or en; default: ar)")
    parser.add_argument("--project", required=True, help="Stable project slug shared by all audit modes")
    parser.add_argument("--reports", type=Path, default=default_dir(), help="Private reports directory")
    parser.add_argument("--input", type=Path, help="Evidence delta JSON from this audit")
    parser.add_argument("--preview", action="store_true", help="Print the next snapshot without saving")
    parser.add_argument("--excel", action="store_true", help="Also export Excel using existing openpyxl")
    args = parser.parse_args()
    try:
        directory = args.reports.expanduser().resolve()
        base = load(directory, args.project)
        expect(not (args.android_before or args.android_kind or args.android_target is not None) or args.android_json,
               "--android-before, --android-kind and --android-target require --android-json")
        expect(not args.web or args.action == "start", "--web belongs to start")
        expect(not args.android_json or args.action == "start", "Android JSON belongs to start")
        expect(not args.repo or args.action == "start", "--repo belongs to start. Keep documentation in the template.")
        if args.action == "summary":
            expect(not (args.excel or args.preview), "summary only prints a saved review to stdout")
            plan = parse(read_bytes(args.input)) if args.input else None
            brief = saved_summary(directory, base, plan, lang=args.lang)
            formatter = {
                "md": lambda b: summary_markdown(b, lang=args.lang),
                "html": lambda b: render_html(b, lang=args.lang),
                "json": dumps,
            }
            print(formatter[args.format or "md"](brief), end="")
            return
        expect(not args.format, "--format applies only to summary")
        if args.action == "start":
            expect(not (args.input or args.preview or args.excel), "start is read-only")
            android = [read_vitals(p, args.android_kind or "app")
                       for p in (args.android_before, args.android_json) if p]
            delta = template(base, inspect_docs(args.repo), validate_android(android), args.web, args.android_target)
            output = dict(base, template=delta, reports=str(directory))
        else:
            expect(args.input and not (args.preview and args.excel), "Provide --input. Excel requires saving.")
            report = reconcile(base, parse(read_bytes(args.input)), datetime.now(timezone.utc), lang=args.lang)
            if args.preview:
                output = report
            else:
                files = publish(directory, report, args.excel, lang=args.lang)
                output = dict(files=files, baseline=report["baseline"], counts=report["counts"],
                              total=len(report["issues"]), summary=report["summary"])
        print(dumps(output), end="")
    except (OSError, ValueError, ImportError, RecursionError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
