#!/usr/bin/env python3
"""Offline before/after comparison. Accept one snapshot, two ordered snapshots
or a combined {"before": {...}, "after": {...}} JSON. A snapshot has an
offset-aware start_utc and end_utc_exclusive, and at least one of api, host,
sql or incidents. Optional sidecars must cover the exact same time range.
No files are created. See references/api-server-performance.md for units.
"""
import argparse
import json
from pathlib import Path
import re
import sys

from api_window import SafeParser, utc

LIMIT = 4 * 1024 * 1024
HOST_LABELS = {
    "en": {
        "cpu_busy_pct": "CPU busy %", "iowait_pct": "I/O wait %",
        "cpu_steal_pct": "CPU steal %", "memory_total_gib": "Memory total GiB",
        "memory_available_gib": "Memory available GiB", "memory_used_pct": "Memory used %",
        "swap_total_gib": "Swap total GiB", "swap_used_gib": "Swap used GiB",
        "swap_used_pct": "Swap used %", "disk_used_pct": "Disk used %",
        "disk_free_gib": "Disk free GiB", "disk_inodes_used_pct": "Inodes used %",
        **{f"load_{m}m": f"Load average ({m}m)" for m in (1, 5, 15)},
        **{f"{k}_psi_some_10s_pct": f"{k.upper()} PSI some avg10 %" for k in ("cpu", "memory", "io")},
    },
    "ar": {
        "cpu_busy_pct": "انشغال المعالج %", "iowait_pct": "انتظار I/O %",
        "cpu_steal_pct": "وقت المعالج المسحوب %", "memory_total_gib": "إجمالي الذاكرة GiB",
        "memory_available_gib": "الذاكرة المتاحة GiB", "memory_used_pct": "استخدام الذاكرة %",
        "swap_total_gib": "إجمالي Swap GiB", "swap_used_gib": "المستخدم من Swap GiB",
        "swap_used_pct": "استخدام Swap %", "disk_used_pct": "استخدام القرص %",
        "disk_free_gib": "المتاح على القرص GiB", "disk_inodes_used_pct": "استخدام inodes %",
        **{f"load_{m}m": f"متوسط الحمل خلال {m} دقيقة" for m in (1, 5, 15)},
        **{f"{k}_psi_some_10s_pct": f"{k.upper()} PSI some avg10 %" for k in ("cpu", "memory", "io")},
    },
}
HOST = HOST_LABELS["ar"]

SQL_LABELS = {
    "en": {"calls": "Executions", "avg_ms": "Avg duration ms", "cpu_ms": "Avg CPU ms",
           "logical_reads": "Logical reads per execution"},
    "ar": {"calls": "مرات التنفيذ", "avg_ms": "متوسط الزمن ms", "cpu_ms": "متوسط CPU بالمللي ثانية",
           "logical_reads": "صفحات مقروءة منطقيًا لكل تنفيذ"},
}
SQL = SQL_LABELS["ar"]

COUNTS = "n bytes n200 b200 n2xx n304 n409 n499 n4xx_other n5xx timed_n upstream_n".split()
STATUS = ("n304", "n409", "n499", "n4xx_other", "n5xx")
TIMING = {"p50_ms": 1, "p95_ms": 20, "p99_ms": 100, "upstream_p95_ms": 20}
API_LABELS = {
    "en": {
        "n": "Requests", "rps": "Requests/sec", "bytes": "Total response bytes",
        "bytes_req": "Bytes per request", "n200": "HTTP 200 responses", "bytes_200": "Bytes per 200 response",
        "n2xx": "HTTP 2xx responses", "n304": "Not Modified 304", "n409": "Conflict 409",
        "n499": "Client closed 499", "n4xx_other": "Other 4xx", "n5xx": "Server errors 5xx",
        "timed_n": "2xx with full request timing", "p50_ms": "Request p50 ms",
        "p95_ms": "Request p95 ms", "p99_ms": "Request p99 ms",
        "upstream_n": "2xx with single upstream timing", "upstream_p95_ms": "Upstream p95 ms",
    },
    "ar": {
        "n": "الطلبات", "rps": "طلب في الثانية", "bytes": "إجمالي بايتات الردود",
        "bytes_req": "بايت لكل طلب", "n200": "ردود 200", "bytes_200": "بايت لكل رد 200",
        "n2xx": "ردود 2xx", "n304": "المحتوى لم يتغيّر 304", "n409": "تعارض 409",
        "n499": "العميل قفل الاتصال 499", "n4xx_other": "باقي 4xx", "n5xx": "أخطاء 5xx",
        "timed_n": "ردود 2xx بتوقيت كامل للطلب", "p50_ms": "p50 للطلب ms",
        "p95_ms": "p95 للطلب ms", "p99_ms": "p99 للطلب ms",
        "upstream_n": "ردود 2xx بتوقيت upstream واحد", "upstream_p95_ms": "upstream p95 ms",
    },
}
LABELS = API_LABELS["ar"]


