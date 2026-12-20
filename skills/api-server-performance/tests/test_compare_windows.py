"""Offline comparisons of synthetic aggregate measurements."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SKILL = Path(__file__).resolve().parents[1]
EXAMPLES = [SKILL.parent.parent / "examples" / name for name in ("before.json", "after.json")]
sys.path.insert(0, str(SKILL / "scripts"))
import compare_windows as windows

BEFORE = dict(start_utc="2025-01-01T00:00:00Z", end_utc_exclusive="2025-01-01T00:05:00Z")
AFTER = dict(start_utc=BEFORE["end_utc_exclusive"], end_utc_exclusive="2025-01-01T00:10:00Z")
HOST = {"cpu_busy_pct": 42, "swap_used_pct": None}
SQL = {"session_lookup": dict(calls=12, avg_ms=3.5, cpu_ms=2, logical_reads=16)}
PRIVATE = "private-7719"


def requests(n, size=100, **extra):
    return dict(n=n, bytes=n * size, n200=n, b200=n * size, **extra)


class TestComparison(unittest.TestCase):
    def test_empty_window_and_unobserved_metrics(self):
        result = windows.compare(dict(BEFORE, api=requests(0), host=HOST))
        self.assertIsNone(result["after"])
        self.assertTrue(result["warnings"])
        self.assertFalse(result["signals"])
        api = result["before"]["api"]
        self.assertEqual(api["rps"], 0)
        self.assertIsNone(api["bytes_req"])
        self.assertIsNone(api["bytes_200"])
        self.assertIsNone(api.get("p95_ms"))
        self.assertIsNone(result["before"]["host"]["swap_used_pct"])

    def test_missing_5xx_is_distinct_from_zero(self):
        left = dict(BEFORE, api=requests(100))
        right = dict(AFTER, api=dict(requests(99), n=100, n5xx=1))
        result = windows.compare(left, right)
        self.assertIsNone(result["before"]["api"].get("n5xx_pct"))
        self.assertEqual(result["after"]["api"]["n5xx_pct"], 1)
        self.assertFalse(result["signals"])
        left["api"]["n5xx"] = 0
        self.assertTrue(any("5xx" in s for s in windows.compare(left, right)["signals"]))

    def test_timing_thresholds_require_enough_timed_rows_in_both_windows(self):
        def timed(bounds, count, p95, p99):
            return dict(bounds, api=requests(200, n2xx=200, timed_n=count, p95_ms=p95, p99_ms=p99))

        for n in (19, 20, 99, 100):
            for before, after in ((n, 200), (200, n)):
                with self.subTest(before=before, after=after):
                    result = windows.compare(timed(BEFORE, before, 100, 200), timed(AFTER, after, 110, 220))
                    signals = " ".join(result["signals"])
                    self.assertEqual("p95" in signals, n >= 20)
                    self.assertEqual("p99" in signals, n >= 100)

    def test_host_and_sql_signals_without_api_traffic(self):
        left = dict(BEFORE, host=HOST, sql=SQL)
        right = dict(AFTER, host=dict(cpu_busy_pct=46.9),
                     sql={"session_lookup": dict(SQL["session_lookup"], logical_reads=17)})
        self.assertFalse(windows.compare(left, right)["signals"])
        right["host"]["cpu_busy_pct"] = 47
        right["sql"]["session_lookup"]["logical_reads"] = 18
        report = windows.compare(left, right)
        self.assertEqual(len(report["signals"]), 2)
        self.assertTrue(any("session_lookup" in s for s in report["signals"]))

    def test_mix_adjustment_uses_after_counts_and_only_shared_named_routes(self):
        def grouped(bounds, **families):
            totals = {k: sum(row[k] for row in families.values()) for k in ("n", "n200", "bytes", "b200")}
            return dict(bounds, api=totals, families=families)

        left = grouped(BEFORE, sessions=requests(80), checkout=requests(20, 1000),
                       other=requests(30, 5), removed=requests(5))
        right = grouped(AFTER, sessions=requests(20, 80), checkout=requests(80, 800),
                        other=requests(30, 15), added=requests(5))
        result = windows.compare(left, right)
        self.assertGreater(result["after"]["api"]["bytes_200"], result["before"]["api"]["bytes_200"])
        self.assertEqual(result["matched_200"], dict(after_n=100, projected_before_bytes=82000,
                                                     after_bytes=65600, change_pct=-20))

    def test_invalid_windows_and_measurements(self):
        base = dict(BEFORE, api=requests(10))
        for changes in (
            dict(seconds=299), dict(start_utc=BEFORE["start_utc"][:-1]),
            dict(end_utc_exclusive=BEFORE["start_utc"]), dict(api=requests(-1)),
            dict(api=requests(True)), dict(api=requests(10, n5xx=1)),
            dict(api=dict(requests(10), b200=999)), dict(families={"checkout": requests(11)}),
            dict(api=requests(10, n2xx=10, timed_n=11)),
            dict(api=requests(10, n2xx=10, timed_n=10, p50_ms=50, p95_ms=40)),
            dict(host={"cpu_busy_pct": 101}), dict(host={"disk_free_gib": float("nan")}),
            dict(sql={"session_lookup": dict(SQL["session_lookup"], coverage="partial")}),
        ):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                windows.snapshot(dict(base, **changes))
        with self.assertRaises(ValueError):
            windows.compare(dict(AFTER, host=HOST), dict(BEFORE, host=HOST))

    @unittest.skipUnless(all(p.is_file() for p in EXAMPLES), "standalone skill without bundled examples")
    def test_bundled_examples_expose_checkout_regression(self):
        report = windows.compare(*map(windows.read, EXAMPLES))
        for metric in ("bytes_req", "p95_ms"):
            self.assertLess(report["after"]["api"][metric], report["before"]["api"][metric])
        for signal in ("p95", "5xx"):
            self.assertTrue(any("checkout" in s and signal in s for s in report["signals"]))


class TestCommandLine(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.left = dict(BEFORE, api=requests(100))
        self.right = dict(AFTER, api=requests(100, 75))

    def fixture(self, name, data):
        path = self.root / (PRIVATE + name + ".json")
        path.write_text(json.dumps(data), encoding="utf-8")
        return path

    def cli(self, *args, error=False):
        run = subprocess.run([sys.executable, "-B", windows.__file__, *args],
                             capture_output=True, encoding="utf-8", timeout=10)
        self.assertNotIn(PRIVATE, run.stdout + run.stderr)
        self.assertNotIn(str(self.root), run.stdout + run.stderr)
        self.assertNotIn("Traceback", run.stderr)
        self.assertEqual(run.returncode, 2 if error else 0, run.stderr)
        if error:
            self.assertEqual(run.stdout, "")
            self.assertTrue(run.stderr)
            return
        self.assertEqual(run.stderr, "")
        return run.stdout

    def test_single_pair_and_combined(self):
        left, right = self.fixture("left", self.left), self.fixture("right", self.right)
        combined = self.fixture("both", dict(before=self.left, after=self.right))
        self.assertTrue(self.cli(left).strip())
        self.assertIsNone(json.loads(self.cli(left, "--format", "json"))["after"])
        pair = json.loads(self.cli(left, right, "--format", "json"))
        self.assertEqual(pair["after"]["api"]["bytes_req"], 75)
        self.assertEqual(pair, json.loads(self.cli(combined, "--format", "json")))

    def test_sidecars_require_matching_spans_and_no_conflicts(self):
        left, right = self.fixture("left", self.left), self.fixture("right", self.right)
        offset = dict(start_utc="2025-01-01T02:00:00+02:00", end_utc_exclusive="2025-01-01T02:05:00+02:00")
        host = ("--host-before", self.fixture("h1", dict(offset, host=HOST, samples=30)),
                "--host-after", self.fixture("h2", dict(AFTER, host=HOST)))
        sql = ("--sql-before", self.fixture("s1", dict(BEFORE, sql=SQL)),
               "--sql-after", self.fixture("s2", dict(AFTER, sql=SQL)))
        pair = json.loads(self.cli(left, right, *host, *sql, "--format", "json"))
        self.assertEqual(pair["before"]["host"], HOST)
        self.assertEqual(pair["before"]["samples"], 30)
        self.assertEqual(pair["after"]["sql"], SQL)
        self.cli(left, right, *host[:2], error=True)
        self.cli(left, right, *sql[:3], sql[1], error=True)
        self.cli(self.fixture("conflict", dict(self.left, host=HOST)), right, *host, error=True)

    def test_errors_are_generic_and_do_not_echo_input(self):
        left = self.fixture("left", self.left)
        self.cli(left, left, error=True)
        self.cli(left, "--" + PRIVATE, error=True)
        self.cli(self.fixture("bad", dict(BEFORE, incidents={PRIVATE: 1})), error=True)
        self.cli(self.fixture("bad", dict(BEFORE, api=requests(10, n5xx=PRIVATE))), error=True)
        # A permissive parser would silently keep the second value and accept the window.
        left.write_text('{"start_utc":"' + PRIVATE + '",' + json.dumps(self.left)[1:], encoding="utf-8")
        self.cli(left, error=True)

    def test_bilingual_markdown_en_and_ar(self):
        left, right = self.fixture("left", self.left), self.fixture("right", self.right)
        md_en = self.cli(left, right, "--lang", "en")
        self.assertIn("# API & Server Performance Comparison", md_en)
        self.assertIn("| Metric | Before | After | Change |", md_en)
        md_ar = self.cli(left, right, "--lang", "ar")
        self.assertIn("# مراجعة أداء الـAPI والسيرفر", md_ar)
        self.assertIn("| المؤشر | قبل | بعد | التغيّر |", md_ar)


if __name__ == "__main__":
    unittest.main()
