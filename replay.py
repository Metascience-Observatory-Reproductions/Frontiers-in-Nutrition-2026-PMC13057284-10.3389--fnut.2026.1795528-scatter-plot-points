"""Regenerate the plotted dots of Figure 2B and Figure 4A,B of Lu et al. (2026), Frontiers in Nutrition
13: 1795528, from MATLAB's randn (seeds 123 and 456), and compare them with the dots read from the PDF.

NumPy only. MATLAB's `randn` is rebuilt from the Mersenne Twister words (see `matlab_randn`).
Reads the points CSV written by extract_figure_points.py, writes compare.csv, and exits non-zero unless
every dot coordinate is within TOL_PT (0.003 pt, a few times the resolution of a PDF coordinate) of the generated one.

Run:  python replay.py
"""

import csv
import math
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
POINTS = HERE / "Frontiers-in-Nutrition-2026-PMC13057284-10.3389--fnut.2026.1795528-scatter-plot-points.csv"
TOL_PT = 0.003

# ---- the generating program: one stream per figure, groups drawn in the order of the stream ----------
# (group, n, x mean, x sd, y mean, y sd, correlation r of y with x); per group the stream gives n draws
# for x, then n draws for the noise term of y:   x = mx + sx*z1;  y = my + sy*(r*z1 + sqrt(1 - r^2)*z2)
FIGURES = {
    "Figure 2B": (123, [("MD baseline", 27, 0.05, 0.15, 0.02, 0.12, 0.0),
                        ("Control baseline", 28, 0.03, 0.14, 0.01, 0.13, 0.0),
                        ("MD week 12", 27, 0.38, 0.11, 0.10, 0.09, 0.0),
                        ("Control week 12", 28, 0.07, 0.13, 0.04, 0.12, 0.0)]),
    "Figure 4A": (456, [("MD", 27, 1.6, 0.9, 2.4, 1.6, 0.42),
                        ("Control", 28, 0.2, 0.5, 1.3, 1.4, 0.10)]),
    "Figure 4B": (456, [("MD", 27, 1.1, 0.6, 2.4, 1.6, 0.46),
                        ("Control", 28, 0.2, 0.35, 1.3, 1.4, 0.08)]),
}
FIG4B_START = 110        # Figure 4B continues the stream of Figure 4A (both use seed 456; 2 * (27 + 28) draws each)

# ---- MATLAB randn (ziggurat on MT19937) -------------------------------------------------------------
R_TAIL = 3.6541528853610088        # start of the tail (Marsaglia & Tsang, 256 layers)


def _ziggurat_tables():
    M = 2.0 ** 52
    v = R_TAIL * math.exp(-R_TAIL ** 2 / 2) + math.sqrt(math.pi / 2) * math.erfc(R_TAIL / math.sqrt(2))
    w, k, f = [0.0] * 256, [0.0] * 256, [0.0] * 256
    x1 = R_TAIL
    w[255], f[255] = x1 / M, math.exp(-0.5 * x1 * x1)
    k[0], w[0], f[0] = int(x1 * f[255] / v * M), v / f[255] / M, 1.0
    for i in range(254, 0, -1):
        x = math.sqrt(-2 * math.log(v / x1 + f[i + 1]))
        k[i + 1], w[i], f[i] = int(x / x1 * M), x / M, math.exp(-0.5 * x * x)
        x1 = x
    k[1] = 0.0
    return w, k, f


