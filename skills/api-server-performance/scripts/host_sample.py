"""Read a bounded window of aggregate Linux statistics into one JSON object.

Each metric averages N interval readings. A missing or invalid reading makes
that metric null for the window. CPU busy excludes idle, iowait and steal.
Memory use is based on MemAvailable. Disk space and inode use follow df
(reserved capacity is excluded). Load and PSI use kernel rolling averages
that may include time before the window.

Inside a container, /proc may reflect the host even when cgroup limits apply.
Disk statistics describe the local filesystem visible at --path. Compare
windows from the same scope, mount and sampling configuration.
"""

import argparse
import json
import os
import time
from datetime import datetime, timezone
from statistics import mean


def read_proc(name):
    try:
        with open("/proc/" + name, encoding="ascii") as source:
            return source.readline() if name == "stat" else source.read()
    except (OSError, UnicodeError):
        return ""


def counter(text):
    if len(text) <= 20 and text.isdecimal():
        return int(text)
    return None


def cpu_times():
    fields = read_proc("stat").partition("\n")[0].split()
    if len(fields) < 9 or fields[0] != "cpu":
        return None
    # Linux already includes guest and guest_nice in user and nice.
    times = [counter(value) for value in fields[1:9]]
    return times if None not in times else None


def cpu_metrics(before, after):
    busy = wait = steal = None
    if before and after:
        delta = [end - start for start, end in zip(before, after)]
        total = sum(delta)
        if min(delta) >= 0 and total:
            busy = 100 * (total - delta[3] - delta[4] - delta[7]) / total
            wait = 100 * delta[4] / total
            steal = 100 * delta[7] / total
    return {"cpu_busy_pct": busy, "iowait_pct": wait, "cpu_steal_pct": steal}


def memory_metrics():
    kib = {}
    for line in read_proc("meminfo").splitlines():
        fields = line.split()
        if len(fields) == 3 and fields[2] == "kB":
            kib[fields[0]] = counter(fields[1])

    total = kib.get("MemTotal:") or None
    available = kib.get("MemAvailable:")
    used_pct = None
    if total and available is not None:
        if available <= total:
            used_pct = 100 * (total - available) / total
        else:
            available = None

    swap, free = kib.get("SwapTotal:"), kib.get("SwapFree:")
    used = swap - free if None not in (swap, free) and free <= swap else None
    return {
        "memory_total_gib": total / 2**20 if total else None,
        "memory_available_gib": available / 2**20 if available is not None else None,
        "memory_used_pct": used_pct,
        "swap_total_gib": swap / 2**20 if swap is not None else None,
        "swap_used_gib": used / 2**20 if used is not None else None,
        "swap_used_pct": 100 * used / swap if swap and used is not None else None,
    }


def df_pct(total, free, available):
    used = total - free
    if 0 <= available <= free <= total and used + available:
        return 100 * used / (used + available)
    return None


def disk_metrics(path):
    used = free = inodes = None
    try:
        fs = os.statvfs(path)
    except (AttributeError, OSError, ValueError):
        pass
    else:
        used = df_pct(fs.f_blocks, fs.f_bfree, fs.f_bavail)
        if fs.f_blocks > 0 and fs.f_frsize > 0 and 0 <= fs.f_bavail <= fs.f_bfree <= fs.f_blocks:
            free = fs.f_bavail * fs.f_frsize / 2**30
        inodes = df_pct(fs.f_files, fs.f_ffree, fs.f_favail)
    return {"disk_used_pct": used, "disk_free_gib": free, "disk_inodes_used_pct": inodes}


def average(text):
    if len(text) <= 20 and text.replace(".", "", 1).isdecimal():
        return float(text)
    return None


def pressure(resource):
    for line in read_proc("pressure/" + resource).splitlines():
        fields = line.split()
        if fields[:1] == ["some"]:
            for field in fields[1:]:
                if field.startswith("avg10="):
                    value = average(field[6:])
                    return value if value is not None and value <= 100 else None
    return None


def gauges(path):
    load = read_proc("loadavg").split()[:3]
    load.extend([""] * (3 - len(load)))
    return {
        **memory_metrics(),
        **disk_metrics(path),
        **{f"load_{m}m": average(value) for m, value in zip((1, 5, 15), load)},
        **{f"{r}_psi_some_10s_pct": pressure(r) for r in ("cpu", "memory", "io")},
    }


def utc_now():
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def sample(path, interval, samples):
    start = utc_now()
    before = cpu_times()
    readings = []
    for _ in range(samples):
        time.sleep(interval)
        after = cpu_times()
        readings.append({**cpu_metrics(before, after), **gauges(path)})
        before = after
    end = utc_now()

    host = {}
    for key in readings[0]:
        values = [row[key] for row in readings]
        host[key] = None if None in values else round(mean(values), 3)
    return {"start_utc": start, "end_utc_exclusive": end, "samples": samples, "host": host}


def main(argv=None):
    parser = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="The interval times the number of samples must be at most 900 seconds.",
    )
    parser.add_argument("--path", default="/", help="path on a local filesystem (default /)")
    parser.add_argument("--interval", type=float, default=1, help="0.1–60 seconds (default 1)")
    parser.add_argument("--samples", type=int, default=5, help="1–300 intervals (default 5)")
    args = parser.parse_args(argv)
    if not 0.1 <= args.interval <= 60 or not 1 <= args.samples <= 300:
        parser.error("use 0.1–60 seconds and 1–300 samples")
    if args.interval * args.samples > 900:
        parser.error("sampling duration must be at most 900 seconds")
    print(json.dumps(sample(args.path, args.interval, args.samples), allow_nan=False))


if __name__ == "__main__":
    main()
