"""
generate_plots.py — Generate all evaluation plots and tables from the 6 eval JSONs.

Output: tests/results/plots/
    - accuracy_comparison.png      (grouped bar: all variants, both datasets)
    - per_label_accuracy.png       (grouped bar: per-label accuracy per variant)
    - predicted_distribution.png   (stacked bar: predicted label distribution)
    - confusion_liar2_full.png
    - confusion_liar2_no_m.png
    - confusion_liar2_no_mu.png
    - confusion_liar1_full.png
    - confusion_liar1_no_m.png
    - confusion_liar1_no_mu.png

Usage:
    python generate_plots.py
"""
import json
import pathlib
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import seaborn as sns

RESULTS_DIR = pathlib.Path("tests/results")
PLOTS_DIR   = RESULTS_DIR / "plots"
PLOTS_DIR.mkdir(parents=True, exist_ok=True)

LABELS = ["TRUE", "FALSE", "PARTIALLY_TRUE"]
COL_LABELS = ["TRUE", "FALSE", "PARTIALLY_TRUE", "MISLEADING", "UNVERIFIABLE", "OTHER"]

FILES = {
    "LIAR2 Full":     "eval_full.json",
    "LIAR2 No-M":     "eval_no_misleading.json",
    "LIAR2 No-M-U":   "eval_no_misleading_no_unverifiable.json",
    "LIAR1 Full":     "liar1_eval_full.json",
    "LIAR1 No-M":     "liar1_eval_no_misleading.json",
    "LIAR1 No-M-U":   "liar1_eval_no_misleading_no_unverifiable.json",
}

def load(name):
    with open(RESULTS_DIR / name) as f:
        return json.load(f)

data = {k: load(v) for k, v in FILES.items()}

sns.set_theme(style="whitegrid", palette="muted", font_scale=1.2)
plt.rcParams.update({"figure.dpi": 150, "savefig.bbox": "tight"})

# ── 1. Overall accuracy comparison ──────────────────────────────────────────
fig, ax = plt.subplots(figsize=(12, 6))
keys   = list(data.keys())
accs   = [data[k]["accuracy"] * 100 for k in keys]
colors = ["#4C72B0","#4C72B0","#4C72B0","#DD8452","#DD8452","#DD8452"]
bars   = ax.bar(keys, accs, color=colors, edgecolor="white", width=0.55)
for bar, val in zip(bars, accs):
    ax.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 1.0,
            f"{val:.1f}%", ha="center", va="bottom", fontsize=11, fontweight="bold")
ax.set_ylim(0, 105)
ax.set_ylabel("Accuracy (%)", fontsize=12)
ax.set_title("Overall Accuracy — All Variants and Datasets", fontsize=14, fontweight="bold", pad=12)
ax.yaxis.set_major_formatter(mticker.PercentFormatter())
from matplotlib.patches import Patch
ax.legend(handles=[Patch(color="#4C72B0", label="LIAR2"),
                   Patch(color="#DD8452", label="LIAR1")], loc="upper left", fontsize=11)
plt.xticks(rotation=20, ha="right", fontsize=11)
plt.tight_layout(pad=1.5)
plt.savefig(PLOTS_DIR / "accuracy_comparison.png")
plt.close()
print("Saved accuracy_comparison.png")

# ── 2. Per-label accuracy (all variants) ────────────────────────────────────
fig, axes = plt.subplots(1, 2, figsize=(16, 6), sharey=True)
variant_groups = [
    ("LIAR2", ["LIAR2 Full", "LIAR2 No-M", "LIAR2 No-M-U"]),
    ("LIAR1", ["LIAR1 Full", "LIAR1 No-M", "LIAR1 No-M-U"]),
]
label_colors = {"TRUE": "#55A868", "FALSE": "#C44E52", "PARTIALLY_TRUE": "#8172B2"}
x = np.arange(3)
width = 0.25

for ax, (title, variants) in zip(axes, variant_groups):
    for i, lbl in enumerate(LABELS):
        vals = []
        for v in variants:
            bl = data[v]["by_label"].get(lbl)
            vals.append(bl["accuracy"] * 100 if bl else 0)
        ax.bar(x + i * width, vals, width, label=lbl,
               color=label_colors[lbl], edgecolor="white")
    ax.set_xticks(x + width)
    ax.set_xticklabels(["Full", "No-M", "No-M-U"], fontsize=11)
    ax.set_title(f"{title} — Per-Label Accuracy", fontsize=13, fontweight="bold")
    ax.set_ylabel("Accuracy (%)", fontsize=12)
    ax.set_ylim(0, 105)
    ax.yaxis.set_major_formatter(mticker.PercentFormatter())
    ax.legend(fontsize=10)

