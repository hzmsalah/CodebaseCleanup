"""Offline RTL presentation of a review brief, for mobile screens and A4 printing."""
from html import escape


def _text(value):
    return escape(str(value), quote=True)


def _refs(ids):
    return '<bdi class="refs" dir="ltr">' + ' · '.join(map(_text, ids)) + '</bdi>'


def _overview(brief):
    metrics = [("إجمالي البنود", brief["total"]), *brief["counts"].items()]
    cards = ''.join(f'<div><b>{_text(count)}</b>{_text(title)}</div>' for title, count in metrics)
    changes = []
    if brief["transitions"]:
        transitions = " · ".join(brief["transitions"][:3])
        more = " … والباقي في السجل" if len(brief["transitions"]) > 3 else ""
        changes.append(f'<p><strong>تغيّر تصنيف البنود السابقة</strong> {_text(transitions)}{more}</p>')
    for key, label in (("newly_fixed", "اتأكد إصلاحها"), ("reopened", "رجعت بعد الإصلاح"),
                       ("new_ids", "ظهرت لأول مرة")):
        if brief[key]:
            ids = brief[key]
            more = " … والباقي في السجل" if len(ids) > 8 else ""
            changes.append(f'<p><strong>{label} ({len(ids)})</strong> {_refs(ids[:8])}{more}</p>')
    return f"""
    <header>
      <div class="meta"><strong>ملخّص المراجعة</strong><bdi dir="ltr">{_text(brief["created"][:10])}</bdi></div>
      <h1><bdi>{_text(brief["project"])}</bdi> · الحلول والتغييرات المتوقعة</h1>
      <div class="scope">{_text(brief["scope"])}</div>
    </header>
    <div class="metrics">{cards}</div>
    <div class="changes">{''.join(changes)}</div>"""


def _proposal(index, item):
    fields = (("problem", "المشكلة"), ("solution", "الحل المقترح"),
              ("expected", "لو اتنفّذ"), ("guard", "نتأكد إزاي؟"))
    lines = ''.join(
        f'<div class="line {key}"><strong>{label}</strong><span>{_text(item[key])}</span></div>'
        for key, label in fields
    )
    return f"""
    <article>
      <div class="lead">
        <h3><bdi dir="ltr">{index:02d}</bdi>{_text(item["title"])}</h3>
        {_refs(item["ids"])}
      </div>
      {lines}
    </article>"""


def _priorities(brief):
    if not brief["plan"]:
        return '<p class="notice">مفيش حلول مقترحة في الملخّص ده. راجع حالة كل بند في التقرير التفصيلي.</p>'
    blocks = []
    for first in range(0, len(brief["plan"]), 4):
        heading = "أولويات التغيير" if not first else "باقي الأولويات"
        caption = "التغييرات دي متوقعة لو نفّذنا الحلول المقترحة."
        blocks.append(f'<section><div class="heading"><h2>{heading}</h2><p>{caption}</p></div>')
        for index, item in enumerate(brief["plan"][first:first + 4], first + 1):
            blocks.append(_proposal(index, item))
        blocks.append('</section>')
    return ''.join(blocks)


def _verification(brief):
    result = []
    if brief["unlisted"]:
        result.append(f'<p class="notice">بنود مفتوحة تانية في التقرير التفصيلي &nbsp; <b>{_text(brief["unlisted"])}</b></p>')
    sections = [("web", "مراجعة الويب وSQL · W3Schools"),
                ("android", "تحسين كود Android وملفات DEX"),
                ("documentation", "توثيق المشروع")]
    if any(brief.get(key) for key, _ in sections):
        result.append('<div class="coverage">')
        for key, title in sections:
            if brief.get(key):
                result.append(f'<section class="docs"><h2>{title}</h2>')
                result.extend(f'<p class="check">{_text(note)}</p>' for note in brief[key])
                result.append('</section>')
        result.append('</div>')
    if brief["verify"]:
        result.append('<aside><h2>أهم البنود اللي محتاجة تحقّق</h2>')
        for row in brief["verify"]:
            result.append(f'<div class="check"><strong>{_text(row["title"])}</strong> '
                          f'{_refs([row["id"]])}<p>{_text(row["check"])}</p></div>')
        result.append('</aside>')
    return ''.join(result)


def render_html(brief: dict) -> str:
    """Render plain report strings without scripts, resources or active links."""
    source = ""
    if brief.get("baseline"):
        source = f'<div>التقرير السابق &nbsp; <bdi dir="ltr">{_text(brief["baseline"])}</bdi></div>'
    return f"""<!doctype html>
<html lang="ar" dir="rtl">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'">
<title>ملخّص المراجعة | {_text(brief["project"])}</title>
<style>{_CSS}</style>
</head>
<body>
<main>
{_overview(brief)}
{_priorities(brief)}
{_verification(brief)}
<footer><div>حالة الاختبار تخص النسخة المراجعة. النشر محتاج تأكيد مستقل.</div><div>النسخة المراجَعة &nbsp; <bdi dir="ltr">{_text(brief["revision"])}</bdi></div>{source}</footer>
</main>
</body>
</html>
"""


