"""Synthetic fixtures only. Run python3 -B -m unittest discover -s tests."""
import gzip
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import api_window as window

START = "2026-12-17T00:00:00Z"
END = "2026-12-17T00:01:00Z"
SECRET = "sensitive-928461"
FIELDS = set("""n bytes n200 b200 n2xx n304 n409 n499 n4xx_other n5xx timed_n
                p50_ms p95_ms p99_ms upstream_n upstream_p95_ms""".split())


def record(**changes):
    return json.dumps(dict({"time_iso8601": START, "request_method": "GET",
                            "uri": "/api/items", "status": "200",
                            "body_bytes_sent": 5}, **changes)) + "\n"


class TestWindow(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.log = self.root / SECRET

    def run_cli(self, *args, start=START, end=END, error=False):
        result = subprocess.run(
            [sys.executable, "-B", window.__file__, "--start", start, "--end", end, *args],
            capture_output=True, text=True, timeout=10,
        )
        self.assertNotIn(SECRET, result.stdout + result.stderr)
        self.assertNotIn(str(self.root), result.stdout + result.stderr)
        self.assertEqual(result.returncode, 2 if error else 0, result.stderr)
        if error:
            self.assertEqual(result.stdout, "")
            self.assertNotIn("Traceback", result.stderr)
            return
        self.assertEqual(result.stderr, "")
        result = json.loads(result.stdout)
        self.assertEqual(set(result), {"api", "families", "start_utc", "end_utc_exclusive",
                                       "log_bounds_cover", "parse_errors", "seconds"})
        for fields in [result["api"], *result["families"].values()]:
            self.assertEqual(set(fields), FIELDS)
        return result

    def test_rotations_utc_boundaries_and_no_timing(self):
        previous = self.root / "access.1.gz"
        line = (f'192.0.2.1 - {SECRET} [17/Dec/2026:02:00:00 +0200] '
                f'"POST /API/orders/{SECRET}/pay/?token={SECRET} HTTP/2.0" '
                f'200 17 "-" "{SECRET}"\n')
        previous.write_bytes(gzip.compress(line.encode()))
        self.log.write_text(record(time_iso8601=END)
                            + record(time_iso8601="2026-12-16T23:59:59.999Z")
                            + record(uri="/assets/other") + record(uri="/api/v1"))
        data = self.run_cli(self.log, previous, start="2026-12-17T02:00:00+02:00")
        self.assertEqual((data["start_utc"], data["end_utc_exclusive"]), (START, END))
        self.assertEqual(data["seconds"], 60)
        self.assertTrue(data["log_bounds_cover"])
        self.assertEqual(data["parse_errors"], 0)
        self.assertEqual(set(data["families"]), {"checkout", "other"})
        self.assertEqual(data["families"]["checkout"]["bytes"], 17)
        self.assertEqual(data["api"]["n"], 2)
        self.assertEqual(data["api"]["timed_n"], 0)
        self.assertEqual(data["api"]["upstream_n"], 0)
        for field in ("p50_ms", "p95_ms", "p99_ms", "upstream_p95_ms"):
            self.assertIsNone(data["api"][field])

    def test_percentiles_and_status_partition(self):
        samples = [record(request_time=str(ms / 1000), upstream_response_time="0.1, 0.2")
                   for ms in range(99, 0, -1)]
        samples.append(record(status=204, request_time=0, upstream_response_time=0.015))
        samples.append(record(status=201, request_time="-", upstream_response_time="0.033"))
        for code in (301, 304, 409, 499, 400, 404, 500, 502):
            samples.append(record(status=code, request_time=12, upstream_response_time=13))
        self.log.write_text("".join(samples))
        data = self.run_cli(self.log)
        self.assertFalse(data["log_bounds_cover"])
        self.assertEqual(data["families"]["catalog"], data["api"])
        self.assertEqual(data["api"], dict(n=109, bytes=545, n200=99, b200=495, n2xx=101,
                                           n304=1, n409=1, n499=1, n4xx_other=2, n5xx=2,
                                           timed_n=100, p50_ms=49, p95_ms=94, p99_ms=98,
                                           upstream_n=2, upstream_p95_ms=33))

    def test_custom_route_privacy_and_exact_segments(self):
        config = self.root / "routes.json"
        config.write_text(json.dumps({"read": ["GET /api/docs/{id}", "GET /api/list"],
                                      "create": "POST /api/docs/{id}"}))
        self.log.write_text(record(uri=f"/api/docs/{SECRET}?name={SECRET}", user=SECRET)
                            + record(uri="/api/list") + record(uri="/api/docs/")
                            + record(uri="/api/docs/a/b") + record(uri="/api/items")
                            + record(request_method="POST", uri="/api/docs/1")
                            + record(uri="/api2/docs/1"))
        report = self.run_cli("--routes", config, self.log)
        self.assertEqual({k: v["n"] for k, v in report["families"].items()},
                         {"read": 2, "create": 1, "other": 3})

    def test_custom_map_for_other_api_roots_excludes_unrelated_traffic(self):
        config = self.root / "routes.json"
        config.write_text(json.dumps({"featured": "GET /v1/items/featured",
                                      "catalog": ["GET /v1/items/{id}", "GET /v2/items/{id}"],
                                      "query": "POST /graphql"}))
        self.log.write_text(record(uri="/v1/items/featured") + record(uri=f"/V1/items/{SECRET}/")
                            + record(uri=f"/v2/items/{SECRET}#anchor")
                            + record(request_method="POST", uri=f"/graphql?query={SECRET}")
                            + record(uri="/v1/items/") + record(uri="/v1/assets/logo.png")
                            + record(uri="/v2/items/a/b") + record(uri="/graphql")
                            + record(uri="/api/items") + record(uri="bad/v1/items/1"))
        result = self.run_cli("--routes", config, self.log)
        self.assertEqual(result["api"]["n"], 4)
        self.assertEqual({k: v["n"] for k, v in result["families"].items()},
                         {"featured": 1, "catalog": 2, "query": 1})

    def test_mixed_map_counts_unknown_api_traffic(self):
        config = self.root / "routes.json"
        config.write_text('{"catalog":["GET /api/items", "GET /v1/items"]}')
        self.log.write_text(record() + record(uri="/api/other") + record(uri="/v1/items")
                            + record(uri="/v1/other"))
        result = self.run_cli("--routes", config, self.log)
        self.assertEqual(result["families"]["catalog"]["n"], 2)
        self.assertEqual(result["families"]["other"]["n"], 1)

    def test_invalid_map_fails_without_exposing_input(self):
        self.log.write_text(record())
        config = self.root / "routes.json"
        for pattern in ["GET /", "GET /{id}", "GET /v1/../jobs", "POST //host/path", "GET /v1/*",
                        "GET /v1//path", "GET /items?token=" + SECRET, "POST https://host/job"]:
            with self.subTest(pattern=pattern):
                config.write_text(json.dumps({"read": pattern}))
                self.run_cli("--routes", config, self.log, error=True)
        for invalid in ['{}', '{"a":"GET /v1/items","a":"GET /v2/items"}']:
            config.write_text(invalid)
            self.run_cli("--routes", config, self.log, error=True)

    def test_bad_rows_oversize_and_empty(self):
        self.log.write_text("")
        empty = self.run_cli(self.log)
        self.assertFalse(empty["log_bounds_cover"])
        self.assertEqual(empty["families"], {})
        self.log.write_text(SECRET + "\n" + record(status="NaN") + record(body_bytes_sent=-1)
                            + record(uri=SECRET * 10000) + record(time_iso8601=START[:-1])
                            + record(uri="/", time_iso8601=END) + record().strip())
        data = self.run_cli(self.log)
        self.assertTrue(data["log_bounds_cover"])
        self.assertEqual(data["parse_errors"], 5)
        self.assertEqual(data["api"]["n"], 1)

    def test_errors_never_echo_data(self):
        self.run_cli(self.log, error=True)
        self.log.write_text(record())
        self.run_cli(self.log, start=START[:-1], error=True)
        self.run_cli(self.log, end=START, error=True)
        self.run_cli(self.log, self.log, error=True)
        self.run_cli(self.log, "--" + SECRET, error=True)
        config = self.root / "routes.json"
        config.write_text(json.dumps({"name": "GET /api/.*" + SECRET}))
        self.run_cli("--routes", config, self.log, error=True)
        self.log.write_bytes(gzip.compress(record().encode())[:-4])
        self.run_cli(self.log, error=True)

    def test_limits_do_not_produce_partial_report(self):
        self.log.write_bytes(gzip.compress(record(request_time=0.1).encode() * 20))
        for limit, cap in [("MAX_TIMED", 19), ("MAX_BYTES", self.log.stat().st_size + 1)]:
            with self.subTest(limit=limit), patch.object(window, limit, cap):
                with self.assertRaises(ValueError):
                    window.aggregate([self.log], window.utc(START), window.utc(END), [])


if __name__ == "__main__":
    unittest.main()
