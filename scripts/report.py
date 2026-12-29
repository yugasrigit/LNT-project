"""Make a table and charts from the results."""
import json

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

results = json.load(open("results/results.json"))
cache = json.load(open("results/cache.json"))
names = [r["image"] for r in results]
metrics = [key for key in results[0] if key != "image"]

lines = ["# Benchmark report", "", "| image | " + " | ".join(metrics) + " |",
         "|---" * (len(metrics) + 1) + "|"]
for r in results:
    lines.append(f"| {r['image']} | " + " | ".join(str(r[m]) for m in metrics) + " |")

lines += ["", "## Build cache", "",
          "| language | no cache (s) | cached, no change (s) | cached, code changed (s) |", "|---|---|---|---|"]
for lang, c in cache.items():
    lines.append(f"| {lang} | {c['no_cache_s']} | {c['cached_unchanged_s']} | {c['cached_after_change_s']} |")

plt.figure(figsize=(8, 4))
kinds = [("no_cache_s", "no cache"), ("cached_unchanged_s", "cached, no change"),
         ("cached_after_change_s", "cached, code changed")]
for i, (key, label) in enumerate(kinds):
    plt.bar_label(plt.bar([x + (i - 1) * 0.27 for x in range(len(cache))],
                          [c[key] for c in cache.values()], 0.26, label=label), fontsize=8)
plt.xticks(range(len(cache)), list(cache))
plt.title("Build time in seconds")
plt.margins(y=0.25)
plt.legend()
plt.tight_layout()
plt.savefig("results/cache.png")
plt.close()
lines += ["", "![build cache](cache.png)"]

for metric in metrics:
    plt.figure(figsize=(8, 4))
    colors = ["#eb6834" if n.endswith("single") else "#2a78d6" for n in names]
    plt.bar_label(plt.bar(names, [r[metric] for r in results], color=colors))
    plt.title(metric)
    plt.tight_layout()
    plt.savefig(f"results/{metric}.png")
    plt.close()
    lines += ["", f"![{metric}]({metric}.png)"]

open("results/REPORT.md", "w").write("\n".join(lines) + "\n")