plt.suptitle("Per-Label Accuracy by Variant", fontsize=14, fontweight="bold")
plt.tight_layout(pad=1.5)
plt.savefig(PLOTS_DIR / "per_label_accuracy.png")
plt.close()
print("Saved per_label_accuracy.png")

# ── 3. Predicted label distribution (stacked bar) ───────────────────────────
dist_labels = ["TRUE", "FALSE", "PARTIALLY_TRUE", "MISLEADING", "UNVERIFIABLE", "OTHER"]
dist_colors = ["#55A868","#C44E52","#8172B2","#CCB974","#64B5CD","#aaaaaa"]

fig, ax = plt.subplots(figsize=(14, 6))
keys = list(data.keys())
bottoms = np.zeros(len(keys))
for lbl, color in zip(dist_labels, dist_colors):
    vals = []
    for k in keys:
        dist = data[k]["predicted_distribution"]
        total = data[k]["total_claims"]
        vals.append(dist.get(lbl, 0) / total * 100)
    ax.bar(keys, vals, bottom=bottoms, label=lbl, color=color, edgecolor="white")
    bottoms += np.array(vals)

ax.set_ylabel("Share of predictions (%)", fontsize=12)
ax.set_title("Predicted Label Distribution — All Variants", fontsize=14, fontweight="bold", pad=12)
ax.yaxis.set_major_formatter(mticker.PercentFormatter())
ax.legend(loc="upper right", fontsize=10, title="Predicted label")
plt.xticks(rotation=20, ha="right", fontsize=11)
plt.tight_layout(pad=1.5)
plt.savefig(PLOTS_DIR / "predicted_distribution.png")
plt.close()
print("Saved predicted_distribution.png")

# ── 4. Confusion matrices ────────────────────────────────────────────────────
def plot_confusion(key, filename):
    cm_data = data[key]["confusion_matrix"]
    row_labels = [l for l in LABELS if l in cm_data]
    matrix = np.array([[cm_data[exp].get(pred, 0) for pred in COL_LABELS] for exp in row_labels])

    row_sums = matrix.sum(axis=1, keepdims=True)
    matrix_norm = np.where(row_sums > 0, matrix / row_sums, 0)

    # Build annotation: "N\n(XX%)"
    annots = np.empty(matrix.shape, dtype=object)
    for i in range(matrix.shape[0]):
        for j in range(matrix.shape[1]):
            n = matrix[i, j]
            pct = matrix_norm[i, j] * 100
            annots[i, j] = f"{n}\n({pct:.0f}%)"

    fig, ax = plt.subplots(figsize=(13, 4))
    sns.heatmap(matrix_norm, annot=annots, fmt="",
                xticklabels=COL_LABELS, yticklabels=row_labels,
                cmap="Blues", linewidths=0.8, linecolor="white",
                vmin=0, vmax=1, ax=ax,
                annot_kws={"size": 9, "va": "center"})
    ax.set_xlabel("Predicted", labelpad=10)
    ax.set_ylabel("Expected", labelpad=10)
    ax.set_title(f"Confusion Matrix — {key}", pad=14, fontsize=13, fontweight="bold")
    ax.set_xticklabels(COL_LABELS, rotation=30, ha="right", fontsize=10)
    ax.set_yticklabels(row_labels, rotation=0, fontsize=10)
    plt.tight_layout(pad=1.5)
    plt.savefig(PLOTS_DIR / filename)
    plt.close()
    print(f"Saved {filename}")

plot_confusion("LIAR2 Full",   "confusion_liar2_full.png")
plot_confusion("LIAR2 No-M",   "confusion_liar2_no_m.png")
plot_confusion("LIAR2 No-M-U", "confusion_liar2_no_mu.png")
plot_confusion("LIAR1 Full",   "confusion_liar1_full.png")
plot_confusion("LIAR1 No-M",   "confusion_liar1_no_m.png")
plot_confusion("LIAR1 No-M-U", "confusion_liar1_no_mu.png")

print(f"\nAll plots saved to {PLOTS_DIR}")
