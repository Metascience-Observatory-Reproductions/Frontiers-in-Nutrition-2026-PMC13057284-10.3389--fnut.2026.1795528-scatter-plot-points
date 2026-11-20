"""Read the plotted dots of Figure 2B (page 9) and Figure 4A,B (page 11) out of the article PDF and
convert them to axis units.

Needs PyMuPDF (`pip install pymupdf`) and the article PDF saved as
sources/10.3389--fnut.2026.1795528.pdf (open access, not redistributed with this repository).
Writes the two CSV files that every other script of this repository reads:

  axes.csv     the tick marks of each plot axis (PDF coordinate in pt, tick label)
  <name>.csv   one row per plotted dot: figure, group, dot number, drawing order, PDF x and y
               coordinates (pt) and the values read off the two axes

How it works (all coordinates are PyMuPDF `page.get_drawings()` values, in pt):
  * Figure 2B (page 9): every dot is a filled circle (four Bezier curves, 4.2 pt or 4.7 pt wide)
    drawn under an outline circle. The dot colour gives the group. Tick marks are small filled
    triangles; their labels are real text on the page, and each tick takes the nearest label.
  * Figure 4A,B (page 11): every dot is an outline circle (eight Bezier curves, black, 5.4 pt wide in
    panel A and 5.5 pt in panel B); the fill circle inside it is drawn separately and is not used for
    the position. Each panel draws its 27 Mediterranean-diet dots first and its 28 control dots next.
    The fill colour of the nearest fill circle is read as a cross-check. Tick marks are the short
    segments of the two axis paths; their labels are vector glyphs, not text, so they are typed in
    below (-1..4 and -2..7 in panel A, -1..3 and -2..7 in panel B, as printed in the figure).
  * A dot's centre is the centre of its bounding box. value = a + b * pt is fitted by least squares
    over the ticks of the axis (the largest tick residual is printed).

Run:  python extract_figure_points.py
"""

import csv
import re
import sys
from pathlib import Path

import fitz  # PyMuPDF
import numpy as np

HERE = Path(__file__).resolve().parent
PDF = HERE / "sources" / "10.3389--fnut.2026.1795528.pdf"
OUT = HERE / "Frontiers-in-Nutrition-2026-PMC13057284-10.3389--fnut.2026.1795528-scatter-plot-points.csv"
AXES = HERE / "axes.csv"

# Figure 2B: dot fill colour -> group (27 or 28 dots each), in the order the groups are drawn
FIG2B_GROUPS = [((0.7, 0.85, 1.0), "MD baseline"), ((0.82, 0.82, 0.82), "Control baseline"),
                ((0.1, 0.3, 0.7), "MD week 12"), ((0.35, 0.35, 0.35), "Control week 12")]
# Figure 4: panel -> (outline width, x tick labels, y tick labels)
FIG4 = {"Figure 4A": (5.4, [-1, 0, 1, 2, 3, 4], list(range(-2, 8))),
        "Figure 4B": (5.5, [-1, 0, 1, 2, 3], list(range(-2, 8)))}
N_MD, N_CTL = 27, 28


def rect_center(r):
    return (r.x0 + r.x1) / 2, (r.y0 + r.y1) / 2


def circles(page, ops, lo, hi):
    """Filled circles of the page: (draw order, centre x, centre y, width, fill colour)."""
    out = []
    for order, d in enumerate(page.get_drawings(extended=True)):
        if d.get("type") != "f" or "rect" not in d:
            continue
        r = d["rect"]
        if "".join(it[0] for it in d["items"]) == ops and lo < r.width < hi and abs(r.width - r.height) < 0.05:
            out.append((order, *rect_center(r), r.width, tuple(round(float(v), 3) for v in d["fill"])))
    return out


def fit_axis(pts, labels, name, axes_rows):
    pts = sorted(pts)
    assert len(pts) == len(labels), (name, len(pts), len(labels))
    b, a = np.polyfit(pts, labels, 1)       # value = a + b * pt
    resid = np.abs(a + b * np.array(pts) - np.array(labels)).max()
    print(f"{name}: {len(pts)} ticks, value = {a:.5f} + {b:.7f} * pt, largest tick residual {resid:.2e}")
    for p, v in zip(pts, labels):
        axes_rows.append({"axis": name, "tick_pt": f"{p:.4f}", "tick_label": f"{v:g}"})
    return a, b


