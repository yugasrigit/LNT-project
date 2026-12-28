#!/usr/bin/env python3
"""Measure size, build time, start-up time, load, crash recovery, SBOM and CVEs per image."""
import argparse
import collections
import concurrent.futures
import json
import os
import pathlib
import re
import shutil
import statistics
import subprocess
import sys
import tempfile
import time
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tests"))
from contract import check  # noqa: E402

VARIANTS = {"single": "Dockerfile.single", "multi": "Dockerfile"}
SOURCE_FILE = {"go": "main.go", "python": "app.py", "java": "src/TaskApi.java"}
COMMENT = {"go": "//", "python": "#", "java": "//"}


def sh(*cmd):
    p = subprocess.run(cmd, capture_output=True, text=True)
    if p.returncode:
        sys.exit(f"FAILED: {' '.join(cmd)}\n{p.stdout[-3000:]}\n{p.stderr[-3000:]}")
    return p.stdout.strip()


def timed(*cmd):
    start = time.perf_counter()
    sh(*cmd)
    return time.perf_counter() - start


def pull_bases(app_dir):
    """Download base images first so build times do not include network pulls of bases."""
    for df in VARIANTS.values():
        text = (app_dir / df).read_text()
        for image in re.findall(r"^FROM\s+(\S+)", text, re.M):
            if image != "scratch" and ("/" in image or ":" in image):
                sh("docker", "pull", "-q", image)


def healthy(url):
    try:
        with urllib.request.urlopen(url + "/health", timeout=1) as r:
            return r.status == 200
    except OSError:
        return False


def wait_healthy(cid, timeout=60):
    end = time.time() + timeout
    url = None
    while time.time() < end:
        if url is None:
            p = subprocess.run(["docker", "port", cid, "8080/tcp"], capture_output=True, text=True)
            if p.stdout.strip():
                url = "http://127.0.0.1:" + p.stdout.split()[0].rsplit(":", 1)[1]
        if url and healthy(url):
            return url
        time.sleep(0.01)
    sys.exit("container never became healthy:\n" + sh("docker", "logs", cid))


def start(image, *extra):
    return sh("docker", "run", "-d", "-p", "127.0.0.1::8080", *extra, image)


def startup_ms(image, runs):
    samples = []
    for _ in range(runs):
        begin = time.perf_counter()
        cid = start(image)
        try:
            wait_healthy(cid)
            samples.append((time.perf_counter() - begin) * 1000)
        finally:
            sh("docker", "rm", "-f", cid)
    return statistics.median(samples)


def load_test(url, requests, concurrency):
    def one(_):
        begin = time.perf_counter()
        ok = healthy(url)
        return ok, (time.perf_counter() - begin) * 1000

    begin = time.perf_counter()
    with concurrent.futures.ThreadPoolExecutor(concurrency) as pool:
        results = list(pool.map(one, range(requests)))
    elapsed = time.perf_counter() - begin
    latencies = sorted(ms for _, ms in results)
    return {"requests_per_s": requests / elapsed,
            "p95_ms": latencies[int(len(latencies) * 0.95) - 1],
            "errors": sum(not ok for ok, _ in results)}


def recovery_s(image):
    """Kill the server process (a crash, not `docker stop`) and time the automatic restart."""
    cid = start(image, "--restart", "always")
    try:
        wait_healthy(cid)
        time.sleep(11)  # Docker applies restart policies only after 10 s of uptime.
        old = sh("docker", "inspect", "-f", "{{.State.Pid}}", cid)
        sudo = [] if os.geteuid() == 0 else ["sudo"]
        begin = time.perf_counter()
        sh(*sudo, "kill", "-9", old)
        while sh("docker", "inspect", "-f", "{{.State.Pid}}", cid) in (old, "0"):
            if time.perf_counter() - begin > 60:
                sys.exit("container did not restart")
            time.sleep(0.02)
        wait_healthy(cid)  # the published port can change on restart, so look it up again
        return time.perf_counter() - begin
    finally:
        sh("docker", "rm", "-f", cid)


