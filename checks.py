"""Consistency checks that need no generator beyond the recipe in replay.py: the PDF reading, how
exactly the dots sit on round constants, controls (other start positions and seeds), the figures'
own statistics recomputed from the plotted dots, and the screen's replay kit against this repository.

Needs the files written by extract_figure_points.py (the points CSV and axes.csv), and scipy.
Run:  python checks.py
"""

import csv
import math
from pathlib import Path

import numpy as np
from scipy import stats

from replay import FIG4B_START, FIGURES, POINTS, TOL_PT, matlab_randn

HERE = Path(__file__).resolve().parent
rows = list(csv.DictReader(open(POINTS, encoding="utf-8")))
ENDS = {"Figure 4A": ((150.783, 213.97), (256.015, 160.293)),       # end points of the drawn regression line (pt),
        "Figure 4B": ((330.073, 218.941), (446.78, 171.131))}       # read from the page-11 vector path
PAPER = {"Figure 4A": (0.38, 0.004), "Figure 4B": (0.42, 0.001)}      # printed r_s, p


def col(fig, grp, k):
    return np.array([float(r[k]) for r in rows if r["figure"] == fig and (grp is None or r["group"] == grp)])


def scale(fig, ax):
    """axis units per pt (the value is exactly linear in the PDF coordinate)"""
    return np.polyfit(col(fig, None, f"{ax}_pt"), col(fig, None, f"{ax}_value"), 1)


def start_of(fig, grp):
    seed, groups = FIGURES[fig]
    pos = FIG4B_START if fig == "Figure 4B" else 0
    for g in groups:
        if g[0] == grp:
            return pos
        pos += 2 * g[1]


def window_hits(fig, grp, z, s):
    """dots of the group whose x and y are both within tolerance of the recipe's constants at stream start s"""
    _, groups = FIGURES[fig]
    g = next(g for g in groups if g[0] == grp)
    _, n, mx, sx, my, sy, r = g
    z1, z2 = z[s:s + n], z[s + n:s + 2 * n]
    hx = np.abs(col(fig, grp, "x_value") - (mx + sx * z1)) <= TOL_PT * abs(scale(fig, "x")[0])
    hy = np.abs(col(fig, grp, "y_value") - (my + sy * (r * z1 + math.sqrt(1 - r * r) * z2))) <= TOL_PT * abs(scale(fig, "y")[0])
    return int(hx.sum()), int(hy.sum())


print("1. Reading the PDF")
axes = {}
for r in csv.DictReader(open(HERE / "axes.csv")):
    axes.setdefault(r["axis"], []).append((float(r["tick_pt"]), float(r["tick_label"])))
res = []
for name, t in axes.items():
    p = np.polyfit(*zip(*t), 1)
    res.append(np.abs(np.polyval(p, [a for a, _ in t]) - [b for _, b in t]).max())
sizes = {}
for r in rows:
    sizes.setdefault((r["figure"], r["group"]), 0)
    sizes[(r["figure"], r["group"])] += 1
print(f"   {len(rows)} dots in {len(sizes)} groups ({', '.join(f'{f} {g}: {n}' for (f, g), n in sizes.items())}); "
      f"{len(axes)} axes, largest tick residual {max(res):.2e} axis units")

print("2. Unconstrained fit of each group to its draws (value = a + b1*z1 + b2*z2) against the recipe's constants")
worst = 0.0
for fig, (seed, groups) in FIGURES.items():
    z = matlab_randn(220, seed)
    for g, n, mx, sx, my, sy, r in groups:
        s = start_of(fig, g)
        A = np.column_stack([np.ones(n), z[s:s + n], z[s + n:s + 2 * n]])
        cx = np.linalg.lstsq(A, col(fig, g, "x_value"), rcond=None)[0]
        cy = np.linalg.lstsq(A, col(fig, g, "y_value"), rcond=None)[0]
        sdy = math.hypot(cy[1], cy[2])
        dev = max(abs(cx[0] - mx), abs(cx[1] - sx), abs(cx[2]), abs(cy[0] - my), abs(sdy - sy), abs(cy[1] / sdy - r))
        worst = max(worst, dev)
        print(f"   {fig} {g:<16} x = {cx[0]:.4f} + {cx[1]:.4f} z1;  y = {cy[0]:.4f} + {sdy:.4f} (r z1 + sqrt(1-r^2) z2), r = {cy[1] / sdy:.4f}")
print(f"   largest distance from the recipe's constants (all two decimals): {worst:.5f}")

print("3. Controls: the same constants at other stream start positions and other seeds")
for fig, (seed, groups) in FIGURES.items():
    z = matlab_randn(3000, seed)
    for g, n, *_ in groups:
        s0 = start_of(fig, g)
        at = window_hits(fig, g, z, s0)
        best = max((max(window_hits(fig, g, z, s)) for s in range(0, 3000 - 2 * n) if s != s0), default=0)
        print(f"   {fig} {g:<16} dots with x / y within tolerance at the recipe's start {s0}: {at[0]} / {at[1]} of {n}; "
              f"most (x or y) at any other start 0-2999 of seed {seed}: {best}")
