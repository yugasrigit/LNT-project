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

lines += ["", "| language | build without cache (s) | build with cache (s) |", "|---|---|---|"]
for lang, c in cache.items():
    lines.append(f"| {lang} | {c['no_cache_s']} | {c['cached_s']} |")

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
