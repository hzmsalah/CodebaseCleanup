#!/usr/bin/env python3
"""Import one offline android analyze JSON result. Never open the reported artifact."""
import argparse
import json
from pathlib import Path
import re
import sys

METRICS = ("optimization", "shrinking", "obfuscation")
SOURCES_BY_LANG = {
    "ar": {"r8": "بيانات R8 المطابقة", "mapping": "تقدير من mapping.txt",
           "heuristic": "تقدير من DEX", "unknown": "قياس غير متاح"},
    "en": {"r8": "Matched R8 statistics", "mapping": "Estimate from mapping.txt",
           "heuristic": "DEX heuristic estimate", "unknown": "Measurement unavailable"},
}
SOURCES = SOURCES_BY_LANG["ar"]
VERSION = re.compile(r"[0-9]{1,5}\.[0-9]{1,5}\.[0-9]{1,5}(?:-(?:alpha|beta|rc|dev)[0-9]{0,4})?")


def _patched(version):
    # The actual R8 dependency can be upgraded independently of AGP.
    if not version or "-" in version:
        return False
    major, minor, patch = map(int, version.split("."))
    floors = {(8, 10): 33, (8, 11): 23, (8, 12): 19, (8, 13): 4, (9, 0): 1}
    return patch >= floors.get((major, minor), 0) and (major, minor) >= (8, 10)


def validate_vitals(data: dict) -> dict:
    keys = {"kind", "artifact", "agp", "r8", "dex_bytes", "source", *METRICS}
    if not isinstance(data, dict) or set(data) != keys:
        raise ValueError("Invalid Android vitals fields")
    if data["kind"] not in ("app", "game") or data["artifact"] not in ("aab", "apk"):
        raise ValueError("Expected app or game and AAB or APK")
    for key in ("agp", "r8"):
        value = data[key]
        if value is not None and not (isinstance(value, str) and VERSION.fullmatch(value)):
            raise ValueError("Invalid Android tool version")
    if type(data["dex_bytes"]) is not int or not 0 < data["dex_bytes"] < 2**63:
        raise ValueError("Invalid uncompressed DEX size")
    source = data["source"]
    if not isinstance(source, str) or source not in SOURCES:
        raise ValueError("Invalid Android evidence source")
    if data["artifact"] == "apk" and source in ("r8", "mapping"):
        raise ValueError("Standalone APKs only support heuristic estimates")
    if source == "r8" and not _patched(data["r8"]):
        raise ValueError("R8 version not eligible for optimization statistics")
    for key in METRICS:
        value = data[key]
        expected = source == "r8" or (source != "unknown" and key == "obfuscation")
        if expected != (value is not None) or (
                expected and (type(value) not in (int, float) or not 0 <= value <= 1)):
            raise ValueError(f"Missing, invalid or unsupported {key} ratio")
    return data


def _unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("Duplicate key in Android analysis")
    return obj


def read_vitals(path: Path, kind: str = "app") -> dict:
    """Require a single result to avoid silently comparing different artifacts."""
    try:
        if path.is_symlink() or not path.is_file() or path.stat().st_size > 8 * 1024 * 1024:
            raise ValueError("Expected a local Android analysis JSON up to 8 MiB")
        doc = json.loads(path.read_text(encoding="utf-8-sig"), object_pairs_hook=_unique)
        results = doc["results"]
        if not isinstance(results, list) or len(results) != 1:
            raise ValueError("Expected exactly one Android artifact")
        item = results[0]
        artifact = Path(item["artifactPath"]).suffix.lower().lstrip(".")
        key = {"aab": "bundleAnalysisResult", "apk": "apkAnalysisResult"}[artifact]
        analysis = item["optimization"][key]
        size = analysis["uncompressedDexSizeBytes"]
        if isinstance(size, str) and re.fullmatch("[0-9]{1,19}", size):
            size = int(size)
        meta = analysis.get("r8Json", {})
        stats = meta.get("stats", {})
        data = dict(kind=kind, artifact=artifact, dex_bytes=size, agp=analysis.get("agpVersion"),
                    r8=meta.get("version"), source="unknown", **dict.fromkeys(METRICS))
        validate_vitals(data)
        marker = analysis.get("r8DexMarkerMetadata", {})
        if (artifact == "aab" and _patched(data["r8"]) and marker.get("r8Enabled", True) is True
                and meta.get("r8DexChecksumStatus") == "EXACT_MATCH"
                and all(stats.get(k + "Ratio") is not None for k in METRICS)):
            data.update(source="r8", **{k: stats[k + "Ratio"] for k in METRICS})
        elif artifact == "aab" and analysis.get("mappingObfuscationRatio") is not None:
            data.update(source="mapping", obfuscation=analysis["mappingObfuscationRatio"])
        elif analysis.get("dexHeuristicObfuscationRatio") is not None:
            data.update(source="heuristic", obfuscation=analysis["dexHeuristicObfuscationRatio"])
        return validate_vitals(data)
    except (OSError, TypeError, KeyError, AttributeError, RecursionError) as exc:
        raise ValueError("Invalid Android analysis file or unsupported format") from exc


