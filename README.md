# Reproducing data in "Mediterranean diet enhances endurance training adaptation through gut microbiota-derived short-chain fatty acids" with a random number generator

**Summary**

- The positions of 220 plotted dots in two figures equal, to within 0.003 pt, values drawn with MATLAB's `randn`: the 110 PCoA points of Figure 2B (seed 123) and the 110 dots of Figure 4A and 4B (seed 456). Both coordinates of every dot are reproduced: 440 of 440 (`python replay.py`).
- Each group of dots is 27 or 28 consecutive draws for the x axis followed by as many for the y axis, as `mean + sd * z` with two-decimal constants (for example `0.38 + 0.11 z`). In Figure 4 the VO2max change is built from the x draws and a second draw with a stated correlation (0.42, 0.10, 0.46, 0.08).
- The paper presents the dots as measured data: "Each point represents an individual sample" (Figure 2 caption) and, for Figure 4, changes in plasma propionate and butyrate and "changes in maximal oxygen uptake (VO2max)". It never says they were simulated.
- The constants appear in the text as results: "a mean VO2max increase of 2.4 ± 1.6 mL/kg/min" (Mediterranean diet) and "1.3 ± 1.4" (control) are the recipe's means and SDs, but the plotted dots have means and SDs of 2.24 ± 1.83 and 1.56 ± 1.73 (Figure 4A). The Spearman correlations printed in Figure 4 (0.38 and 0.42) are not those of the dots (0.33 and 0.32).
- Figures 4A and 4B plot the same participants' VO2max change, yet the two panels' values differ by up to 1.49 and 1.66 ml/kg/min.

## Paper