def check(ok, reason):
    if not ok:
        raise ValueError(reason)


def number(x, count=False):
    check(type(x) in (float, int) and 0 <= x <= 10**30
          and (not count or type(x) is int), "invalid numeric metric")
    return x


def object_pairs(pairs):
    result = dict(pairs)
    check(len(result) == len(pairs), "duplicate JSON key")
    return result


def read(path):
    check(path.is_file(), "expected a regular file")
    with path.open("rb") as stream:
        data = stream.read(LIMIT + 1)
    check(len(data) <= LIMIT, "file exceeds 4 MiB")
    obj = json.loads(data, object_pairs_hook=object_pairs)
    check(isinstance(obj, dict), "expected a JSON object")
    return obj


def span(d):
    start, end = utc(d["start_utc"]), utc(d["end_utc_exclusive"])
    seconds = (end - start).total_seconds()
    check(seconds > 0 and number(d.get("seconds", seconds)) == seconds, "invalid time range")
    return start, end


def named(d, dots=False):
    check(isinstance(d, dict) and len(d) <= 128, "too many groups")
    for k in d:
        check(re.fullmatch(r"[a-z][a-z0-9_.]{0,47}" if dots else r"[a-z][a-z0-9_]{0,47}", k),
              "use public metric labels only")
    return d


def ratio(a, b):
    return a / b if a is not None and b else None


def metrics(raw, seconds):
    check(isinstance(raw, dict) and {"n", "bytes", "n200", "b200"} <= raw.keys(),
          "missing request or byte counts")
    m = {k: number(raw[k], True) for k in COUNTS if k in raw}
    n, n200 = m["n"], m["n200"]
    success = m.get("n2xx", n200)
    check(n200 <= success and success + sum(m.get(k, 0) for k in STATUS) <= n,
          "inconsistent status counts")
    check(m["bytes"] >= m["b200"] and (n or not m["bytes"]) and (n200 or not m["b200"])
          and (n != n200 or m["b200"] == m["bytes"]), "inconsistent bytes")
    m.update(rps=ratio(n, seconds), bytes_req=ratio(m["bytes"], n), bytes_200=ratio(m["b200"], n200))
    for k in ("timed_n", "upstream_n"):
        check(m.get(k, 0) <= m.get("n2xx", 0), "timed rows require 2xx count")
    prev = 0
    for k in TIMING:
        count = m.get("upstream_n" if k.startswith("upstream") else "timed_n", 0)
        x = raw.get(k)
        if x is not None:
            check(count and (number(x) >= prev or k.startswith("upstream")), "invalid percentiles")
            m[k] = prev = x
    for k in STATUS:
        if k in m and n:
            m[k + "_pct"] = m[k] * 100 / n
    return m