_CSS = """
@page {size:A4; margin:9mm 10mm}
* {box-sizing:border-box}
body {margin:0;background:#f2f5f2;color:#183d35;font:15px/1.67 'Noto Sans Arabic',Tahoma,Arial,sans-serif;
      overflow-wrap:anywhere;-webkit-print-color-adjust:exact;print-color-adjust:exact}
main {margin:auto;max-width:975px;padding:26px}
p,h1,h2,h3 {margin:0}
header {padding:16px 23px 20px;border-radius:15px;background:#103f34;color:white}
.meta,.heading,.lead {display:flex;gap:7px 18px;align-items:center;justify-content:space-between;flex-wrap:wrap}
.meta {color:#cde4d8;font-size:.91em}
.meta strong {color:#ffdb7b}
h1 {font-size:1.92em;line-height:1.4;margin:.2em 0 .1em}
.scope {color:#eff7f1}
.metrics {display:grid;grid-template-columns:repeat(6,minmax(0,1fr));gap:6px;margin:10px 0 0}
.metrics div {padding:.75em .15em;background:white;border:1px solid #d9e6df;
              border-radius:10px;text-align:center;font-weight:600;font-size:.9em}
.metrics div:first-child {background:#e1eee8;border-color:#c4decf}
.metrics b {display:block;font:700 1.85em/1.35 Arial,sans-serif}
.metrics div:nth-child(2) b {color:#a54329}
.metrics div:nth-child(3) b {color:#8c5d12}
.metrics div:nth-child(4) b {color:#08744f}
.metrics div:nth-child(5) b {color:#684591}
.metrics div:nth-child(6) b {color:#536374}
.changes p {margin-top:.45em;font-size:.92em}
.changes strong,.check strong {margin-inline-end:.5em}
.heading {margin:1.2em 0 .5em;break-after:avoid}
h2 {font-size:1.28em}
.heading p {color:#49635d;font-size:.93em}
article {background:white;padding:1em 1.18em;border:1px solid #cddfd5;border-radius:13px;
         margin:0 0 12px;break-inside:avoid}
.lead {padding-bottom:.45em;margin-bottom:.45em;border-bottom:1px solid #deebe4;break-after:avoid}
h3 {font-size:1.1em;line-height:1.65}
h3 bdi {display:inline-block;padding:.1em .45em;border-radius:.45em;
        margin-inline:0 .65em;margin-left:.65em;margin-right:0;
        background:#14624e;color:white;font:700 .88em/1.55 Arial,sans-serif}
.refs {font:500 .8em/1.6 'DejaVu Sans Mono',monospace;color:#526c63}
.line {display:grid;grid-template-columns:7.35em minmax(0,1fr);gap:.4em;padding:.26em .46em}
.line strong {color:#43665d}
.expected {background:#eaf5ed;color:#0a4c39;border-radius:5px}
.expected strong {color:#076044}
.coverage,.docs,aside {break-inside:avoid}
.docs {margin-top:1em;padding:.7em 1.1em .9em;background:white;border:1px solid #cddfd5;border-radius:12px}
.docs h2 {break-after:avoid;color:#0d5640;padding-bottom:.28em;border-bottom:1px solid #d7e6df;font-size:1.16em}
.docs .check + .check {padding-top:.36em;border-top:1px solid #f0f3f1}
aside,.notice {margin-top:.85em;padding:.92em 1.24em;border-radius:10px;border-inline-start:4px solid #d69b29;background:#fff6df}
aside h2 {color:#725013;font-size:1.12em;break-after:avoid}
.check {margin-top:.44em;break-inside:avoid}
.check p {color:#42564e}
footer {margin-top:1.1em;padding-top:.68em;color:#526b64;border-top:1px solid #cadcd3;font-size:.82em;break-inside:avoid}
@media screen and (max-width:740px) {
    main {padding:12px}
    header {padding:14px 16px}
    h1 {font-size:1.35em}
    .metrics {grid-template-columns:repeat(3,minmax(0,1fr))}
    article {padding:12px}
    .line {grid-template-columns:1fr;gap:.05em;padding:.4em}
    .lead {gap:.16em}
    .line strong {font-size:.92em}
    .heading {gap:2px}
}
@media screen and (max-width:395px) {
    .metrics {grid-template-columns:repeat(2,minmax(0,1fr))}
}
@media print {
    body {background:white;font-size:13.8px;line-height:1.56}
    main {padding:0;max-width:none}
    header {padding:10px 16px 12px}
    h1 {font-size:1.68em;line-height:1.26;margin:.1em 0 .18em}
    .metrics {margin-top:7px}
    .metrics div {padding:.45em 0}
    .heading {margin:.78em 0 .4em}
    section + section:not(.docs) {break-before:page}
    section + section .heading {margin-top:0}
    article {padding:11px 12px;margin-bottom:11px}
    .lead {padding-bottom:.28em;margin-bottom:.3em}
    .line {padding:.24em .42em}
    aside,.notice {padding:.7em 1em}
    .check {margin-top:.35em}
    footer {margin-top:.75em}
}
"""