Lu C, Liu C, Qin G, Song G. "Mediterranean diet enhances endurance training adaptation through gut microbiota-derived short-chain fatty acids". *Frontiers in Nutrition* 2026; 13: 1795528.
DOI: [10.3389/fnut.2026.1795528](https://doi.org/10.3389/fnut.2026.1795528) · Europe PMC: [PMC13057284](https://europepmc.org/article/PMC/PMC13057284)

## Dataset

A 12-week randomised trial of a Mediterranean diet (MD, n = 27 analysed) against a control diet (n = 28) in endurance athletes. The values are the dots of two vector figures in the article PDF (page 9 and page 11); the paper has no supplementary file.

- Figure 2B: "Principal coordinates analysis (PCoA) based on Bray–Curtis dissimilarity illustrating shifts in gut microbiota composition. Each point represents an individual sample". Four groups: MD baseline (27), control baseline (28), MD week 12 (27), control week 12 (28); x is PC1, y is PC2.
- Figure 4A,B: "Spearman correlations between changes in plasma propionate (left panel; rs = 0.38, p = 0.004) and butyrate (right panel; rs = 0.42, p = 0.001) concentrations and changes in maximal oxygen uptake (VO2max). Solid lines represent linear regression; shaded areas indicate 95% confidence intervals. Blue circles: Mediterranean diet group; gray circles: control group." Axes: Δ plasma propionate or butyrate (µmol/L) against Δ VO2max (ml/kg/min); 27 + 28 dots per panel.
- Methods: "Statistical analyses included R (version 4.3.1) and SPSS (version 28.0)." Bray–Curtis dissimilarities were "plotted using Principal Coordinates Analysis (PCoA)". The only randomness described is the allocation: "This allocation was made using a computer-generated random permuted block allocation with variable blocks of sizes four and six."
- Data availability statement: "The data presented in the study are deposited in the Zenodo repository, accession number 18846564 (DOI: 10.5281/zenodo.18846564)." That deposit was not downloaded here.

## Finding

```matlab
% Figure 2B (page 9): PC1 and PC2 of the 110 samples, one stream, seed 123.
% Groups in stream order: MD baseline, control baseline, MD week 12, control week 12.
rng(123);
n  = [27 28 27 28];
mx = [0.05 0.03 0.38 0.07];  sx = [0.15 0.14 0.11 0.13];
my = [0.02 0.01 0.10 0.04];  sy = [0.12 0.13 0.09 0.12];
fig2b = [];
for g = 1:4
  pc1 = mx(g) + sx(g) * randn(n(g), 1);
  pc2 = my(g) + sy(g) * randn(n(g), 1);
  fig2b = [fig2b; g * ones(n(g), 1), pc1, pc2];
end

% Figure 4A and 4B (page 11): change in plasma propionate / butyrate (x) and in VO2max (y), seed 456.
% Groups in stream order: panel A MD, panel A control, panel B MD, panel B control.
rng(456);
n  = [27 28 27 28];
mx = [1.6 0.2 1.1 0.2];   sx = [0.9 0.5 0.6 0.35];
my = [2.4 1.3 2.4 1.3];   sy = [1.6 1.4 1.6 1.4];
r  = [0.42 0.10 0.46 0.08];
fig4 = [];
for g = 1:4
  z1 = randn(n(g), 1);
  z2 = randn(n(g), 1);
  x = mx(g) + sx(g) * z1;
  y = my(g) + sy(g) * (r(g) * z1 + sqrt(1 - r(g)^2) * z2);
  fig4 = [fig4; g * ones(n(g), 1), x, y];
end
disp([size(fig2b) size(fig4)]);
```

- **Distribution and positions.** Normal draws of MATLAB's `randn`. Per group, `n` draws give the x axis and the next `n` the second variable, so each stream is 220 draws: groups start at draws 0, 54, 110 and 164 in both seeds. Figure 4B continues the stream of Figure 4A.
- **Constants.** All means and SDs have two decimals. An unconstrained fit of every group to its draws returns them to within 0.00006 (`checks.py`, item 2). Figure 2B: y is `my + sy z` with no correlation to x; Figure 4: y is `my + sy (r z1 + sqrt(1 - r^2) z2)`, so its correlation with x is `r`.
- **Values are unrounded.** The dots are positions in a vector figure, not printed digits: `extract_figure_points.py` reads each centre and converts it to axis units with the tick marks (largest tick residual 2.6e-05 axis units). `replay.py` accepts a coordinate within TOL = 0.003 pt (a few times the resolution of a PDF coordinate); the largest difference is 0.0028 pt (`compare.csv`).
- **The paper does not say the values were simulated.** It names R and SPSS for the statistics; the match is to MATLAB's generator.

`python replay.py` (NumPy only) and `octave --no-gui --quiet replay.m` both end with:

```
440 of 440 plotted coordinates (220 dots, Figures 2B, 4A, 4B) within 0.003 pt of MATLAB randn draws (rng(123), rng(456))
```

## Published vs generated values

First, second and last dot of each of the 8 groups (`compare.csv` has all 220). `published` is read off the axes; `generated` is the recipe's value. The draw columns give the stream position of the dot's x and y draw.

<table>
<tr><th rowspan="2">figure</th><th rowspan="2">group</th><th rowspan="2">dot</th><th rowspan="2">draw (x / y)</th><th colspan="3">x axis</th><th colspan="3">y axis</th></tr>
<tr><th>published</th><th>generated</th><th>diff</th><th>published</th><th>generated</th><th>diff</th></tr>
<tr><td>Figure 2B</td><td>MD baseline</td><td>1</td><td>0 / 27</td><td>0.1647</td><td>0.1646</td><td>1.0e-05</td><td>-0.0500</td><td>-0.0500</td><td>5.8e-06</td></tr>
<tr><td>Figure 2B</td><td>MD baseline</td><td>2</td><td>1 / 28</td><td>-0.0407</td><td>-0.0407</td><td>7.3e-06</td><td>-0.1444</td><td>-0.1444</td><td>6.8e-06</td></tr>
<tr><td>Figure 2B</td><td>MD baseline</td><td>27</td><td>26 / 53</td><td>-0.0047</td><td>-0.0048</td><td>8.8e-06</td><td>0.0354</td><td>0.0354</td><td>4.4e-06</td></tr>
<tr><td>Figure 2B</td><td>Control baseline</td><td>1</td><td>54 / 82</td><td>0.0152</td><td>0.0152</td><td>8.2e-06</td><td>0.0246</td><td>0.0246</td><td>3.9e-06</td></tr>
<tr><td>Figure 2B</td><td>Control baseline</td><td>2</td><td>55 / 83</td><td>-0.0394</td><td>-0.0395</td><td>6.9e-06</td><td>-0.0275</td><td>-0.0275</td><td>5.2e-06</td></tr>
<tr><td>Figure 2B</td><td>Control baseline</td><td>28</td><td>81 / 109</td><td>0.1670</td><td>0.1670</td><td>1.1e-05</td><td>-0.0802</td><td>-0.0802</td><td>6.2e-06</td></tr>
<tr><td>Figure 2B</td><td>MD week 12</td><td>1</td><td>110 / 137</td><td>0.2786</td><td>0.2786</td><td>1.1e-05</td><td>0.0191</td><td>0.0191</td><td>5.0e-06</td></tr>
<tr><td>Figure 2B</td><td>MD week 12</td><td>2</td><td>111 / 138</td><td>0.4258</td><td>0.4258</td><td>1.3e-05</td><td>0.1832</td><td>0.1832</td><td>3.9e-06</td></tr>
<tr><td>Figure 2B</td><td>MD week 12</td><td>27</td><td>136 / 163</td><td>0.3364</td><td>0.3364</td><td>1.3e-05</td><td>0.1475</td><td>0.1475</td><td>4.3e-06</td></tr>
<tr><td>Figure 2B</td><td>Control week 12</td><td>1</td><td>164 / 192</td><td>0.1293</td><td>0.1293</td><td>9.1e-06</td><td>-0.1690</td><td>-0.1691</td><td>6.4e-06</td></tr>
<tr><td>Figure 2B</td><td>Control week 12</td><td>2</td><td>165 / 193</td><td>0.0943</td><td>0.0943</td><td>7.0e-06</td><td>0.1196</td><td>0.1196</td><td>4.7e-06</td></tr>
<tr><td>Figure 2B</td><td>Control week 12</td><td>28</td><td>191 / 219</td><td>0.1224</td><td>0.1223</td><td>1.1e-05</td><td>0.2287</td><td>0.2287</td><td>2.8e-06</td></tr>
<tr><td>Figure 4A</td><td>MD</td><td>1</td><td>0 / 27</td><td>0.1417</td><td>0.1417</td><td>-3.2e-06</td><td>2.0244</td><td>2.0244</td><td>-3.1e-05</td></tr>
<tr><td>Figure 4A</td><td>MD</td><td>2</td><td>1 / 28</td><td>1.0591</td><td>1.0591</td><td>3.1e-05</td><td>-0.0158</td><td>-0.0157</td><td>-2.5e-05</td></tr>
<tr><td>Figure 4A</td><td>MD</td><td>27</td><td>26 / 53</td><td>1.7390</td><td>1.7390</td><td>1.6e-05</td><td>2.7062</td><td>2.7063</td><td>-2.4e-05</td></tr>
<tr><td>Figure 4A</td><td>Control</td><td>1</td><td>54 / 82</td><td>0.6674</td><td>0.6674</td><td>-4.2e-07</td><td>0.0661</td><td>0.0661</td><td>-3.1e-05</td></tr>
<tr><td>Figure 4A</td><td>Control</td><td>2</td><td>55 / 83</td><td>0.4525</td><td>0.4525</td><td>-6.3e-06</td><td>1.5295</td><td>1.5295</td><td>-1.9e-05</td></tr>
<tr><td>Figure 4A</td><td>Control</td><td>28</td><td>81 / 109</td><td>1.1549</td><td>1.1549</td><td>3.2e-05</td><td>5.3886</td><td>5.3886</td><td>-2.3e-05</td></tr>
<tr><td>Figure 4B</td><td>MD</td><td>1</td><td>110 / 137</td><td>0.9143</td><td>0.9144</td><td>-4.9e-05</td><td>3.2633</td><td>3.2634</td><td>-1.5e-05</td></tr>
<tr><td>Figure 4B</td><td>MD</td><td>2</td><td>111 / 138</td><td>0.9241</td><td>0.9241</td><td>-5.7e-05</td><td>0.8901</td><td>0.8902</td><td>-4.1e-05</td></tr>
<tr><td>Figure 4B</td><td>MD</td><td>27</td><td>136 / 163</td><td>0.9097</td><td>0.9097</td><td>-5.6e-05</td><td>0.0423</td><td>0.0424</td><td>-3.8e-05</td></tr>
<tr><td>Figure 4B</td><td>Control</td><td>1</td><td>164 / 192</td><td>0.3234</td><td>0.3235</td><td>-4.9e-05</td><td>0.6134</td><td>0.6135</td><td>-5.5e-05</td></tr>
<tr><td>Figure 4B</td><td>Control</td><td>2</td><td>165 / 193</td><td>0.0270</td><td>0.0271</td><td>-5.3e-05</td><td>2.7427</td><td>2.7427</td><td>-1.1e-05</td></tr>
<tr><td>Figure 4B</td><td>Control</td><td>28</td><td>191 / 219</td><td>-0.4003</td><td>-0.4003</td><td>-3.3e-05</td><td>2.2596</td><td>2.2597</td><td>-2.7e-05</td></tr>
</table>

## Figure overlays

Red ring: a published dot that the generator reproduces. Black `+`: the generated value, drawn at the position of both generated coordinates. Grey ring: a dot that is not reproduced (none). Made by `python make_overlays.py`.

![Figure 2B: 110 of 110 points reproduced](overlays/figure_2B_overlay.png)
Figure 2 of Lu et al. 2026 (CC BY 4.0), with markers added.

![Figure 4A: 55 of 55 points reproduced](overlays/figure_4A_overlay.png)
Figure 4 of Lu et al. 2026 (CC BY 4.0), with markers added.

![Figure 4B: 55 of 55 points reproduced](overlays/figure_4B_overlay.png)
Figure 4 of Lu et al. 2026 (CC BY 4.0), with markers added.

![Figure 2B, MD week 12, close-up](overlays/figure_2B_zoom_md_week_12.png)
Close-up of Figure 2 of Lu et al. 2026 (CC BY 4.0), with markers added.

## Supporting observations (`python checks.py`)

1. **Reading the PDF.** 220 dots in 8 groups of 27 or 28 are read from pages 9 and 11, in the order the PDF draws them. In Figure 4 the fill colour of the circle at each position agrees with the group for all 74 dots where a fill circle was found, and contradicts none.
2. **Round constants.** The unconstrained fits give two-decimal means and SDs and correlations 0.42, 0.10, 0.46, 0.08 (to 6e-5).
3. **Controls.** At the recipe's start every dot of every group has both coordinates within tolerance. At any other start position 0–2999 of the same stream, at most 1 dot of a group is within tolerance, and under any of the seeds 0–999 other than the figure's own, at most 1.
4. **The printed statistics are not those of the dots.** Spearman r_s of the 55 dots: 0.331 (p = 0.0135) in Figure 4A and 0.316 (p = 0.0188) in 4B; printed 0.38 (p = 0.004) and 0.42 (p = 0.001). VO2max change of the dots, Mediterranean diet / control: 2.24 ± 1.83 / 1.56 ± 1.73 (4A) and 1.91 ± 1.55 / 0.92 ± 1.32 (4B); text: "2.4 ± 1.6" and "1.3 ± 1.4". Cohen's d from the dots 0.38 (4A) and 0.69 (4B); the printed 0.73 equals d computed from the recipe's constants (0.73). Mediation paths from the 4A dots are a 1.34, b 0.93, c 0.68, c' −0.56 (printed a 0.62, b 0.42, c 1.12, c' 0.86); from the 4B dots a 0.82, b 0.59, c 0.99, c' 0.51.
5. **Two panels, one outcome.** Both panels plot each participant's VO2max change on the y axis. The sorted values of the 27 MD dots differ between panels by up to 1.49 (means 2.24 and 1.91), those of the 28 controls by up to 1.66 (means 1.56 and 0.92); only 2 and 1 values agree within 0.01.
6. **The drawn regression lines come from the dots.** The line in Figure 4A is y = 1.3292 + 0.6916 x and the least-squares line of the plotted dots is y = 1.3292 + 0.6916 x; in 4B 0.9347 + 0.8397 x against 0.9346 + 0.8397 x.
7. **Figure 2B is not centred.** A classical PCoA centres its axes: each has mean 0 over all samples and the axes are uncorrelated. The 110 plotted samples have mean PC1 0.136 (standard error 0.018), mean PC2 0.044 and r(PC1, PC2) = 0.235.

