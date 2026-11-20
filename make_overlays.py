"""Overlay the generated values on Figure 2B and Figure 4A, 4B of the article PDF.

For each panel: left, the figure as published; right, the same figure with
  - every dot that replay.py reproduces (both coordinates) circled in red,
  - the generated value (x and y of the recipe) drawn as a black cross, converted to the page with the
    same axis calibration as the extraction,
  - dots that are not reproduced circled in grey (none, when replay.py passes),
  - each group labelled with its stream positions and constants.

Writes overlays/figure_2B_overlay.png, figure_4A_overlay.png, figure_4B_overlay.png and one close-up of
a group of Figure 2B (figure_2B_zoom_md_week_12.png).
Needs PyMuPDF, NumPy and matplotlib. Run replay.py first: it writes compare.csv.
"""
import csv
import re
from pathlib import Path

import fitz
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np
from matplotlib.lines import Line2D

HERE = Path(__file__).resolve().parent
PDF = HERE / "sources" / "10.3389--fnut.2026.1795528.pdf"
DOTS = HERE / "Frontiers-in-Nutrition-2026-PMC13057284-10.3389--fnut.2026.1795528-scatter-plot-points.csv"
OUT = HERE / "overlays"
ZOOM = 6          # render scale (pixels per pt)
TOL_PT = 0.003    # same tolerance as replay.py

# figure -> (page, crop rectangle in pt, generator label, label text per group, label anchor offset (pt))
FIGS = {
    "Figure 2B": (9, (296, 84, 530, 282), "MATLAB rng(123); randn()", {
        "MD baseline": "draws 0-53: x 0.05 + 0.15 z, y 0.02 + 0.12 z",
        "Control baseline": "draws 54-109: x 0.03 + 0.14 z, y 0.01 + 0.13 z",
        "MD week 12": "draws 110-163: x 0.38 + 0.11 z, y 0.10 + 0.09 z",
        "Control week 12": "draws 164-219: x 0.07 + 0.13 z, y 0.04 + 0.12 z"}),
    "Figure 4A": (11, (100, 72, 294, 292), "MATLAB rng(456); randn()", {
        "MD": "draws 0-53, x 1.6 + 0.9 z, y 2.4 + 1.6 (0.42 z + 0.91 z')",
        "Control": "draws 54-109, x 0.2 + 0.5 z, y 1.3 + 1.4 (0.10 z + 0.99 z')"}),
    "Figure 4B": (11, (301, 72, 500, 292), "MATLAB rng(456); randn()", {
        "MD": "draws 110-163, x 1.1 + 0.6 z, y 2.4 + 1.6 (0.46 z + 0.89 z')",
        "Control": "draws 164-219, x 0.2 + 0.35 z, y 1.3 + 1.4 (0.08 z + 1.00 z')"}),
}


def render(page, clip):
    pix = page.get_pixmap(matrix=fitz.Matrix(ZOOM, ZOOM), clip=clip)
    return np.frombuffer(pix.samples, np.uint8).reshape(pix.h, pix.w, pix.n)[..., :3]


