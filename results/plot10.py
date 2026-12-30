"""Plot Figure 10 from the CPLEX comparison produced by reproduce.py."""
import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch


def main():
    output = Path(__file__).resolve().parent / "output"
    path = output / "fig10.csv"
    if not path.is_file():
        raise SystemExit("Run python results/reproduce.py first.")
    with path.open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    sizes = (2, 3, 4, 5, 10)
    groups = {(r["ordering"], int(r["k"])): r for r in rows}
    if len(rows) != len(groups) or set(groups) != {(o, k) for o in ("LEX", "DIAG") for k in sizes}:
        raise ValueError("Expected one row per ordering and set size")

    blue, grey, ink = "#2C5D89", "#DDE3E9", "#1C2329"
    plt.rcParams.update({"font.family": "cmr10", "font.size": 8.5, "mathtext.fontset": "cm",
                         "axes.formatter.use_mathtext": True, "pdf.fonttype": 42, "text.color": ink})
    fig = plt.figure(figsize=(388.5 / 72, 165 / 72))
    for i, order in enumerate(("LEX", "DIAG")):
        ax = fig.add_axes([(31.6 + 185*i)/388.5, 16/165, 168.8/388.5, 107/165])
        ax.set(xlim=(-.5, 4.5), ylim=(0,120), yticks=range(0,121,30))
        ax.set_xticks(range(5), [f"$k={k}$" for k in sizes])
        ax.spines[["top","right"]].set_visible(False)
        for side in ("bottom","left"):
            ax.spines[side].set(color=ink, linewidth=.45)
        ax.tick_params(length=2, width=.4, pad=2, colors=ink, labelleft=not i)
        if not i:
            ax.set_ylabel("Additional problems solved", labelpad=4)
        ax.set_title(f"({'ab'[i]}) {order}", fontsize=8.5, pad=16)
        ax.set_axisbelow(True)
        ax.grid(axis="y", linewidth=.45, color="#D0D8E0")
        for j,k in enumerate(sizes):
            row = groups[order,k]
            good, other, total = (int(row[col]) for col in
                                  ("timeout_optimal_incumbent", "other", "additional"))
            if min(good,other) < 0 or good+other != total or total != int(row["all_linear"])-int(row["accepted_qip"]):
                raise ValueError(f"Inconsistent counts for {order}, k={k}")
            ax.bar(j, good, width=.64, color=blue)
            ax.bar(j, other, bottom=good, width=.64, color=grey)
            if good:
                ax.text(j, good/2, str(good), color="white", ha="center", va="center")
            ax.text(j, total+1, str(total), ha="center", va="bottom",
                    bbox=dict(facecolor="white", edgecolor="none", pad=.35))
    fig.legend(handles=[Patch(color=blue, label="QIP timeout with an optimal incumbent"),
                        Patch(color=grey, label="Other QIP outcomes")],
               loc="upper center", bbox_to_anchor=(.5,1.01), ncol=2, frameon=False,
               handlelength=1, handletextpad=.55, handleheight=.55, borderaxespad=0)
    fig.savefig(output / "fig10.pdf", metadata={"CreationDate": None})
    plt.close(fig)


if __name__ == "__main__":
    main()
