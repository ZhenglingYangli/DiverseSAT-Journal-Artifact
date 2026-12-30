"""Rebuild Figure 11 from the matched LEX sample with Matplotlib."""
import csv
from itertools import product
from pathlib import Path

import matplotlib as mpl

mpl.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import NullLocator

OUT = Path(__file__).resolve().parent / "output"
K = (2, 3, 4, 5, 10)
ENC = ("OH", "UNA", "BIN")
STYLES = (("s", "#225C92", "--"), ("o", "#137968", "-."), ("^", "#B34D1F", "-"))


def read_data():
    path = OUT / "fig11.csv"
    if not path.exists():
        raise SystemExit("Run python results/reproduce.py first.")
    with path.open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    data = {(int(r["k"]), r["encoding"]): r for r in rows}
    if len(rows) != len(data) or set(data) != set(product(K, ENC)):
        raise ValueError("Expected one row per set size and encoding.")
    for r in rows:
        counts = [int(r[key]) for key in ("optimal", "feasible_only", "no_record")]
        if min(counts) < 0 or sum(counts) != 260 or sum(counts[:2]) != int(r["with_value"]):
            raise ValueError(f"Inconsistent outcomes for {r}")
    return data


def plot(data):
    fig = plt.figure(figsize=(380/72, 276/72))
    grid = fig.add_gridspec(2, 2, height_ratios=(1, 1.1), left=.072, right=.993,
                            top=.866, bottom=.105, wspace=.25, hspace=.58)
    panels = [
        ("median_variables", "(a) Variables (thousands)", (7.7, 510), (10, 20, 50, 100, 200, 400)),
        ("median_clauses", "(b) Clauses (thousands)", (20, 880), (25, 50, 100, 200, 400, 800)),
    ]
    for i, (field, title, limits, ticks) in enumerate(panels):
        ax = fig.add_subplot(grid[0, i])
        ax.grid(axis="y", color="#D4DADE", lw=.55)
        for enc, (marker, color, style) in zip(ENC, STYLES):
            points = [float(data[k, enc][field]) / 1000 for k in K]
            ax.plot(range(len(K)), points, marker=marker, color=color, ms=4.2, lw=1.1,
                    ls=style, mfc=color if enc == "BIN" else "white", mew=.9, label=enc)
            label = format(points[-1], ".1f" if i else "g")
            ax.annotate(label, (4, points[-1]), xytext=(4, 0), textcoords="offset points",
                        va="center", color=color, bbox=dict(fc="white", ec="none", pad=.1))
        ax.set_yscale("log")
        ax.set_ylim(*limits)
        ax.yaxis.set_minor_locator(NullLocator())
        ax.set_title(title, pad=4)
        ax.set_xticks(range(len(K)), [f"k = {k}" for k in K])
        ax.set_yticks(ticks, [str(t) for t in ticks])
        ax.set_xlim(-.14, 4.87)
    fig.legend(*ax.get_legend_handles_labels(), loc="upper center", ncol=3,
               bbox_to_anchor=(.51, 1), handlelength=2.35, columnspacing=2)

    ax = fig.add_subplot(grid[1, :])
    xs = [3.7*i + j for i in range(len(K)) for j in range(len(ENC))]
    bottoms = [0] * len(xs)
    for field, color, label in (("optimal", "#315E89", "Optimal"),
                                ("feasible_only", "#80BDB0", "Feasible only"),
                                ("no_record", "#DFE3E8", "No value")):
        counts = [int(data[key][field]) for key in product(K, ENC)]
        ax.bar(xs, counts, width=.87, color=color, bottom=bottoms, label=label, lw=0)
        bottoms = [b + c for b, c in zip(bottoms, counts)]
    ax.set_xticks(xs, ENC * len(K))
    ax.tick_params(axis="x", length=0)
    ax.set_xlim(-.78, 17.58)
    ax.set_ylim(0, 260)
    ax.set_yticks([0, 65, 130, 195, 260])
    ax.set_title("(c) EvalMaxRes outcomes", loc="left", pad=7)
    ax.legend(loc="lower right", bbox_to_anchor=(1.012, 1.003), ncol=3,
              handlelength=1.1, columnspacing=.95)
    for i, k in enumerate(K):
        ax.text(3.7*i+1, -.147, f"k = {k}", transform=ax.get_xaxis_transform(),
                ha="center", va="top")
    fig.savefig(OUT / "fig11.pdf", metadata={"CreationDate": None, "ModDate": None})
    plt.close(fig)


if __name__ == "__main__":
    mpl.rcParams.update({
        "font.family": "cmr10", "axes.formatter.use_mathtext": True, "font.size": 8.5,
        "axes.titlesize": 8.5, "pdf.fonttype": 42, "axes.axisbelow": True,
        "axes.linewidth": .52, "axes.edgecolor": "#51565D", "legend.frameon": False,
        "axes.spines.top": False, "axes.spines.right": False,
        "xtick.major.size": 2, "ytick.major.size": 2,
        "xtick.major.width": .5, "ytick.major.width": .5,
    })
    plot(read_data())
