#!/usr/bin/env python3
"""How much does a remote build cache save on a fresh CI machine?

Every timed build uses a brand-new BuildKit builder, like a new runner:
  cold : no cache at all
  warm : same source change, but layers imported from the cache backend
"""
import argparse
import json
import os
import pathlib
import shutil
import statistics
import subprocess
import tempfile
import time

ROOT = pathlib.Path(__file__).resolve().parent.parent
SOURCE_FILE = {"go": ("main.go", "//"), "python": ("app.py", "#"), "java": ("src/TaskApi.java", "//")}


def sh(*cmd):
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.STDOUT)


def build(app, extra, name):
    """Build in a throwaway builder and return the seconds taken."""
    sh("docker", "buildx", "create", "--name", name, "--driver", "docker-container", "--bootstrap")
    try:
        start = time.perf_counter()
        sh("docker", "buildx", "build", "--builder", name, "--load",
           "-t", f"cache-study:{name}", *extra, str(app))
        return time.perf_counter() - start
    finally:
        sh("docker", "buildx", "rm", "-f", name)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--backend", choices=["gha", "local"], default="local")
    ap.add_argument("--runs", type=int, default=3)
    ap.add_argument("--out", default=str(ROOT / "results"))
    args = ap.parse_args()
    run_id = os.environ.get("GITHUB_RUN_ID", str(int(time.time())))
    attempt = os.environ.get("GITHUB_RUN_ATTEMPT", "1")
    results = {"backend": args.backend, "languages": {}}

    for lang, (source, comment) in SOURCE_FILE.items():
        with tempfile.TemporaryDirectory() as tmp:
            app = pathlib.Path(tmp) / "app"
            shutil.copytree(ROOT / "apps" / lang, app)
            if args.backend == "gha":
                ref = f"type=gha,scope=study-{run_id}-{attempt}-{lang}"
                cache_from, cache_to = ref, ref + ",mode=max"
            else:
                cache_from = f"type=local,src={tmp}/cache"
                cache_to = f"type=local,dest={tmp}/cache,mode=max"

            cold = [build(app, [], f"cold-{lang}-{i}") for i in range(args.runs)]
            build(app, ["--cache-to", cache_to], f"seed-{lang}")
            warm = []
            for i in range(args.runs):
                with (app / source).open("a") as f:
                    f.write(f"\n{comment} change {i}\n")
                warm.append(build(app, ["--cache-from", cache_from], f"warm-{lang}-{i}"))

            c, w = statistics.median(cold), statistics.median(warm)
            results["languages"][lang] = {"cold_s": c, "warm_s": w, "saved_pct": (c - w) / c * 100}
            print(f"{lang}: cold {c:.1f}s, cached {w:.1f}s", flush=True)

    out = pathlib.Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "cache.json").write_text(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