def validate_target(target):
    if target is not None and (type(target) is not int or not 0 <= target < 100):
        raise ValueError("Android target must be a whole percentage in 0–99")
    return target


def _percent(value, target, *, lang="ar"):
    if value is None:
        return "unavailable" if lang == "en" else "غير متاح"
    for cutoff in (0.25,) if target is None else (0.25, target / 100):
        if value != cutoff and round(value * 100, 2) == cutoff * 100:
            if lang == "en":
                return ("below " if value < cutoff else "above ") + f"{cutoff:.0%}"
            return ("أقل من " if value < cutoff else "أعلى من ") + f"{cutoff:.0%}"
    return f"{value:.2%}"


def describe_vitals(data: dict, *, target=None, lang: str = "ar") -> list[str]:
    if lang not in ("ar", "en"):
        raise ValueError("Unsupported language")
    validate_target(target)
    d = validate_vitals(data)
    size = d["dex_bytes"]
    floor = 50 if d["kind"] == "game" else 10
    scores = [d[key] for key in METRICS]
    measured = d["source"] == "r8"
    en = lang == "en"
    if en:
        if size < floor * 10**6:
            status = "DEX size is below the threshold; recommendations are advisory."
        elif size < floor * 2**20:
            status = "DEX size is near the MB/MiB boundary; verify classification in Play Console."
        elif measured:
            status = "All ratios meet or exceed the 25% floor." if min(scores) >= 0.25 else "At least one ratio is below the 25% floor."
        else:
            status = "DEX size is in range; evaluating all three ratios requires valid R8 statistics."
        optimized, shrunk, obfuscated = (_percent(value, target, lang="en") for value in scores)
        lines = [
            f"Local {d['artifact'].upper()} analysis · AGP {d['agp'] or 'unknown'} · "
            f"R8 {d['r8'] or 'unknown'} · uncompressed DEX {size:,} bytes ({size / 2**20:.2f} MiB).",
            f"{SOURCES_BY_LANG['en'][d['source']]} — optimization {optimized}, "
            f"shrinking {shrunk}, obfuscation {obfuscated}.",
            f"Android vitals floor is 25% per ratio at {floor} MB or more. {status}",
        ]
        if target is not None:
            goal = "undetermined" if not measured else ("met" if min(scores) > target / 100 else "not met")
            lines.append(f"Project target (> {target}% on each ratio): {goal}.")
        return lines

    if size < floor * 10**6:
        status = "الحجم أقل من الحد، والتوصيات استرشادية."
    elif size < floor * 2**20:
        status = "الحجم قريب من الحد. راجع تصنيف Play Console بسبب فرق MB وMiB."
    elif measured:
        status = "كل النسب عند الحد أو أعلى." if min(scores) >= 0.25 else "فيه نسبة أقل من الحد."
    else:
        status = "الحجم داخل النطاق. تقييم النسب التلاتة محتاج بيانات R8 صالحة."
    optimized, shrunk, obfuscated = (_percent(value, target, lang="ar") for value in scores)
    lines = [
        f"تحليل محلي لملف {d['artifact'].upper()} · AGP {d['agp'] or 'غير معروف'} · "
        f"R8 {d['r8'] or 'غير معروف'} · حجم DEX قبل الضغط {size:,} بايت ({size / 2**20:.2f} MiB).",
        f"{SOURCES_BY_LANG['ar'][d['source']]} — التحسين {optimized}، "
        f"تقليص الكود {shrunk}، إخفاء الأسماء {obfuscated}.",
        f"حد Android vitals هو 25% لكل نسبة عند {floor} MB أو أكتر. {status}",
    ]
    if target is not None:
        goal = "غير محسوم" if not measured else ("اتحقق" if min(scores) > target / 100 else "ما اتحققش")
        lines.append(f"هدف المشروع إن كل نسبة تعدّي {target}%. الهدف {goal}.")
    return lines


