"""Measure all six images and save results/results.json."""
import json
import os
from statistics import median
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, "tests")
from contract import call, check  # noqa: E402
from monitor import usage  # noqa: E402

URL = "http://127.0.0.1:8080"
SYFT = os.environ.get("SYFT", "syft")
GRYPE = os.environ.get("GRYPE", "grype")


def run(*command):
    return subprocess.run(command, check=True, capture_output=True, text=True).stdout.strip()


def seconds(*command):
    start = time.time()
    run(*command)
    return round(time.time() - start, 2)


def wait_until_up():
    for _ in range(3000):
        try:
            if call(URL + "/health", "GET")[0] == 200:
                return
        except OSError:
            time.sleep(0.01)
    sys.exit("app did not start")


def startup_sample(image):
    start = time.perf_counter()
    run("docker", "run", "-d", "--name", "startup-bench", "-p", "8080:8080", image)
    try:
        wait_until_up()
        return time.perf_counter() - start
    finally:
        run("docker", "rm", "-f", "startup-bench")


def measure(lang, kind):
    folder = f"apps/{lang}"
    dockerfile = f"{folder}/Dockerfile" + (".single" if kind == "single" else "")
    image = f"taskapi-{lang}:{kind}"
    build = ("docker", "build", "-f", dockerfile, "-t", image, folder)
    run(*build)  # first build downloads the base images, so it is not timed
    build_time = seconds(*build, "--no-cache")
    size = int(run("docker", "image", "inspect", "-f", "{{.Size}}", image)) / 1e6

    startup = round(median(startup_sample(image) for _ in range(5)), 2)
    run("docker", "run", "-d", "--name", "bench", "--restart", "always", "-p", "8080:8080", image)
    wait_until_up()
    check(URL)  # functional test

    start = time.time()  # load test: 1000 requests, 20 at a time
    with ThreadPoolExecutor(20) as pool:
        list(pool.map(lambda _: call(URL + "/health", "GET"), range(1000)))
    requests_per_second = round(1000 / (time.time() - start))
    memory = usage("bench")[1]  # memory in use after the load test

    time.sleep(11)  # Docker only auto-restarts containers that ran for 10 seconds
    pid = run("docker", "inspect", "-f", "{{.State.Pid}}", "bench")
    start = time.time()  # failure test: kill the app and time the recovery
    run("sudo", "kill", "-9", pid)
    while run("docker", "inspect", "-f", "{{.State.Pid}}", "bench") in (pid, "0"):
        time.sleep(0.02)
    wait_until_up()
    recovery = round(time.time() - start, 2)
    run("docker", "rm", "-f", "bench")

    sbom = f"results/{lang}-{kind}.sbom.json"
    run(SYFT, image, "-o", f"spdx-json={sbom}")
    found = json.loads(run(GRYPE, f"sbom:{sbom}", "-o", "json"))["matches"]
    serious = [m for m in found if m["vulnerability"]["severity"] in ("Critical", "High")]

    return {"image": f"{lang}-{kind}", "size_mb": round(size, 1), "build_s": build_time,
            "startup_s": startup, "requests_per_s": requests_per_second, "recovery_s": recovery, "memory_mb": memory,
            "vulnerabilities": len(found), "critical_or_high": len(serious)}


os.makedirs("results", exist_ok=True)
results = []
for lang in ("go", "python", "java"):
    for kind in ("single", "multi"):
        results.append(measure(lang, kind))
        print(results[-1], flush=True)
with open("results/results.json", "w") as file:
    json.dump(results, file, indent=2)
