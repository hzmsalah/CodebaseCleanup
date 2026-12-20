#!/usr/bin/env python3
"""Aggregate local nginx combined or JSONL files over [start, end) in UTC.

Use non-overlapping rotations. Bounds check only the earliest and latest valid
record, including non-API traffic. No deduplication or continuity check.
Required JSON fields: time_iso8601, request_method, uri, status, body_bytes_sent.
Optional request_time and upstream_response_time are nginx seconds. Only valid
single durations on 2xx responses enter the respective nearest-rank estimates.
parse_errors counts skipped malformed/oversize rows in all supplied logs.

--routes FILE replaces the defaults with an ordered JSON map, for example
{"items": ["GET /v1/items", "GET /v1/items/{id}"], "query": "POST /graphql"}.
By default count /api/ requests. Outside that prefix only explicit matches count.
A map with no /api/ patterns excludes unrelated /api/ requests as well.
Use public symbolic labels only. First match wins. A placeholder matches one
nonempty segment. Ignore case, one trailing slash, query and fragment.

Limits: 128 regular log files, 1 GiB total on disk and after decompression,
64 KiB per row including newline, 64 KiB route config, 128 templates. A run
with more than 1,000,000 timed 2xx rows fails without publishing partial data.
"""
import argparse
from contextlib import nullcontext
from datetime import datetime, timezone
import gzip
import json
from pathlib import Path
import re
import stat
import sys
import zlib

MAX_BYTES = 1 << 30
MAX_ROW = 1 << 16
MAX_TIMED = 1_000_000
DEFAULTS = {
    "catalog": ["GET /api/items", "GET /api/items/{id}"],
    "checkout": "POST /api/orders/{id}/pay",
}
COMBINED = re.compile(
    r'^[^\[]+\[([^\]]+)\] "(\S+) (\S+) HTTP/[0-9.]+" ([0-9]{3}) ([0-9]+|-)(?:\s|$)'
)
ISO = re.compile(
    r"[0-9]{4}-[0-9]{2}-[0-9]{2}[T ][0-9]{2}:[0-9]{2}"
    r"(?::[0-9]{2}(\.[0-9]{1,6})?)?(?:Z|[+-](?:[01][0-9]|2[0-3]):[0-5][0-9])"
)


def utc(value):
    match = ISO.fullmatch(value)
    if not match:
        raise ValueError
    if match[1]:  # Python 3.10 requires three or six fractional digits.
        value = value.replace(match[1], match[1].ljust(7, "0"))
    return datetime.fromisoformat(value.replace("Z", "+00:00")).astimezone(timezone.utc)


def unique_labels(pairs):
    definitions = dict(pairs)
    if len(definitions) != len(pairs):
        raise ValueError
    return definitions


def routes(config):
    definitions = DEFAULTS
    if config:
        if not config.is_file():
            raise ValueError
        with config.open("rb") as stream:
            raw = stream.read(65537)
        if len(raw) > 65536:
            raise ValueError
        definitions = json.loads(raw, object_pairs_hook=unique_labels)
    if not isinstance(definitions, dict) or not definitions:
        raise ValueError
    rules = []
    for name, values in definitions.items():
        if name == "other" or not re.fullmatch("[a-z][a-z0-9_]{0,47}", name):
            raise ValueError
        values = [values] if isinstance(values, str) else values
        if not isinstance(values, list) or not values:
            raise ValueError
        for template in values:
            if not isinstance(template, str) or len(template) > 512 or len(rules) >= 128:
                raise ValueError
            method, path = template.lower().split(" ")
            if not re.fullmatch("[a-z]+", method) or not path.startswith("/") or path == "/":
                raise ValueError
            parts = []
            for part in path.removesuffix("/").split("/")[1:]:
                if parts and re.fullmatch(r"\{[a-z][a-z0-9_]*\}", part):
                    parts.append(None)
                elif re.fullmatch("[a-z0-9_-][a-z0-9_.-]*", part):
                    parts.append(part)
                else:
                    raise ValueError
            rules.append((name, method, parts))
    return rules


def family(rules, method, path):
    parts = path.removesuffix("/").split("/")[1:]
    for name, verb, pattern in rules:
        if method == verb and len(parts) == len(pattern) and all(
            actual and (expected is None or actual == expected)
            for actual, expected in zip(parts, pattern)
        ):
            return name
    return "other"


def millis(seconds):
    value = str(seconds)
    if re.fullmatch(r"[0-9]{1,10}(?:\.[0-9]{1,9})?", value):
        return round(float(value) * 1000, 6)
    return None


def parse(row):
    if row.lstrip().startswith(b"{"):
        data = json.loads(row)
        when = utc(data["time_iso8601"])
        method, uri = data["request_method"], data["uri"]
        status, size = str(data["status"]), str(data["body_bytes_sent"])
        request = millis(data.get("request_time"))
        upstream = millis(data.get("upstream_response_time"))
    else:
        match = COMBINED.match(row.decode("utf-8", "replace"))
        if not match:
            raise ValueError
        date, method, uri, status, size = match.groups()
        when = datetime.strptime(date, "%d/%b/%Y:%H:%M:%S %z").astimezone(timezone.utc)
        size = "0" if size == "-" else size
        request = upstream = None
    if not (re.fullmatch("[A-Za-z-]+", method) and isinstance(uri, str) and uri
            and re.fullmatch("[1-5][0-9]{2}", status) and re.fullmatch("[0-9]{1,20}", size)):
        raise ValueError
    path = uri.partition("?")[0].partition("#")[0].lower()
    return when, method.lower(), path, int(status), int(size), request, upstream


