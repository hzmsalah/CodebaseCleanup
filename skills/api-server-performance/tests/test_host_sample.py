"""CLI checks with synthetic procfs counters and filesystem statistics."""
import io
import json
import sys
import unittest
from contextlib import redirect_stderr, redirect_stdout
from datetime import datetime
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import host_sample


CPU = [
    "cpu 100 10 50 400 8 3 6 7 50 5\n",
    "cpu 120 11 62 450 16 4 10 11 57 6\n",
    "cpu 130 12 72 520 18 5 14 13 63 7\n",
]
DISK = SimpleNamespace(f_blocks=2560, f_bfree=1024, f_bavail=512, f_frsize=2**20,
                       f_files=500, f_ffree=100, f_favail=100)


class HostSampleTests(unittest.TestCase):
    def sample(self, sources, counters=CPU, disk=DISK):
        readings = iter(counters)

        def read(name):
            return next(readings) if name == "stat" else sources.get(name, "")

        output = io.StringIO()
        with (patch("host_sample.read_proc", side_effect=read),
              patch("host_sample.os.statvfs", side_effect=[disk, disk], create=True) as statvfs,
              patch("host_sample.time.sleep") as sleep,
              redirect_stdout(output)):
            host_sample.main(["--samples", "2", "--interval", "0.1", "--path", "/example"])
        self.assertEqual(sleep.call_count, 2)
        self.assertEqual(str(statvfs.call_args.args[0]), "/example")
        self.assertNotIn("/example", output.getvalue())
        result = json.loads(output.getvalue())
        self.assertEqual(set(result), {"start_utc", "end_utc_exclusive", "samples", "host"})
        self.assertEqual(result["samples"], 2)
        for key in ("start_utc", "end_utc_exclusive"):
            self.assertTrue(result[key].endswith("Z"))
            datetime.fromisoformat(result[key][:-1])
        return result["host"]

    def test_means_ignore_guest_counters_and_reserved_blocks(self):
        host = self.sample({
            "meminfo": "MemTotal: 4194304 kB\nMemAvailable: 1048576 kB\n"
                       "SwapTotal: 1048576 kB\nSwapFree: 262144 kB\n",
            "loadavg": "1.2 2.2 3.2 4/100 98765\n",
            "pressure/cpu": "some avg10=2.5 avg60=5.0 avg300=0.0 total=1000\n",
            "pressure/io": "some avg10=3.5 avg60=0.0 avg300=0.0 total=1000\n",
        })
        self.assertEqual(host, {
            "cpu_busy_pct": 32, "iowait_pct": 5, "cpu_steal_pct": 3,
            "memory_total_gib": 4, "memory_available_gib": 1, "memory_used_pct": 75,
            "swap_total_gib": 1, "swap_used_gib": 0.75, "swap_used_pct": 75,
            "load_1m": 1.2, "load_5m": 2.2, "load_15m": 3.2,
            "disk_used_pct": 75, "disk_free_gib": 0.5, "disk_inodes_used_pct": 80,
            "cpu_psi_some_10s_pct": 2.5, "memory_psi_some_10s_pct": None,
            "io_psi_some_10s_pct": 3.5,
        })

    def test_bad_interval_invalidates_cpu_means_only(self):
        partial_reset = CPU[2].replace("520 18", "520 1")
        for last in (CPU[0], partial_reset, CPU[1], "cpu 1 bad 2\n", ""):
            with self.subTest(last=last):
                host = self.sample({}, [CPU[0], CPU[1], last])
                for key in ("cpu_busy_pct", "iowait_pct", "cpu_steal_pct"):
                    self.assertIsNone(host[key])
                self.assertEqual(host["disk_used_pct"], 75)

    def test_invalid_sources_and_disabled_swap(self):
        host = self.sample({
            "meminfo": "MemTotal: bad kB\nSwapTotal: 0 kB\nSwapFree: 0 kB\n",
            "loadavg": "nan inf -1 4/100 98765\n",
            "pressure/memory": "some avg10=101 avg60=8.0 avg300=0.0 total=23\n",
            "pressure/io": "full avg10=4.0 avg60=8.0 avg300=0.0 total=23\n",
        }, disk=PermissionError("private path"))
        self.assertEqual(host["swap_used_gib"], 0)
        for key in ("memory_used_pct", "swap_used_pct", "disk_free_gib", "disk_used_pct",
                    "disk_inodes_used_pct", "load_1m", "load_5m", "load_15m",
                    "memory_psi_some_10s_pct", "io_psi_some_10s_pct"):
            self.assertIsNone(host[key], key)
        json.dumps(host, allow_nan=False)

    def test_zero_capacity_is_unknown_but_a_full_disk_is_measurable(self):
        disk = SimpleNamespace(f_blocks=0, f_bfree=0, f_bavail=0, f_frsize=4096,
                               f_files=0, f_ffree=0, f_favail=0)
        unknown = self.sample({}, disk=disk)
        for key in ("disk_used_pct", "disk_free_gib", "disk_inodes_used_pct"):
            self.assertIsNone(unknown[key], key)
        disk.f_blocks = disk.f_files = 10
        full = self.sample({}, disk=disk)
        self.assertEqual(full["disk_used_pct"], 100)
        self.assertEqual(full["disk_free_gib"], 0)
        self.assertEqual(full["disk_inodes_used_pct"], 100)

    def test_cli_rejects_invalid_or_excessive_sampling(self):
        for args in (["--interval", "0.09"], ["--interval", "61"], ["--interval", "nan"],
                     ["--samples", "0"], ["--samples", "301"],
                     ["--samples", "16", "--interval", "60"]):
            with (self.subTest(args=args), redirect_stderr(io.StringIO()),
                  patch("host_sample.time.sleep", side_effect=AssertionError)):
                with self.assertRaises(SystemExit) as error:
                    host_sample.main(args)
                self.assertEqual(error.exception.code, 2)