def supply_chain(image, name, out):
    sbom = out / "sbom" / f"{name}.spdx.json"
    scan = out / "scan" / f"{name}.grype.json"
    sh(os.environ.get("SYFT", "syft"), image, "-q", "-o", f"spdx-json={sbom}")
    sh(os.environ.get("GRYPE", "grype"), f"sbom:{sbom}", "-q", "-o", "json", "--file", str(scan))
    matches = json.loads(scan.read_text())["matches"]
    severities = collections.Counter(m["vulnerability"]["severity"] for m in matches)
    return {"sbom_packages": len(json.loads(sbom.read_text()).get("packages", [])),
            "vulnerabilities": {s: severities.get(s, 0) for s in
                                ("Critical", "High", "Medium", "Low", "Negligible", "Unknown")},
            "fixable_vulnerabilities": sum(
                m["vulnerability"].get("fix", {}).get("state") == "fixed" for m in matches)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--langs", nargs="+", default=["go", "python", "java"])
    ap.add_argument("--out", default=str(ROOT / "results"))
    ap.add_argument("--runs", type=int, default=3, help="repeats per build timing")
    ap.add_argument("--startup-runs", type=int, default=7)
    ap.add_argument("--requests", type=int, default=3000)
    ap.add_argument("--skip-scan", action="store_true", help="skip Syft and Grype")
    ap.add_argument("--skip-recovery", action="store_true")
    args = ap.parse_args()
    out = pathlib.Path(args.out).resolve()
    (out / "sbom").mkdir(parents=True, exist_ok=True)
    (out / "scan").mkdir(exist_ok=True)

    report = {"environment": {
        "docker": sh("docker", "version", "-f", "{{.Server.Version}}"),
        "storage_driver": sh("docker", "info", "-f", "{{.Driver}}"),
        "cpus": os.cpu_count(), "machine": os.uname().machine,
        "date": time.strftime("%Y-%m-%d %H:%M %Z")}, "images": []}

    for lang in args.langs:
        with tempfile.TemporaryDirectory() as tmp:
            app = pathlib.Path(tmp) / lang
            shutil.copytree(ROOT / "apps" / lang, app)
            pull_bases(app)
            for variant, dockerfile in VARIANTS.items():
                name, image = f"{lang}-{variant}", f"taskapi-{lang}:{variant}"
                print(f"== {name}", flush=True)
                build = ("docker", "build", "-q", "-f", str(app / dockerfile), "-t", image)
                cold = [timed(*build, "--no-cache", str(app)) for _ in range(args.runs)]
                rebuild = []
                for i in range(args.runs):
                    with (app / SOURCE_FILE[lang]).open("a") as f:
                        f.write(f"\n{COMMENT[lang]} change {variant} {i} {time.time()}\n")
                    rebuild.append(timed(*build, str(app)))

                cid = start(image)
                try:
                    url = wait_healthy(cid)
                    check(url)
                    load = load_test(url, args.requests, 20)
                finally:
                    sh("docker", "rm", "-f", cid)

                row = {"lang": lang, "variant": variant,
                       "size_mb": int(sh("docker", "image", "inspect", "-f", "{{.Size}}", image)) / 1e6,
                       "cold_build_s": statistics.median(cold),
                       "rebuild_s": statistics.median(rebuild),
                       "startup_ms": startup_ms(image, args.startup_runs),
                       "load": load,
                       "runs_as": sh("docker", "image", "inspect", "-f", "{{.Config.User}}", image) or "root"}
                if not args.skip_recovery:
                    row["recovery_s"] = recovery_s(image)
                if not args.skip_scan:
                    row.update(supply_chain(image, name, out))
                report["images"].append(row)
                (out / "results.json").write_text(json.dumps(report, indent=2))
    print(f"wrote {out / 'results.json'}")


if __name__ == "__main__":
    main()