def snapshot(d, *, lang="en"):
    check(lang in ("en", "ar"), "unsupported language")
    en = lang == "en"
    start, end = span(d)
    secs = (end - start).total_seconds()
    out = {"start_utc": start.isoformat().replace("+00:00", "Z"),
           "end_utc_exclusive": end.isoformat().replace("+00:00", "Z"), "seconds": secs}
    notes = []
    if "api" in d:
        api = out["api"] = metrics(d["api"], secs)
        families = out["families"] = {
            k: metrics(v, secs) for k, v in named(d.get("families", {})).items()}
        grouped = sum(v["n"] for v in families.values())
        for k in COUNTS:
            if k in api:
                total = sum(v.get(k, 0) for v in families.values())
                check(total <= api[k], "family totals exceed API totals")
                if grouped == api["n"] and all(k in v for v in families.values()):
                    check(total == api[k], "family totals disagree with API totals")
        if grouped < api["n"]:
            notes.append("Route breakdown covers only a subset of total requests." if en
                         else "التقسيم حسب المسار بيغطي جزء من الطلبات بس.")
        if "log_bounds_cover" in d:
            check(isinstance(d["log_bounds_cover"], bool), "invalid log coverage")
        if d.get("log_bounds_cover") is not True:
            notes.append("Log bounds do not confirm coverage across the entire window." if en
                         else "حدود السجل مش مؤكدة للفترة كلها.")
        if "parse_errors" not in d:
            notes.append("Skipped/unparsed log line count is unavailable." if en
                         else "عدد سطور السجل غير المقروءة غير متاح.")
        elif number(d["parse_errors"], True):
            notes.append(f"Skipped {d['parse_errors']} malformed or oversized log row(s); verify coverage." if en
                         else f"اتخطينا {d['parse_errors']} سطر في ملفات السجل، راجع التغطية.")
        if not api["n"]:
            notes.append("No in-scope API requests observed in this window." if en
                         else "مفيش طلبات API في العينة.")
        elif "p95_ms" not in api:
            notes.append("Request p95 latency is unavailable; response bytes alone do not prove speed." if en
                         else "زمن p95 للطلبات مش متاح. حجم الرد لوحده ما يثبتش سرعة الاستجابة.")
        for field, n in [("p95_ms", 20), ("p99_ms", 100), ("upstream_p95_ms", 20)]:
            key = "upstream_n" if field.startswith("upstream") else "timed_n"
            if field in api and api[key] < n:
                notes.append(f"{field} is based on fewer than {n} timed samples; treat as directional." if en
                             else f"{field} محسوب على أقل من {n} قياس، النتيجة استرشادية.")
        for k, label in [("timed_n", "request" if en else "الطلب"), ("upstream_n", "upstream")]:
            if api.get("n2xx", 0) > api.get(k, 0):
                notes.append(f"{label.capitalize()} timing available for {api.get(k, 0)} of {api['n2xx']} HTTP 2xx responses." if en
                             else f"توقيت {label} متاح لـ {api.get(k, 0)} من {api['n2xx']} رد 2xx.")
    else:
        check("families" not in d, "families require API totals")
    if "host" in d:
        host = out["host"] = {}
        for k, x in named(d["host"]).items():
            check(k in HOST, "unknown host metric")
            if x is not None:
                check(number(x) <= 100 or not k.endswith("_pct"), "invalid percentage")
            host[k] = x
        if "samples" in d:
            out["samples"] = number(d["samples"], True)
            check(out["samples"] > 0, "invalid sample count")
    if "sql" in d:
        out["sql"] = {}
        for name, row in named(d["sql"], True).items():
            check(isinstance(row, dict) and row.get("coverage", "aligned") == "aligned"
                  and row.get("sample_status", "observed") == "observed", "invalid SQL evidence")
            q = {k: number(row[k], k == "calls") for k in SQL}
            check(q["calls"] > 0, "empty SQL sample")
            out["sql"][name] = q
    if "incidents" in d:
        out["incidents"] = {k: number(v, True) for k, v in named(d["incidents"]).items()}
        if out["incidents"].get("server_500") and out.get("api", {}).get("n5xx") == 0:
            notes.append("Application logged server_500 incidents while the edge saw zero 5xx; check log scope and error handling." if en
                         else "التطبيق سجّل أحداث 500 رغم إن البوابة ما سجّلتش 5xx. راجع نطاق السجلين ومعالجة الأخطاء.")
    check(any(out.get(k) for k in ("api", "host", "sql", "incidents")), "empty snapshot")
    if out.get("host") and all(v is None for v in out["host"].values()):
        notes.append("All host resource readings are unavailable." if en
                     else "كل قياسات السيرفر غير متاحة.")
    return out, notes


