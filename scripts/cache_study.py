"""Time builds on an empty builder: no cache, cache with no change, cache after a code change."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import time
import uuid


def run(*command):
    subprocess.run(command, check=True, capture_output=True)


def build(folder, *options):
    """Build on a brand-new builder, like a fresh CI machine, and return the seconds."""
    builder = "study-" + uuid.uuid4().hex[:12]
    run("docker", "buildx", "create", "--name", builder, "--driver", "docker-container", "--bootstrap")
    try:
        start = time.perf_counter()
        run("docker", "buildx", "build", "--builder", builder, "--load", *options, folder)
        return round(time.perf_counter() - start, 2)
    finally:
        run("docker", "buildx", "rm", builder)


SOURCES = {"go": ("main.go", "//"), "python": ("app.py", "#"), "java": ("src/TaskApi.java", "//")}
results = {}
for lang in ("go", "python", "java"):
    with tempfile.TemporaryDirectory() as tmp:
        folder = str(Path(tmp) / "app")
        cache = str(Path(tmp) / "cache")
        shutil.copytree(f"apps/{lang}", folder)
        without = build(folder)
        build(folder, "--cache-to", f"type=local,dest={cache},mode=max")
        saved = ("--cache-from", f"type=local,src={cache}")
        unchanged = build(folder, *saved)
        source, comment = SOURCES[lang]
        with open(Path(folder) / source, "a") as file:
            file.write(f"\n{comment} a small code change\n")
        changed = build(folder, *saved)
        changed_without = build(folder)
        results[lang] = {"no_cache_s": without, "cached_unchanged_s": unchanged,
                         "cached_after_change_s": changed, "no_cache_after_change_s": changed_without}
    print(lang, results[lang], flush=True)

os.makedirs("results", exist_ok=True)
with open("results/cache.json", "w") as file:
    json.dump(results, file, indent=2)