def matlab_randn(n, seed):
    """The first n draws of MATLAB's randn after rng(seed). Per draw: two 32-bit words a, b;
    layer = (b >> 24) + 1 mod 256; mantissa = ((a >> 3) << 24 | b & 0xFFFFFF) - 2**52 (53 bits, signed);
    accepted when below the layer's bound, else a wedge test with one 53-bit uniform (two words) or,
    in the base layer, the tail algorithm (two uniforms per try)."""
    w, k, f = _ziggurat_tables()
    words = np.random.RandomState(seed).randint(0, 2 ** 32, size=int(n * 2.4) + 400, dtype=np.uint32)
    words = [int(x) for x in words]
    pos = 0

    def nxt():
        nonlocal pos
        pos += 1
        return words[pos - 1]

    def u53():
        a, b = nxt() >> 5, nxt() >> 6
        return (a * 67108864.0 + b) / 9007199254740992.0

    out = np.empty(n)
    for j in range(n):
        while True:
            a, b = nxt(), nxt()
            layer = ((b >> 24) + 1) & 255
            q = (((a >> 3) << 24) | (b & 0xFFFFFF)) - 2 ** 52
            x = q * w[layer]
            if abs(q) < k[layer]:
                break
            if layer == 0:                                   # tail
                while True:
                    xx, yy = -math.log(u53()) / R_TAIL, -math.log(u53())
                    if yy + yy >= xx * xx:
                        break
                x = (R_TAIL + xx) if q > 0 else -(R_TAIL + xx)
                break
            if f[layer] + u53() * (f[layer - 1] - f[layer]) < math.exp(-0.5 * x * x):
                break
        out[j] = x
    return out


def generate():
    """{figure: {group: (stream position of the x draws, x, y)}} for every group of every figure."""
    out = {}
    z_by_seed = {s: matlab_randn(220, s) for s in {s for s, _ in FIGURES.values()}}
    for fig, (seed, groups) in FIGURES.items():
        z, pos = z_by_seed[seed], FIG4B_START if fig == "Figure 4B" else 0
        out[fig] = {}
        for g, n, mx, sx, my, sy, r in groups:
            z1, z2 = z[pos:pos + n], z[pos + n:pos + 2 * n]
            out[fig][g] = (pos, mx + sx * z1, my + sy * (r * z1 + math.sqrt(1 - r * r) * z2))
            pos += 2 * n
    return out


def main():
    rows = list(csv.DictReader(open(POINTS, encoding="utf-8")))
    gen = generate()
    out, n_ok, n_all, worst = [], 0, 0, 0.0
    for fig in FIGURES:
        pts = [r for r in rows if r["figure"] == fig]
        # axis units per pt, from the extraction's own calibration (value is exactly linear in pt)
        sx = np.polyfit([float(r["x_pt"]) for r in pts], [float(r["x_value"]) for r in pts], 1)[0]
        sy = np.polyfit([float(r["y_pt"]) for r in pts], [float(r["y_value"]) for r in pts], 1)[0]
        for g, (pos, gx, gy) in gen[fig].items():
            grp = [r for r in pts if r["group"] == g]
            assert len(grp) == len(gx), (fig, g, len(grp), len(gx))
            n = len(gx)
            for i, r in enumerate(grp):
                row = {"figure": fig, "group": g, "dot": r["dot"], "x_draw": pos + i, "y_draw": pos + n + i}
                for ax, pub, gv, sc in (("x", float(r["x_value"]), gx[i], sx), ("y", float(r["y_value"]), gy[i], sy)):
                    d = pub - gv
                    row.update({f"{ax}_published": r[f"{ax}_value"], f"{ax}_generated": repr(float(gv)),
                                f"{ax}_diff": "0" if d == 0 else f"{d:.2e}"})
                    n_all += 1
                    n_ok += abs(d) <= TOL_PT * abs(sc)
                    worst = max(worst, abs(d) / abs(sc))
                out.append(row)
    with open(HERE / "compare.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(out[0]))
        w.writeheader()
        w.writerows(out)
    print(f"largest |published - generated| = {worst:.5f} pt (tolerance {TOL_PT} pt)")
    print(f"{n_ok} of {n_all} plotted coordinates ({len(out)} dots, Figures 2B, 4A, 4B) within {TOL_PT} pt "
          f"of MATLAB randn draws (rng(123), rng(456))")
    sys.exit(0 if n_ok == n_all else 1)


if __name__ == "__main__":
    main()