bestseed = 0
for seed in range(0, 1000):
    for fig, (fs, groups) in FIGURES.items():
        if seed == fs:
            continue
        z = matlab_randn(220, seed)
        for g, *_ in groups:
            bestseed = max(bestseed, max(window_hits(fig, g, z, start_of(fig, g))))
print(f"   same starts and constants under seeds 0-999 other than the figure's own: most dots (x or y) of a group within tolerance: {bestseed}")

print("4. The figures' own statistics, recomputed from the plotted dots")
for fig in ("Figure 4A", "Figure 4B"):
    x, y = col(fig, None, "x_value"), col(fig, None, "y_value")
    rho, p = stats.spearmanr(x, y)
    print(f"   {fig}: Spearman r_s of the {len(x)} dots = {rho:.3f}, p = {p:.4f}; printed r_s = {PAPER[fig][0]}, p = {PAPER[fig][1]}")
    (p0, p1) = ENDS[fig]
    px, py = scale(fig, "x"), scale(fig, "y")
    x0, x1 = np.polyval(px, [p0[0], p1[0]])
    y0, y1 = np.polyval(py, [p0[1], p1[1]])
    slope = (y1 - y0) / (x1 - x0)
    s2, i2 = np.polyfit(x, y, 1)
    print(f"   {fig}: drawn regression line y = {y0 - slope * x0:.4f} + {slope:.4f} x; least-squares line of the dots y = {i2:.4f} + {s2:.4f} x")
    ym, yc = col(fig, "MD", "y_value"), col(fig, "Control", "y_value")
    sp = math.sqrt((26 * ym.var(ddof=1) + 27 * yc.var(ddof=1)) / 53)
    print(f"   {fig}: change in VO2max, MD {ym.mean():.2f} +- {ym.std(ddof=1):.2f}, control {yc.mean():.2f} +- {yc.std(ddof=1):.2f} "
          f"(paper: 2.4 +- 1.6 and 1.3 +- 1.4); Cohen's d {(ym.mean() - yc.mean()) / sp:.2f} (paper: 0.73)")
    xm, xc = col(fig, "MD", "x_value"), col(fig, "Control", "x_value")
    g = np.r_[np.ones(len(xm)), np.zeros(len(xc))]
    co = np.linalg.lstsq(np.column_stack([np.ones(len(x)), g, x]), y, rcond=None)[0]
    print(f"   {fig}: mediation paths from the dots (paper, propionate: a 0.62, b 0.42, c 1.12, c' 0.86, a*b 0.26): "
          f"a {xm.mean() - xc.mean():.2f}, b {co[2]:.2f}, c {ym.mean() - yc.mean():.2f}, c' {co[1]:.2f}, a*b {(xm.mean() - xc.mean()) * co[2]:.2f}")
sp_ = math.sqrt((26 * 1.6 ** 2 + 27 * 1.4 ** 2) / 53)
print(f"   Cohen's d computed from the recipe's constants (2.4 +- 1.6 vs 1.3 +- 1.4, n = 27 and 28): {(2.4 - 1.3) / sp_:.2f}")

print("5. The same participants in Figures 4A and 4B (both panels plot each person's change in VO2max on the y axis)")
for grp in ("MD", "Control"):
    a, b = col("Figure 4A", grp, "y_value"), col("Figure 4B", grp, "y_value")
    print(f"   {grp} ({len(a)} people): mean change {a.mean():.2f} in 4A, {b.mean():.2f} in 4B; "
          f"largest difference between the two panels' sorted values {np.abs(np.sort(a) - np.sort(b)).max():.2f}; "
          f"values equal within 0.01 after sorting for {int((np.abs(np.sort(a) - np.sort(b)) < 0.01).sum())} of {len(a)}")

print("6. Figure 2B coordinates of all 110 samples (a classical PCoA is centred: each axis has mean 0 and the axes are uncorrelated)")
x, y = col("Figure 2B", None, "x_value"), col("Figure 2B", None, "y_value")
print(f"   mean PC1 {x.mean():.3f} (SD {x.std(ddof=1):.3f}, standard error {x.std(ddof=1) / math.sqrt(len(x)):.3f}); "
      f"mean PC2 {y.mean():.3f} (SD {y.std(ddof=1):.3f}); Pearson r(PC1, PC2) = {np.corrcoef(x, y)[0, 1]:.3f}")

print("7. The screen's replay kit against this repository")
kit = HERE / "rngdetect_replay_kit" / "published_values.csv"
if kit.exists():
    kv = [(r["block"], float(r["published"])) for r in csv.DictReader(open(kit)) if r["claimed"] == "1"]
    xs = {"p9": np.sort(col("Figure 2B", None, "x_pt")), "p11": np.sort(np.r_[col("Figure 4A", None, "x_pt"), col("Figure 4B", None, "x_pt")])}
    found = 0
    for blk, v in kv:
        pool = xs["p9"] if blk.startswith("F2") else xs["p11"]
        found += bool(np.abs(pool - v).min() < 0.001)
    print(f"   {len(kv)} claimed kit coordinates (x axes of both pages); {found} equal an extracted x coordinate within 0.001 pt")
else:
    print("   (rngdetect_replay_kit/ is added after the repository is built; nothing to compare yet)")
