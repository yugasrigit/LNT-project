#!/usr/bin/env python3
"""Turn results/*.json into charts and results/REPORT.md."""
import json
import pathlib
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

COLORS = {"single": "#eb6834", "multi": "#2a78d6"}
LABELS = {"single": "single-stage", "multi": "multi-stage"}


def chart(path, title, unit, langs, series, fmt):
    fig, ax = plt.subplots(figsize=(7, 4), dpi=150)
    width = 0.38
    for i, (key, values) in enumerate(series.items()):
        xs = [x + (i - 0.5) * width for x in range(len(langs))]
        bars = ax.bar(xs, values, width - 0.02, label=LABELS[key], color=COLORS[key])
        ax.bar_label(bars, fmt=fmt, fontsize=8)
    ax.set_xticks(range(len(langs)), langs)
    ax.set_title(title, loc="left")
    ax.set_ylabel(unit)
    ax.spines[["top", "right"]].set_visible(False)
    ax.margins(y=0.25)
    ax.legend(frameon=False, ncols=2, loc="upper right")
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def main(folder="results"):
    out = pathlib.Path(folder)
    data = json.loads((out / "results.json").read_text())
    rows = {(r["lang"], r["variant"]): r for r in data["images"]}
    langs = list(dict.fromkeys(r["lang"] for r in data["images"]))

    metrics = [("size", "Image size", "MB", lambda r: r.get("size_mb")),
               ("cold_build", "Cold build time", "seconds", lambda r: r.get("cold_build_s")),
               ("rebuild", "Rebuild after a code change", "seconds", lambda r: r.get("rebuild_s")),
               ("startup", "Start-up to first healthy response", "ms", lambda r: r.get("startup_ms")),
               ("vulns", "Known vulnerabilities (all severities)", "count",
                lambda r: sum(r["vulnerabilities"].values()) if "vulnerabilities" in r else None),
               ("packages", "Packages in SBOM", "count", lambda r: r.get("sbom_packages")),
               ("recovery", "Recovery after a crash", "seconds", lambda r: r.get("recovery_s"))]

    env = data["environment"]
    md = ["# Benchmark report", "",
          f"Measured {env['date']} on {env['cpus']} CPUs ({env['machine']}), Docker {env['docker']}, "
          f"storage driver `{env['storage_driver']}`. Build and start-up values are medians.", ""]
    for slug, title, unit, get in metrics:
        series = {v: [get(rows[(l, v)]) for l in langs] for v in ("single", "multi")}
        if any(x is None for values in series.values() for x in values):
            continue
        fmt = "%.0f" if unit in ("count", "ms", "MB") else "%.2f"
        chart(out / f"{slug}.png", title, unit, langs, series, fmt)
        md += [f"## {title} ({unit})", "", f"![{title}]({slug}.png)", "",
               "| Language | single-stage | multi-stage | change |", "|---|---:|---:|---:|"]
        for i, lang in enumerate(langs):
            a, b = series["single"][i], series["multi"][i]
            change = f"{(b - a) / a * 100:+.0f}%" if a else "n/a"
            md.append(f"| {lang} | {fmt % a} | {fmt % b} | {change} |")
        md.append("")

    md += ["## Load test (GET /health, 20 concurrent clients)", "",
           "| Image | requests/s | p95 ms | errors | runs as |", "|---|---:|---:|---:|---|"]
    for r in data["images"]:
        l = r["load"]
        md.append(f"| {r['lang']}-{r['variant']} | {l['requests_per_s']:.0f} | {l['p95_ms']:.1f} "
                  f"| {l['errors']} | {r['runs_as']} |")

    if all("vulnerabilities" in r for r in data["images"]):
        md += ["", "## Vulnerabilities by severity", "",
               "| Image | Critical | High | Medium | Low | Negligible | Unknown | Fix available |",
               "|---|---:|---:|---:|---:|---:|---:|---:|"]
        for r in data["images"]:
            counts = " | ".join(str(n) for n in r["vulnerabilities"].values())
            md.append(f"| {r['lang']}-{r['variant']} | {counts} | {r['fixable_vulnerabilities']} |")

    cache = out / "cache.json"
    if cache.exists():
        c = json.loads(cache.read_text())
        md += ["", f"## Build cache on a fresh builder (backend: {c['backend']})", "",
               "| Language | no cache (s) | cached (s) | time saved |", "|---|---:|---:|---:|"]
        for lang, v in c["languages"].items():
            md.append(f"| {lang} | {v['cold_s']:.1f} | {v['warm_s']:.1f} | {v['saved_pct']:.0f}% |")

    (out / "REPORT.md").write_text("\n".join(md) + "\n")
    print(f"wrote {out / 'REPORT.md'}")


if __name__ == "__main__":
    main(*sys.argv[1:])
