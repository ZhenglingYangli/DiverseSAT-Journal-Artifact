"""Plot cumulative proof times (Figure 9) from the output of reproduce.py."""
import csv
from collections import defaultdict
from pathlib import Path

import matplotlib as mpl
mpl.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

OUT = Path(__file__).resolve().parent / "output"
K = (2, 3, 4, 5, 10)
SOLVERS = ("CPLEX", "MaxHS", "UWrMaxSAT", "WMaxCDCL S6", "EvalMaxRes")
LABELS = ("CPLEX", "MaxHS (CPU)", "UWrMaxSAT", "WMaxCDCL", "EvalMaxRes")
COLORS = ("#0047AB", "#FF7F0E", "#8046B1", "#23943C", "#C03530")
STYLES = {"OH": "-", "UNA": (0, (4, 2, 1, 2)), "BIN": (0, (3, 2))}


def read_events():
    events = defaultdict(list)
    path = OUT / "fig09.csv"
    if not path.is_file():
        raise SystemExit("Run python results/reproduce.py first.")
    with path.open(encoding="utf-8", newline="") as source:
        for row in csv.DictReader(source):
            times = events[int(row["k"]), row["solver"], row["encoding"]]
            t = float(row["seconds"])
            if int(row["proofs"]) != len(times) + 1 or not 0 < t <= 7200 or (times and t < times[-1]):
                raise ValueError(f"Invalid proof event: {row}")
            times.append(t)
    expected = {(k, m, e) for k in K for m in SOLVERS for e in STYLES}
    if set(events) != expected or sum(map(len, events.values())) != 16931:
        raise ValueError("Expected 75 curves and 16,931 proof events.")
    return events


def plot(events):
    mpl.rcParams.update({
        "font.family": "cmr10", "font.size": 8.5, "pdf.fonttype": 42,
        "axes.formatter.use_mathtext": True, "path.simplify": False,
        "axes.axisbelow": True, "axes.linewidth": .52, "axes.edgecolor": "#51565D",
        "xtick.major.size": 2, "ytick.major.size": 2,
        "xtick.major.width": .5, "ytick.major.width": .5,
    })
    scale = 388.543 / 388
    fig, axes = plt.subplots(2, 3, figsize=(388 * scale / 72, 262 * scale / 72),
                             sharex=True, sharey=True)
    fig.subplots_adjust(hspace=.38, wspace=.145, bottom=.128, top=.935, left=.106, right=.981)
    for ax, k in zip(axes.flat, K):
        for solver, color in zip(SOLVERS, COLORS):
            for enc, style in STYLES.items():
                times = events[k, solver, enc]
                # Keep every horizontal step, including proofs in the same second.
                x = np.repeat(np.arange(len(times) + 1), 2)
                t = np.r_[0., np.repeat(times, 2), 7200.]
                ax.plot(x, t, color=color, ls=style, lw=.72 * scale)
        ax.set(xlim=(0, 400), ylim=(0, 7200), xticks=range(0, 401, 100),
               yticks=[0, 2000, 4000, 6000, 7200])
        ax.yaxis.set_major_formatter("{x:.0f}")
        ax.xaxis.set_major_formatter("{x:.0f}")
        ax.tick_params(labelbottom=True, pad=2)
        ax.set_title(f"k = {k}", fontsize=8.5, pad=3)
        ax.grid(color="#DDE1E6", lw=.42)
    for ax in axes[:, 0]:
        ax.set_ylabel("Recorded time (s)", labelpad=2)
    fig.supxlabel("Cumulative optimal runs (LEX + DIAG)", fontsize=8.5, y=.014)

    legend = axes[1, 2]
    legend.set_axis_off()
    for i, (label, color) in enumerate(zip(LABELS, COLORS)):
        y = .944 - (i + 1) * .166
        legend.text(-.11, y, label, transform=legend.transAxes, va="center")
        for j, (enc, style) in enumerate(STYLES.items()):
            x = .54 + .196 * j
            if i == 0:
                legend.text(x, .944, enc, transform=legend.transAxes, ha="center", va="center")
            legend.plot([x-.083, x+.083], [y, y], ls=style, lw=.95, color=color,
                        transform=legend.transAxes, clip_on=False)
    fig.savefig(OUT / "fig09.pdf", metadata={"CreationDate": None, "ModDate": None})
    plt.close(fig)


if __name__ == "__main__":
    plot(read_events())