## Not explained

- **Why the values are normal draws.** A match does not say how the values entered the figures. They could be placeholders, an illustration, or the output of an analysis script that drew them; the paper does not say.
- **Figure 2A (Shannon index dots), Figure 3 (a raster bar chart), Tables 1–4.** No hit was reported by the PDF screen. The dots of Figure 2A are cut into fragments by the box plots drawn over them and were not extracted here, so they are untested, not cleared.
- **The y axis of Figure 4 is built from the x draws.** The recipe reproduces it, but the stated correlation constants are inferred from the fit; the paper prints none of them.
- **Draws above 219.** Nothing identified.
- **Statistics printed in Figure 4 and Figure 4C** (r_s, mediation paths): not obtainable from the plotted dots (item 4). The paper's own values might come from different data.
- **Residuals up to 0.0028 pt.** Of the order of PDF coordinate rounding; not verified further.

## Open checks

- The Zenodo deposit named in the data availability statement, if it contains per-participant data, would show whether the plotted values are the measured ones (not downloaded here).
- The authors' MATLAB or R scripts would show how the figures were drawn.
- The Bray–Curtis distance matrix would show whether the PCoA coordinates are centred (item 7).
- Earlier versions of this work (a thesis or preprint by the authors) were not searched.

## Status

- Found with `rngdetect` version 0.1.0 (PMC Open Access PDF figure screen, 2026-11-20).
- Reviewer verdict: *pending*.
- The authors and the journal have not been contacted.