def fig2b(doc, rows, axes_rows):
    page = doc[8]
    words = [(w[4], (w[0] + w[2]) / 2, (w[1] + w[3]) / 2) for w in page.get_text("words")
             if re.fullmatch(r"-?\d+(\.\d+)?", w[4])]
    xt, yt = [], []
    for d in page.get_drawings(extended=True):
        if d.get("type") != "f" or "rect" not in d or "".join(i[0] for i in d["items"]) != "lll":
            continue
        r = d["rect"]
        if abs(r.height - 3.0) < 0.05 and abs(r.width - 1.0) < 0.05 and 240 < r.y0 < 255:   # x axis, bottom
            xt.append(rect_center(r)[0])
        if abs(r.width - 3.0) < 0.05 and abs(r.height - 1.0) < 0.05 and abs(r.x0 - 316.5) < 1:   # y axis, left
            yt.append(rect_center(r)[1])
    xl = [float(min((w for w in words if abs(w[2] - 255.7) < 3), key=lambda w: abs(w[1] - p))[0]) for p in sorted(xt)]
    yl = [float(min((w for w in words if abs(w[1] - 310) < 8), key=lambda w: abs(w[2] - p))[0]) for p in sorted(yt)]
    ax, bx = fit_axis(xt, xl, "Figure 2B x (PC1)", axes_rows)
    ay, by = fit_axis(yt, yl, "Figure 2B y (PC2)", axes_rows)
    dots = circles(page, "cccc", 4.0, 4.9)
    for colour, group in FIG2B_GROUPS:
        g = [d for d in dots if all(abs(c - k) < 0.02 for c, k in zip(d[4], colour))]
        for i, (order, x, y, _, _) in enumerate(g, 1):
            rows.append({"figure": "Figure 2B", "group": group, "dot": i, "draw_order": order, "x_pt": x, "y_pt": y,
                         "x_value": ax + bx * x, "y_value": ay + by * y})
        print(f"Figure 2B {group}: {len(g)} dots")


def axis_ticks(page, horizontal, x_min):
    """Tick coordinates of the axis path of a plot: the stroked path whose first segment is the axis."""
    found = []
    for d in page.get_drawings(extended=True):
        if d.get("type") != "s" or "rect" not in d or len(d["items"]) < 5 or d["rect"].y0 < 70:
            continue
        if not all(i[0] == "l" for i in d["items"]):
            continue
        p0, p1 = d["items"][0][1], d["items"][0][2]
        if horizontal and abs(p0.y - p1.y) < 1e-6 and p1.x - p0.x > 50:
            found.append(sorted(i[1].x for i in d["items"][1:]))
        if not horizontal and abs(p0.x - p1.x) < 1e-6 and abs(p0.y - p1.y) > 50:
            found.append(sorted((i[1].y for i in d["items"][1:]), reverse=True))
    return [f for f in found if f[0] > x_min] if horizontal else found


def fig4(doc, rows, axes_rows):
    page = doc[10]
    edges = circles(page, "cccccccc", 5.3, 5.6)
    edges = [e for e in edges if e[4] == (0.0, 0.0, 0.0)]
    fills = [c for ops in ("cccc", "cccccc") for c in circles(page, ops, 3.0, 5.3) if c[4][0] != 0.0]
    xaxes = axis_ticks(page, True, 0)       # panel A, then panel B
    yaxes = axis_ticks(page, False, 0)
    for k, (fig, (width, xlab, ylab)) in enumerate(FIG4.items()):
        ax, bx = fit_axis(xaxes[k], xlab, f"{fig} x (change in plasma {'propionate' if k == 0 else 'butyrate'})", axes_rows)
        ay, by = fit_axis(yaxes[k], list(reversed(ylab)), f"{fig} y (change in VO2max)", axes_rows)
        e = [d for d in edges if abs(d[3] - width) < 0.06]
        assert len(e) == N_MD + N_CTL, (fig, len(e))
        agree = clash = 0
        for i, (order, x, y, _, _) in enumerate(e):
            group = "MD" if i < N_MD else "Control"
            near = [f for f in fills if abs(f[1] - x) < 0.3 and abs(f[2] - y) < 0.3]
            if near:
                blue = near[0][4][2] - near[0][4][0] > 0.1
                agree += blue == (group == "MD")
                clash += blue != (group == "MD")
            n = i + 1 if i < N_MD else i + 1 - N_MD
            rows.append({"figure": fig, "group": group, "dot": n, "draw_order": order, "x_pt": x, "y_pt": y,
                         "x_value": ax + bx * x, "y_value": ay + by * y})
        print(f"{fig}: {N_MD} Mediterranean-diet dots then {N_CTL} control dots in drawing order; "
              f"fill colour agrees for {agree} dots, contradicts for {clash}")


def main():
    if not PDF.exists():
        sys.exit(f"missing {PDF}: save the open-access article PDF there first")
    doc = fitz.open(str(PDF))
    rows, axes_rows = [], []
    fig2b(doc, rows, axes_rows)
    fig4(doc, rows, axes_rows)
    fields = ["figure", "group", "dot", "draw_order", "x_pt", "y_pt", "x_value", "y_value"]
    with open(OUT, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        for r in rows:
            w.writerow({k: (f"{v:.5f}" if k in ("x_pt", "y_pt") else f"{v:.6f}" if k in ("x_value", "y_value") else v)
                        for k, v in r.items()})
    with open(AXES, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["axis", "tick_pt", "tick_label"])
        w.writeheader()
        w.writerows(axes_rows)
    print(f"wrote {OUT.name}: {len(rows)} dots; wrote {AXES.name}")


if __name__ == "__main__":
    main()
