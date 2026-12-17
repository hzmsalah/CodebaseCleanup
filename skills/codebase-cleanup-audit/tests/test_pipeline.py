"""Integration checks with synthetic records passing through both scripts."""
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"


class PipelineTest(unittest.TestCase):
    def test_two_distinct_windows_and_app_events(self):
        with tempfile.TemporaryDirectory() as directory:
            work = Path(directory)
            log = work / "nginx.jsonl"
            t = datetime(2025, 1, 1, tzinfo=timezone.utc)
            edges = [(t + timedelta(minutes=i)).isoformat() for i in range(3)]
            def line(stamp, cost, status=200):
                return json.dumps({"time_iso8601": stamp, "status": status,
                                   "uri": "/api/sessions/not-a-real-id/complete?value=fixture_redact",
                                   "request_method": "POST", "request_time": cost,
                                   "body_bytes_sent": 123, "upstream_response_time": "0.010"})
            log.write_text("\n".join([line(edges[0], 0.3)] * 30 + [line(edges[1], 0.45)] * 30 +
                                     [line(edges[1], 8, 499), line(edges[2], 10, 503)]))
            paths = []
            for i in range(2):
                res = subprocess.check_output([sys.executable, "-B", SCRIPTS / "api_window.py",
                                               "--start", edges[i], "--end", edges[i+1], log],
                                              encoding="utf-8")
                self.assertNotIn("fixture_redact", res)
                self.assertNotIn("not-a-real-id", res)
                window = json.loads(res)
                self.assertTrue(window["log_bounds_cover"])
                window["incidents"] = {"server_500": i}
                paths.append(work / f"w{i}.json")
                paths[-1].write_text(json.dumps(window))
            report = json.loads(subprocess.check_output(
                [sys.executable, "-B", SCRIPTS / "compare_windows.py", *paths, "--format", "json"],
                encoding="utf-8"))
            self.assertEqual(report["before"]["api"]["p95_ms"], 300)
            self.assertEqual(report["after"]["api"]["p95_ms"], 450)
            self.assertEqual(report["after"]["api"]["n499"], 1)
            self.assertEqual(report["after"]["api"]["n5xx"], 0)
            self.assertTrue(any("checkout" in msg and "p95" in msg for msg in report["signals"]))
            self.assertTrue(any("500" in msg and "5xx" in msg for msg in report["warnings"]))
            self.assertEqual(report["matched_200"]["after_n"], 30)
            self.assertEqual(report["matched_200"]["change_pct"], 0)


if __name__ == "__main__":
    unittest.main()