def change(x, y):
    if x is None or y is None or x == 0:
        return None
    return 100 * (y - x) / x


def compare(left, right=None, *, lang="en"):
    check(lang in ("en", "ar"), "unsupported language")
    en = lang == "en"
    host_map = HOST_LABELS[lang]
    sql_map = SQL_LABELS[lang]
    a, notes = snapshot(left, lang=lang)
    pair = right is not None
    b = {}
    flags = []
    before_prefix = "Before — " if en else "قبل — "
    after_prefix = "After — " if en else "بعد — "
    observations = [before_prefix + n if pair else n for n in notes]
    if pair:
        b, notes = snapshot(right, lang=lang)
        check(span(a)[1] <= span(b)[0], "windows overlap or are reversed")
        observations.extend(after_prefix + n for n in notes)
        if abs(a["seconds"] - b["seconds"]) > min(a["seconds"], b["seconds"]) * .01:
            observations.append("Windows differ in duration; compare rates rather than raw counts." if en
                                else "الفترتين مختلفتين في المدة. قارن المعدلات بدل الأعداد.")
        for layer in ("api", "host", "sql", "incidents"):
            if bool(a.get(layer)) != bool(b.get(layer)):
                observations.append(f"{layer} telemetry is available for only one window." if en
                                    else f"بيانات {layer} متاحة لفترة واحدة بس.")
        if a.get("samples") != b.get("samples"):
            observations.append("Host sample counts differ or are missing." if en
                                else "عدد عينات السيرفر مختلف أو ناقص.")
    else:
        observations.append("Single baseline snapshot; supply a second window to measure change." if en
                            else "دي قراءة واحدة. نحتاج فترة تانية عشان نحكم على التغيير.")
    if "api" in a and "api" in b and a["api"]["n"] and b["api"]["n"]:
        if abs(change(a["api"]["rps"], b["api"]["rps"])) >= 10:
            observations.append("Request rate changed by 10% or more; account for traffic load." if en
                                else "معدل الطلبات اتغير 10% أو أكتر. راجع تأثير الضغط على النتيجة.")
        routes = a["families"].keys() | b["families"].keys()
        def share(d, k):
            return d["families"].get(k, {}).get("n", 0) / d["api"]["n"]
        if any(round(abs(share(a, k) - share(b, k)), 10) >= .05 for k in routes):
            observations.append("At least one route's traffic share shifted by 5 percentage points or more." if en
                                else "نصيب مسار واحد على الأقل اتغير 5 نقط مئوية أو أكتر. راجع توزيع الطلبات.")
        for k in [None, *sorted(a["families"].keys() & b["families"].keys())]:
            left_m, right_m = ((d["api"] if k is None else d["families"][k]) for d in (a, b))
            label = k or "API"
            fields = ([("p95_ms", "p95"), ("p99_ms", "p99"), ("bytes_200", "200 body size")] if en
                      else [("p95_ms", "p95"), ("p99_ms", "p99"), ("bytes_200", "حجم رد 200")])
            for field, title in fields:
                count = "n200" if field == "bytes_200" else "timed_n"
                floor = TIMING.get(field, 20)
                v, w = left_m.get(field), right_m.get(field)
                if (min(left_m.get(count, 0), right_m.get(count, 0)) >= floor
                        and None not in (v, w) and w > v and w * 10 >= v * 11):
                    if en:
                        unit = " bytes." if count == "n200" else " ms."
                        flags.append(f"{label} — {title} rose from {fmt(v)} to {fmt(w)}{unit}")
                    else:
                        unit = " بايت." if count == "n200" else " ms."
                        flags.append(f"{label} — {title} زاد من {fmt(v)} إلى {fmt(w)}{unit}")
            if (left_m.get("n5xx_pct") is not None and right_m.get("n5xx_pct") is not None
                    and right_m["n5xx_pct"] > left_m["n5xx_pct"]):
                if en:
                    flags.append(f"{label} — 5xx rate rose from {fmt(left_m['n5xx_pct'])}% to {fmt(right_m['n5xx_pct'])}%.")
                else:
                    flags.append(f"{label} — نسبة 5xx زادت من {fmt(left_m['n5xx_pct'])}% إلى {fmt(right_m['n5xx_pct'])}%.")
    if pair:
        for k in sorted(a.get("sql", {}).keys() & b.get("sql", {}).keys()):
            old, new = a["sql"][k], b["sql"][k]
            if min(old["calls"], new["calls"]) < 20:
                observations.append(f"{k} — fewer than 20 SQL executions in at least one window." if en
                                    else f"{k} — عدد مرات التنفيذ أقل من 20 في عينة على الأقل.")
            for field in ("avg_ms", "cpu_ms", "logical_reads"):
                if new[field] > old[field] and new[field] * 10 >= old[field] * 11:
                    if en:
                        flags.append(f"{k} — {sql_map[field]} rose from {fmt(old[field])} to {fmt(new[field])}.")
                    else:
                        flags.append(f"{k} — {sql_map[field]} زاد من {fmt(old[field])} إلى {fmt(new[field])}.")
        for k in ("cpu_busy_pct", "iowait_pct", "cpu_steal_pct", "memory_used_pct",
                  "disk_used_pct", "disk_inodes_used_pct", "io_psi_some_10s_pct",
                  "memory_psi_some_10s_pct", "cpu_psi_some_10s_pct"):
            before, after = a.get("host", {}).get(k), b.get("host", {}).get(k)
            if None not in (before, after) and after - before >= 5:
                if en:
                    flags.append(f"{host_map[k]} — increased by {fmt(after - before)} pp.")
                else:
                    flags.append(f"{host_map[k]} — زيادة {fmt(after - before)} نقطة مئوية.")
    result = {"before": a, "after": b if pair else None, "warnings": observations, "signals": flags}
    if pair:
        matched = (a.get("families", {}).keys() & b.get("families", {}).keys()) - {"other"}
        rows = [(a["families"][k], b["families"][k]) for k in sorted(matched)
                if a["families"][k]["n200"] and b["families"][k]["n200"]]
        if rows:
            ref = sum(x["bytes_200"] * y["n200"] for x, y in rows)
            value = sum(y["b200"] for x, y in rows)
            result["matched_200"] = {"after_n": sum(y["n200"] for x, y in rows),
                                     "projected_before_bytes": ref, "after_bytes": value,
                                     "change_pct": change(ref, value)}
    return result