def main():
    OUT.mkdir(exist_ok=True)
    comp = {(r["figure"], r["group"], int(r["dot"])): r for r in csv.DictReader(open(HERE / "compare.csv"))}
    pts = list(csv.DictReader(open(DOTS)))
    doc = fitz.open(PDF)
    for fig, (pno, box, gen_label, labels) in FIGS.items():
        d = [r for r in pts if r["figure"] == fig]
        x_pt, y_pt = np.array([float(r["x_pt"]) for r in d]), np.array([float(r["y_pt"]) for r in d])
        # value = a + b * pt for each axis (exact), so the generated value sits at pt = (value - a) / b
        bx, ax_ = np.polyfit(x_pt, [float(r["x_value"]) for r in d], 1)
        by, ay = np.polyfit(y_pt, [float(r["y_value"]) for r in d], 1)
        gx, gy, ok = [], [], []
        for r in d:
            c = comp[(fig, r["group"], int(r["dot"]))]
            dx, dy = abs(float(c["x_diff"])) / abs(bx), abs(float(c["y_diff"])) / abs(by)
            ok.append(dx <= TOL_PT and dy <= TOL_PT)
            gx.append((float(c["x_generated"]) - ax_) / bx)
            gy.append((float(c["y_generated"]) - ay) / by)
        gx, gy, ok = np.array(gx), np.array(gy), np.array(ok)
        worst_pt = max(np.max(np.abs(gx - x_pt)), np.max(np.abs(gy - y_pt)))

        page = doc[pno - 1]
        clip = fitz.Rect(*box)
        img = render(page, clip)
        ext = [clip.x0, clip.x1, clip.y1, clip.y0]
        w_in, h_in = clip.width * ZOOM / 200, clip.height * ZOOM / 200
        extra = (8 + 12 * len(labels)) * ZOOM / 200 + 0.45          # room for the labels and the legend
        H = h_in + 0.5 + extra
        fg, axes = plt.subplots(1, 2, figsize=(2 * w_in + 0.2, H), dpi=200)
        for ax in axes:
            ax.imshow(img, extent=ext, interpolation="lanczos")
            ax.set_xlim(clip.x0, clip.x1)
            ax.set_ylim(clip.y1, clip.y0)
            ax.axis("off")
        n_ok = int(ok.sum())
        axes[0].set_title(f"{fig} as published", fontsize=12)
        axes[1].set_title(f"{fig}: {n_ok} of {len(d)} dots reproduced by {gen_label}", fontsize=12)
        ax = axes[1]
        ax.scatter(x_pt[~ok], y_pt[~ok], s=85, facecolors="none", edgecolors="0.55", linewidths=1.0)
        ax.scatter(x_pt[ok], y_pt[ok], s=85, facecolors="none", edgecolors="#d62728", linewidths=1.1)
        ax.scatter(gx[ok], gy[ok], s=36, marker="+", color="black", linewidths=0.9)
        # one label per group, under the plot's x axis
        for k, (g, text) in enumerate(labels.items()):
            ax.text(clip.x0 + 4, clip.y1 + 6 + 12 * k, f"{g}: {text}", fontsize=9, color="#d62728", va="top",
                    ha="left", clip_on=False)
        handles = [Line2D([], [], ls="", marker="o", mfc="none", mec="#d62728", ms=8, label="published dot, reproduced"),
                   Line2D([], [], ls="", marker="+", color="black", ms=7, label="generated value (x and y)"),
                   Line2D([], [], ls="", marker="o", mfc="none", mec="0.55", ms=8, label="published dot, not reproduced")]
        fg.legend(handles=handles, loc="lower left", ncol=3, fontsize=9, frameon=False, bbox_to_anchor=(0.01, 0.0))
        fg.text(0.99, 0.015, f"largest |published - generated| in this figure: {worst_pt:.4f} pt on the page",
                ha="right", fontsize=8.5, color="0.3")
        fg.subplots_adjust(left=0.005, right=0.995, top=1 - 0.45 / H, bottom=extra / H, wspace=0.03)
        name = f"figure_{fig.split()[1]}_overlay.png"
        fg.savefig(OUT / name)
        plt.close(fg)
        print(f"{name}: {n_ok} of {len(d)} dots; largest difference {worst_pt:.4f} pt")

        if fig == "Figure 2B":              # close-up of the densest group
            g = "MD week 12"
            sel = np.array([r["group"] == g for r in d])
            zc = fitz.Rect(x_pt[sel].min() - 8, y_pt[sel].min() - 8, x_pt[sel].max() + 8, y_pt[sel].max() + 8)
            zi = render(page, zc)
            fz, axz = plt.subplots(figsize=(5.2, 5.2 * zc.height / zc.width + 0.7), dpi=220)
            axz.imshow(zi, extent=[zc.x0, zc.x1, zc.y1, zc.y0], interpolation="lanczos")
            axz.scatter(x_pt[sel], y_pt[sel], s=260, facecolors="none", edgecolors="#d62728", linewidths=1.1)
            axz.scatter(gx[sel], gy[sel], s=150, marker="+", color="black", linewidths=1.0)
            axz.set_xlim(zc.x0, zc.x1)
            axz.set_ylim(zc.y1, zc.y0)
            axz.axis("off")
            axz.set_title("Figure 2B, MD week 12 (close-up): red ring = published dot,\n"
                          "black + = x 0.38 + 0.11 z, y 0.10 + 0.09 z of rng(123) draws 110-163", fontsize=8)
            fz.tight_layout()
            fz.savefig(OUT / "figure_2B_zoom_md_week_12.png")
            plt.close(fz)
    print("wrote", sorted(p.name for p in OUT.glob("*.png")))


if __name__ == "__main__":
    main()