This repository documents a reproducible numerical match and does not establish how or why the values entered the paper.

## About this reproduction

> This repository documents one paper. A short script reproduces values that the paper
> presents as data or results exactly from a standard random-number generator with a
> well-known seed. The scripts are self-contained (NumPy, and MATLAB/GNU Octave or R where the
> authors probably used that language), so you do not need to trust any detection tool: run
> them and compare the output with the published values.
>
> The match was replayed independently and reviewed against the paper's text. The scripts and
> this write-up were prepared with AI assistance (Claude Sonnet 5.5); `replay.py` fails unless every
> cell it reports as reproduced equals the published value, and any published cell that does
> not reproduce is listed under "Not explained".
>
> **Reading it.** A reproduced column shows that the published numbers equal a generator's
> output. It does not show how they got there. There can be innocent explanations, such as a
> placeholder table left in by mistake, a disclosed simulation we missed, or undisclosed
> anonymisation. The sections above state what the paper says about the values and what is
> still unexplained.

## Technical notes

- MATLAB's `randn` is a 256-layer ziggurat on the Mersenne Twister. `rng(seed)` seeds the twister with `init_genrand(seed)`, the same as NumPy's `RandomState(seed)`. `replay.py` rebuilds `randn` from the raw 32-bit words (two words per attempt, a wedge test with a 53-bit uniform, a tail branch) and matches MATLAB's own output to about 1e-15. Octave's `randn` is a different algorithm, so `replay.m` uses `zig_randn_from_state.m` with the twister states in `mt19937_seed123_state.txt` and `mt19937_seed456_state.txt` (the 624 state words of `RandomState(seed)`, then a line `1`); in MATLAB it calls `rng` and `randn`.
- In the PDF, Figure 2B dots are filled circles drawn under an outline circle (the colour gives the group), and Figure 4 dots are black outline circles; the first 27 in each panel are the MD group.
- The screen's replay kit (below) compares PDF coordinates in points with a float32-sized tolerance (about 1e-8), which a dot position cannot meet, so it reports 1 of 215 reproduced and the rest "within the screen's fit tolerance". This repository converts the dots to axis units and uses the explicit tolerance above.

