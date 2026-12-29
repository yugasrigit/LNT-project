"""Watch a running container: health, response time, CPU, memory and restarts.

Usage: python3 scripts/monitor.py CONTAINER [SAMPLES]
Saves monitoring.csv and exits with an error if any health check failed.
"""
import csv
import subprocess
import sys
import time
import urllib.request

URL = "http://127.0.0.1:8080/health"


def docker(*command):
    return subprocess.run(("docker", *command), check=True, capture_output=True, text=True).stdout.strip()


def usage(container):
    """Return (CPU percent, memory in MB)."""
    cpu, memory = docker("stats", "--no-stream", "--format", "{{.CPUPerc}};{{.MemUsage}}", container).split(";")
    used = memory.split("/")[0].strip()  # for example 12.5MiB
    for unit, factor in (("GiB", 1024), ("MiB", 1), ("KiB", 1 / 1024), ("B", 1 / 1048576)):
        if used.endswith(unit):
            return float(cpu.rstrip("%")), round(float(used[: -len(unit)]) * factor, 1)
    raise ValueError(f"unknown memory value: {used}")


def health():
    """Return (is healthy, response time in ms)."""
    start = time.time()
    try:
        with urllib.request.urlopen(URL, timeout=2) as reply:
            ok = reply.status == 200
    except OSError:
        ok = False
    return ok, round((time.time() - start) * 1000, 1)


def main():
    container = sys.argv[1]
    samples = int(sys.argv[2]) if len(sys.argv) > 2 else 10
    failures = 0
    with open("monitoring.csv", "w", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(["time", "healthy", "response_ms", "cpu_percent", "memory_mb", "restarts"])
        for _ in range(samples):
            ok, ms = health()
            cpu, memory = usage(container)
            restarts = docker("inspect", "-f", "{{.RestartCount}}", container)
            row = [time.strftime("%H:%M:%S"), "yes" if ok else "NO", ms, cpu, memory, restarts]
            writer.writerow(row)
            print(*row, sep="  ", flush=True)
            if not ok:
                failures += 1
                print("ALERT: health check failed")
            time.sleep(2)
    print(f"{samples - failures}/{samples} health checks passed")
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