def fmt(value, sign=False):
    if value is None:
        return "—"
    prefix = "+" if sign and value > 0 else ""
    if 0 < abs(value) < .001:
        return prefix + f"{value:.2g}"
    return prefix + f"{value:,.3f}".rstrip("0").rstrip(".")


def markdown(report, *, lang="en"):
    check(lang in ("en", "ar"), "unsupported language")
    en = lang == "en"
    host_map = HOST_LABELS[lang]
    sql_map = SQL_LABELS[lang]
    api_map = API_LABELS[lang]
    a, b = report["before"], report["after"] or {}
    pair = bool(b)
    lines = ["# API & Server Performance Comparison" if en else "# مراجعة أداء الـAPI والسيرفر", ""]
    def add(text=""):
        lines.append(text)

    if en:
        periods = (("Before" if pair else "Sample", a), ("After", b))
        for name, item in periods:
            if item:
                add(f"- **{name}:** `[{item['start_utc']}, {item['end_utc_exclusive']})` ({fmt(item['seconds'])} s)")
        sections = (("Signals to review", "signals"), ("Comparison caveats", "warnings"))
    else:
        periods = (("قبل" if pair else "العينة", a), ("بعد", b))
        for name, item in periods:
            if item:
                add(f"- **{name}** من `{item['start_utc']}` لحد قبل `{item['end_utc_exclusive']}`"
                    + f" ({fmt(item['seconds'])} ثانية).")
        sections = (("إشارات محتاجة مراجعة", "signals"), ("حدود المقارنة", "warnings"))

    for title, group in sections:
        if report[group]:
            add(f"\n## {title}\n")
            lines.extend("- " + x for x in report[group])

    def table(title, x, y, labels):
        add(f"\n## {title}\n")
        if pair:
            add("| Metric | Before | After | Change |" if en else "| المؤشر | قبل | بعد | التغيّر |")
            add("|---|---:|---:|---:|")
        else:
            add("| Metric | Value |" if en else "| المؤشر | القياس |")
            add("|---|---:|")
        for key, label in labels.items():
            if key not in x and key not in y and key not in TIMING:
                continue
            v, w = x.get(key), y.get(key)
            delta = "—"
            if None not in (v, w):
                if key.endswith("_pct"):
                    delta = fmt(w - v, True) + (" pp" if en else " نقطة")
                elif v:
                    delta = fmt(change(v, w), True) + "%"
            label_row = f"| {label} | {fmt(v)} |"
            add(label_row + (f" {fmt(w)} | {delta} |" if pair else ""))

    if a.get("api") or b.get("api"):
        labels = {}
        for k, v in api_map.items():
            labels[k] = v
            if k in STATUS:
                labels[k + "_pct"] = (f"{v} share %" if en else f"نسبة {v} من كل الطلبات %")
        table("Edge API Traffic" if en else "طلبات الـAPI عند بوابة الدخول",
              a.get("api", {}), b.get("api", {}), labels)
        add("\nTimings cover HTTP 2xx only. `—` means unavailable or zero baseline (no relative %)." if en
            else "\nالتوقيت لردود 2xx بس. الرمز — معناه إن القياس أو نسبة التغيّر مش متاحة. لما القيمة القديمة صفر مابنحسبش نسبة تغيّر.")
        xs, ys = a.get("families", {}), b.get("families", {})
        if xs or ys:
            add("\n## Route Breakdown\n" if en else "\n## تفاصيل المسارات\n")
            if en:
                add("| Route | Window | Requests | 200 | Bytes/200 | Timed | p95 ms | p99 ms | 409 | 499 | 5xx |")
            else:
                add("| المسار | الفترة | الطلبات | 200 | بايت لكل 200 | عينة الزمن | p95 ms | p99 ms | 409 | 499 | 5xx |")
            add("|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|")
            w_before = ("Before" if pair else "Sample") if en else ("قبل" if pair else "العينة")
            w_after = "After" if en else "بعد"
            for key in sorted(xs.keys() | ys.keys()):
                for when, groups in ((w_before, xs), (w_after, ys)):
                    if key in groups:
                        row = groups[key]
                        values = [fmt(row.get(k)) for k in ("n", "n200", "bytes_200", "timed_n", "p95_ms",
                                                           "p99_ms", "n409", "n499", "n5xx")]
                        add(f"| `{key}` | {when} | " + " | ".join(values) + " |")
            add("\nA missing row means the route did not appear in that window's sample." if en
                else "\nغياب صف لفترة معناه إن المسار مش موجود في العينة المتاحة.")
        add("\nTreat p95 with <20 samples or p99 with <100 samples as directional; verify coverage either way." if en
            else "\nلو عدد القياسات أقل من 20 لـ p95 أو 100 لـ p99 اعتبر الرقم استرشادي. راجع التغطية حتى لو العينة أكبر.")
        if "matched_200" in report:
            mx = report["matched_200"]
            if en:
                pct = fmt(mx["change_pct"], True) + "%" if mx["change_pct"] is not None else "unavailable"
                add("\n### Mix-Adjusted 200 Body Size\n")
                add(f"Matched {fmt(mx['after_n'])} of {fmt(b['api']['n200'])} after-window 200 responses. "
                    + f"Projected before bytes: {fmt(mx['projected_before_bytes'])}; "
                    + f"actual after bytes: {fmt(mx['after_bytes'])} ({pct}).")
                add("\nComputed across shared named routes only; within-route payload variants can still differ.")
            else:
                pct = fmt(mx["change_pct"], True) + "%" if mx["change_pct"] is not None else "غير متاح"
                add("\n### مقارنة بنفس توزيع المسارات\n")
                add(f"استخدمنا {fmt(mx['after_n'])} من {fmt(b['api']['n200'])} رد 200 بعد التغيير. "
                    + f"بمتوسطات كل مسار قبل التغيير كنا نتوقع {fmt(mx['projected_before_bytes'])} بايت. "
                    + f"الحجم الفعلي {fmt(mx['after_bytes'])} بايت. التغيّر {pct}.")
                add("\nالحساب للمسارات المشتركة المسمّاة بس. محتوى الردود داخل المسار ممكن يختلف.")
    ia, ib = a.get("incidents", {}), b.get("incidents", {})
    if ia or ib:
        table("Application Incidents" if en else "أحداث التطبيق", ia, ib, {k: k for k in sorted(ia.keys() | ib.keys())})
        add("\nApplication-level events; counts may differ from gateway HTTP status codes." if en
            else "\nدي أحداث داخل التطبيق. عددها ممكن يختلف عن عدد ردود HTTP عند البوابة.")
    if a.get("host") or b.get("host"):
        table("Host Resources" if en else "موارد السيرفر", a.get("host", {}), b.get("host", {}), host_map)
        if "samples" in a or "samples" in b:
            table("Host Sampling Coverage" if en else "تغطية السيرفر", a, b,
                  {"samples": "Sample count" if en else "عدد العينات"})
    elif a.get("api") or b.get("api"):
        add("\nHost resource telemetry is unavailable." if en else "\nبيانات موارد السيرفر مش متاحة.")
    qa, qb = a.get("sql", {}), b.get("sql", {})
    for k in sorted(qa.keys() | qb.keys()):
        table(f"SQL Query — `{k}`" if en else f"استعلام SQL — `{k}`", qa.get(k, {}), qb.get(k, {}), sql_map)
    if not (qa or qb) and (a.get("api") or b.get("api")):
        add("\nNo SQL telemetry matched this window." if en else "\nمفيش قياسات SQL مرتبطة بالفترة.")
    add("\nThese figures describe the observed sample; root-cause attribution requires code and runtime review." if en
        else "\nالأرقام دي بتوصف العيّنة. تحديد السبب محتاج مراجعة مسار الطلب والكود وظروف التشغيل.")
    return "\n".join(lines)