## Files

| file | contents |
|---|---|
| `README.md` | this write-up |
| `Frontiers-in-Nutrition-2026-PMC13057284-10.3389--fnut.2026.1795528-scatter-plot-points.csv` | the 220 dots read from the PDF: figure, group, dot, drawing order, page coordinates (pt) and axis values |
| `axes.csv` | tick marks of the six axes (page coordinate, label) |
| `extract_figure_points.py` | reads the dots and ticks from the article PDF (`sources/`, not committed) |
| `replay.py` | NumPy replay; writes `compare.csv`; exits non-zero on any mismatch |
| `replay.m`, `zig_randn_from_state.m`, `mt19937_seed123_state.txt`, `mt19937_seed456_state.txt` | the same recipe for MATLAB / GNU Octave |
| `compare.csv` | published, generated and difference for both coordinates of every dot |
| `checks.py` | the supporting observations above |
| `make_overlays.py`, `overlays/` | the figure overlays |
| `requirements.txt` | `numpy`, `scipy`, `pymupdf`, `matplotlib` |

## Run

```
pip install -r requirements.txt
python replay.py
python checks.py
octave --no-gui --quiet replay.m
python make_overlays.py
```

(`python extract_figure_points.py` and `python make_overlays.py` need the article PDF saved as `sources/10.3389--fnut.2026.1795528.pdf`.)

**Funding stated** (Funding). "The author(s) declared that financial support was received for this work and/or its publication. This work was supported by the Liaoning Provincial Higher Education Fundamental Research Project (No. LJ112413215004), under the project titled “Research on Equalized Supply Strategies for Sports Services under the Development of New Quality Productive Forces.”"