class Metrics:
    def __init__(self):
        self.counts = dict.fromkeys(
            "n bytes n200 b200 n2xx n304 n409 n499 n4xx_other n5xx".split(), 0
        )
        self.requests = []
        self.upstreams = []

    def add(self, status, size, request, upstream):
        c = self.counts
        c["n"] += 1
        c["bytes"] += size
        if 200 <= status < 300:
            c["n2xx"] += 1
            if status == 200:
                c["n200"] += 1
                c["b200"] += size
            if request is not None:
                self.requests.append(request)
            if upstream is not None:
                self.upstreams.append(upstream)
        elif status in (304, 409, 499):
            c[f"n{status}"] += 1
        elif status >= 500:
            c["n5xx"] += 1
        elif status >= 400:
            c["n4xx_other"] += 1

    def report(self):
        def percentile(values, p):
            return values[(len(values) * p - 1) // 100] if values else None

        self.requests.sort()
        self.upstreams.sort()
        return dict(self.counts, timed_n=len(self.requests),
                    p50_ms=percentile(self.requests, 50),
                    p95_ms=percentile(self.requests, 95),
                    p99_ms=percentile(self.requests, 99),
                    upstream_n=len(self.upstreams),
                    upstream_p95_ms=percentile(self.upstreams, 95))


def rows(files):
    if not 1 <= len(files) <= 128:
        raise ValueError
    disk = expanded = 0
    seen = set()
    for path in files:
        info = path.stat()
        key = (info.st_dev, info.st_ino)
        disk += info.st_size
        if not stat.S_ISREG(info.st_mode) or key in seen or disk > MAX_BYTES:
            raise ValueError
        seen.add(key)
        with path.open("rb") as raw:
            compressed = raw.peek(2).startswith(b"\x1f\x8b") or path.suffix == ".gz"
            with gzip.GzipFile(fileobj=raw) if compressed else nullcontext(raw) as stream:
                skipping = False
                while chunk := stream.readline(MAX_ROW + 1):
                    expanded += len(chunk)
                    if expanded > MAX_BYTES:
                        raise ValueError
                    if not skipping:
                        yield chunk if len(chunk) <= MAX_ROW else b""
                    skipping = not chunk.endswith(b"\n")


def aggregate(files, start, end, rules):
    if start >= end:
        raise ValueError
    total = Metrics()
    groups = {}
    first = last = None
    errors = timed = 0
    # Root literals restrict custom maps to selected namespaces. Never expose
    # a request path as a label, even for routes without a named match.
    roots = {pattern[0] for _, _, pattern in rules}
    if not roots:
        roots.add("api")
    for row in rows(files):
        try:
            when, method, path, status, size, request, upstream = parse(row)
        except (KeyError, ValueError, TypeError, OverflowError, RecursionError):
            errors += 1
            continue
        first = when if first is None else min(first, when)
        last = when if last is None else max(last, when)
        if not start <= when < end or not path.startswith("/") or path.split("/", 2)[1] not in roots:
            continue
        name = family(rules, method, path)
        if name == "other" and not path.startswith("/api/"):
            continue
        if 200 <= status < 300 and (request is not None or upstream is not None):
            timed += 1
            if timed > MAX_TIMED:
                raise ValueError
        if name not in groups:
            groups[name] = Metrics()
        total.add(status, size, request, upstream)
        groups[name].add(status, size, request, upstream)
    return {
        "start_utc": start.isoformat().replace("+00:00", "Z"),
        "end_utc_exclusive": end.isoformat().replace("+00:00", "Z"),
        "seconds": (end - start).total_seconds(),
        "log_bounds_cover": first is not None and first <= start and last >= end,
        "parse_errors": errors,
        "api": total.report(),
        "families": {name: metric.report() for name, metric in groups.items()},
    }


class SafeParser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(2, "Invalid arguments, inputs or limits. See --help.\n")


def main():
    parser = SafeParser(prog="api_window.py", description=__doc__,
                        formatter_class=argparse.RawDescriptionHelpFormatter,
                        allow_abbrev=False)
    parser.add_argument("--start", required=True, help="ISO 8601 with offset or Z")
    parser.add_argument("--end", required=True, help="Exclusive ISO 8601 with offset or Z")
    parser.add_argument("--routes", type=Path, metavar="FILE")
    parser.add_argument("files", type=Path, nargs="+")
    args = parser.parse_args()
    try:
        result = aggregate(args.files, utc(args.start), utc(args.end), routes(args.routes))
    except (OSError, EOFError, zlib.error, ValueError, OverflowError, RecursionError):
        parser.error("")
    print(json.dumps(result, sort_keys=True, allow_nan=False))


if __name__ == "__main__":
    main()