def compare_vitals(items: list[dict], *, target=None, lang: str = "ar") -> list[str]:
    if lang not in ("ar", "en"):
        raise ValueError("Unsupported language")
    validate_target(target)
    if not isinstance(items, list) or len(items) > 2:
        raise ValueError("Use one current Android analysis and optionally one prior analysis")
    items = [validate_vitals(item) for item in items]
    if len(items) == 2 and (items[0]["kind"] != items[1]["kind"] or items[0]["artifact"] != items[1]["artifact"]):
        raise ValueError("Compare Android analyses with the same artifact type and category")
    if not items:
        if target is not None:
            raise ValueError("An Android target requires an analysis")
        return []
    current = items[-1]
    lines = describe_vitals(current, target=target, lang=lang)
    if len(items) == 2:
        previous = items[0]
        en = lang == "en"
        lines.append(("Previous analysis — " if en else "التحليل السابق — ")
                     + describe_vitals(previous, lang=lang)[1])
        metric_labels = (("optimization", "optimization"), ("shrinking", "shrinking"),
                         ("obfuscation", "obfuscation")) if en else (
                         ("optimization", "التحسين"), ("shrinking", "تقليص الكود"),
                         ("obfuscation", "إخفاء الأسماء"))
        changes = []
        for key, title in metric_labels:
            a, b = previous[key], current[key]
            if a is None or b is None or previous["source"] != current["source"]:
                continue
            if en:
                changes.append(f"{title} {a:.2%} -> {b:.2%} ({(b - a) * 100:+.2f} pp)")
            else:
                changes.append(f"{title} من {a:.2%} إلى {b:.2%} ({(b - a) * 100:+.2f} نقطة)")
        if changes:
            sep = ", " if en else "، "
            prefix = "Change vs previous — " if en else "مقارنة بالتحليل السابق — "
            lines.append(prefix + sep.join(changes) + ".")
        else:
            lines.append("Ratios are not directly comparable due to different sources or missing measurements." if en
                         else "فرق النسب غير قابل للمقارنة بسبب اختلاف طريقة القياس أو نقص البيانات.")
        if previous["dex_bytes"] and current["dex_bytes"]:
            if en:
                lines.append(f'Uncompressed DEX bytes: {previous["dex_bytes"]:,} -> {current["dex_bytes"]:,}.')
            else:
                lines.append(f'حجم DEX قبل الضغط من {previous["dex_bytes"]:,} إلى {current["dex_bytes"]:,} بايت.')
    return lines


def main(argv=None):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("current", type=Path, help="Current offline android analyze JSON file")
    parser.add_argument("--before", type=Path, help="Optional previous android analyze JSON file")
    parser.add_argument("--kind", choices=("app", "game"), default="app", help="Artifact category (default: app)")
    parser.add_argument("--target", type=int, metavar="PERCENT",
                        help="Optional project target each matched R8 ratio must exceed (0–99)")
    parser.add_argument("--lang", choices=("en", "ar"), default="en", help="Output language (default: en)")
    parser.add_argument("--format", choices=("md", "json"), default="md", help="Output format (default: md)")
    args = parser.parse_args(argv)
    try:
        items = [read_vitals(p, args.kind) for p in (args.before, args.current) if p]
        lines = compare_vitals(items, target=args.target, lang=args.lang)
        if args.format == "json":
            payload = {"android": items, "android_target": args.target, "summary": lines}
            print(json.dumps(payload, ensure_ascii=False, allow_nan=False, indent=2))
        else:
            heading = "# Android Vitals & DEX Optimization" if args.lang == "en" else "# تحسين كود Android وملفات DEX"
            print(heading + "\n\n" + "\n".join("- " + line for line in lines))
    except (OSError, ValueError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
