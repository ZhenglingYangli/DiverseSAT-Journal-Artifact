"""Plot the paired proof times in Figure 12 from output/fig12.csv."""
import csv
import logging
import math
import random
from pathlib import Path

import matplotlib as mpl
from matplotlib.figure import Figure
from matplotlib.patches import Circle, Polygon, Rectangle

OUT = Path(__file__).resolve().parent / "output"
SOLVERS = ("CPLEX", "MaxHS", "UWrMaxSAT", "WMaxCDCL S6", "EvalMaxRes")
COLORS = ("#006BA6", "#D45710", "#007D65", "#82499E", "#9A6B00")
SHAPES = (None, [(0, 1.37), (-1.21, -.90), (1.21, -.90)],
          [(-.87, -.87), (-.87, .87), (.87, .87), (.87, -.87)],
          [(0, 1.32), (-1.04, 0), (0, -1.32), (1.04, 0)],
          [(-1.18, .92), (1.18, .92), (0, -1.28)])
W, H, SIDE = 388.54, 254, 156


def read_pairs():
    path = OUT / "fig12.csv"
    if not path.is_file():
        raise SystemExit("Run python results/reproduce.py first.")
    with path.open(encoding="utf-8", newline="") as f:
        rows = [(SOLVERS.index(r["solver"]), r["encoding"], r["formula"],
                 *(float(r[f"{order}_{k}"]) for k in (2, 10) for order in ("LEX", "DIAG")))
                for r in csv.DictReader(f)]
    assert len({r[:3] for r in rows}) == len(rows) == 413
    assert all(0 < t <= 7200 for r in rows for t in r[3:])
    assert all(r[3] != r[4] and r[5] != r[6] for r in rows)
    # Keep the same interleaved drawing order in both panels.
    rows.sort()
    random.Random(47).shuffle(rows)
    return rows


def plot(rows):
    fig = Figure(figsize=(W / 72, H / 72))
    ax = fig.add_axes([0, 0, 1, 1], xlim=(0, W), ylim=(0, H))
    ax.set_axis_off()

    def label(x, y, text, align="center", angle=0):
        ax.text(x, y, text, ha=align, va="center", rotation=angle,
                fontfamily="cmr10", fontsize=8.5)

    def line(x, y, u, v, color="#465363", width=.45, style="-"):
        ax.plot([x, u], [y, v], color=color, lw=width, ls=style,
                solid_capstyle="butt", zorder=0)

    def marker(x, y, i, r):
        shape = SHAPES[i]
        patch = (Polygon([(x + r*a, y + r*b) for a, b in shape])
                 if shape else Circle((x, y), r))
        patch.set(facecolor=COLORS[i], edgecolor="white", lw=.16, joinstyle="round")
        ax.add_patch(patch)

    # The two axes share a log scale; a constant offset represents a ratio.
    def pos(t):
        return SIDE * math.log(t / .004) / math.log(14000 / .004)

    y0 = 79.5
    for index, (k, x0) in enumerate(((2, 39.5), (10, 221.3))):
        j = 3 + 2 * index
        x1, y1 = x0 + SIDE, y0 + SIDE
        label(x0 + SIDE/2, 246.1, f"({'ab'[index]}) $k$ = {k}")
        label(x0 + SIDE/2, y0 - 20.2, "LEX time (s)")
        if not index:
            label(9, y0 + SIDE/2, "DIAG time (s)", angle=90)
        for power in range(-2, 5):
            x, y = x0 + pos(10**power), y0 + pos(10**power)
            tick = f"$10^{{{power}}}$" if power else "1"
            line(x, y0, x, y1, "#D9E0E6", .36)
            line(x0, y, x1, y, "#D9E0E6", .36)
            line(x, y0 - 2, x, y0)
            line(x0 - 2, y, x0, y)
            label(x, y0 - 8.5, tick)
            if not index:
                label(x0 - 4, y, tick, "right")
        ax.add_patch(Rectangle((x0, y0), SIDE, SIDE, fill=False, ec="#435363", lw=.47))
        line(x0, y0, x1, y1, "#232C34", .79)
        d = pos(2) - pos(1)
        line(x0, y0+d, x1-d, y1, "#64717C", .56, (0, (2, 1.6)))
        line(x0+d, y0, x1, y1-d, "#64717C", .56, (0, (2, 1.6)))
        for r in rows:
            marker(x0 + pos(r[j]), y0 + pos(r[j+1]), r[0], 1.31)
        wins = sum(r[j] < r[j+1] for r in rows)
        label(x0+7, y1-12, "LEX faster", "left")
        label(x0+7, y1-22, f"{wins} of {len(rows)}", "left")
        label(x1-7, y0+22, "DIAG faster", "right")
        label(x1-7, y0+12, f"{len(rows)-wins} of {len(rows)}", "right")

    for y in (49, 3.1):
        line(13, y, 381, y, "#748795", .5)
    line(13, 32.3, 381, 32.3, "#C3CDD2", .4)
    label(15, 40, "LEX faster", "left")
    label(15, 23.7, "$k$ = 2", "left")
    label(15, 10.7, "$k$ = 10", "left")
    for i, x in enumerate((92, 147, 208, 277.3, 347.8)):
        marker(x - (16.5, 18, 28.5, 28.5, 26.5)[i], 40, i, 2.45)
        label(x + 3, 40, SOLVERS[i].removesuffix(" S6"))
        group = [r for r in rows if r[0] == i]
        for j, y in ((3, 23.7), (5, 10.7)):
            wins = sum(r[j] < r[j+1] for r in group)
            label(x, y, f"{wins} / {len(group)}")
    fig.savefig(OUT / "fig12.pdf", metadata={"CreationDate": None, "ModDate": None})


if __name__ == "__main__":
    # The bundled Computer Modern fonts have pre-Unix file timestamps.
    logging.getLogger("fontTools.ttLib.tables._h_e_a_d").setLevel(logging.ERROR)
    with mpl.rc_context({"mathtext.fontset": "cm", "pdf.fonttype": 42,
                         "lines.scale_dashes": False, "axes.formatter.use_mathtext": True}):
        plot(read_pairs())