def load_windows(args):
    check(len(args.files) in (1, 2), "expected one or two files")
    left = read(args.files[0])
    if "before" in left or "after" in left:
        check(len(args.files) == 1, "ambiguous input")
        for key in ("file_errors", "unmatched_api_lines"):
            check(number(left.get(key, 0), True) == 0, "incomplete archived capture")
        windows = [left["before"], left["after"]]
    else:
        windows = [left] + [read(p) for p in args.files[1:]]
    check(all(isinstance(w, dict) for w in windows), "invalid snapshot")
    for layer in ("host", "sql"):
        paths = [getattr(args, layer + "_" + period) for period in ("before", "after")]
        if not any(paths):
            continue
        check(sum(map(bool, paths)) == len(windows) and paths[0], "supply matching sidecars")
        for path, win in zip(paths, windows):
            extra = read(path)
            check(span(extra) == span(win) and layer not in win, "conflicting data or time span")
            win[layer] = extra[layer]
            if layer == "host" and "samples" in extra:
                win["samples"] = extra["samples"]
    return windows


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    parser = SafeParser(prog="compare_windows.py", description=__doc__,
                        formatter_class=argparse.RawDescriptionHelpFormatter, allow_abbrev=False)
    parser.add_argument("files", type=Path, nargs="+", metavar="SNAPSHOT")
    for layer in ("host", "sql"):
        for when in ("before", "after"):
            parser.add_argument("--" + layer + "-" + when, type=Path, metavar="SNAPSHOT")
    parser.add_argument("--format", choices=("md", "json"), default="md")
    parser.add_argument("--lang", choices=("en", "ar"), default="en")
    args = parser.parse_args()
    try:
        report = compare(*load_windows(args), lang=args.lang)
        print(json.dumps(report, ensure_ascii=False, allow_nan=False, indent=2)
              if args.format == "json" else markdown(report, lang=args.lang))
    except (KeyError, TypeError, ValueError, OSError, OverflowError, RecursionError):
        parser.error("")


if __name__ == "__main__":
    main()
