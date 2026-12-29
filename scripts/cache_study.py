"""Time builds on an empty builder: no cache, cache with no change, cache after a code change."""
import json
import os
import subprocess
import time


def run(*command):
    subprocess.run(command, check=True, capture_output=True)


def build(folder, *options):
    """Build on a brand-new builder, like a fresh CI machine, and return the seconds."""
    run("docker", "buildx", "create", "--name", "fresh", "--driver", "docker-container", "--bootstrap")
    start = time.time()
    run("docker", "buildx", "build", "--builder", "fresh", "--load", *options, folder)
    taken = round(time.time() - start, 2)
    run("docker", "buildx", "rm", "fresh")
    return taken


SOURCES = {"go": ("main.go", "//"), "python": ("app.py", "#"), "java": ("src/TaskApi.java", "//")}
results = {}
for lang in ("go", "python", "java"):
    folder, cache = f"apps/{lang}", f"/tmp/cache-{lang}"
    without = build(folder)
    build(folder, "--cache-to", f"type=local,dest={cache},mode=max")  # save the cache
    saved = ("--cache-from", f"type=local,src={cache}")
    unchanged = build(folder, *saved)  # for example, a commit that did not touch this app
    source, comment = SOURCES[lang]
    with open(f"{folder}/{source}", "a") as file:
        file.write(f"\n{comment} a small code change\n")
    changed = build(folder, *saved)
    results[lang] = {"no_cache_s": without, "cached_unchanged_s": unchanged, "cached_after_change_s": changed}
    print(lang, results[lang], flush=True)

os.makedirs("results", exist_ok=True)
with open("results/cache.json", "w") as file:
    json.dump(results, file, indent=2)
