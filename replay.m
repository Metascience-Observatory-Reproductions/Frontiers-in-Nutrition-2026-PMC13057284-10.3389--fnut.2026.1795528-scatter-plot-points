% Regenerate the plotted dots of Figure 2B and Figure 4A,B of Lu et al. (2026), Frontiers in Nutrition 13:
% 1795528, from MATLAB's randn (rng(123) and rng(456)), and compare them with the dots read from the PDF
% (the points CSV written by extract_figure_points.py).
% MATLAB: runs rng and randn itself. GNU Octave's own randn is a different algorithm, so there the same
% draws are rebuilt by zig_randn_from_state.m from the Mersenne Twister state of rng(seed), stored in
% mt19937_seed<seed>_state.txt (RandomState(seed).get_state()[1], then a line "1").
% One stream per figure; per group, n draws for x then n draws for the noise term of y:
%   x = mx + sx*z1;   y = my + sy*(r*z1 + sqrt(1 - r^2)*z2)
% A dot coordinate counts as reproduced when it is within TOL_PT of the generated value.

TOL_PT = 0.003;
% figure, seed, first draw, group, n, mx, sx, my, sy, r
S = {'Figure 2B', 123,   0, 'MD baseline',      27, 0.05, 0.15, 0.02, 0.12, 0;
     'Figure 2B', 123,  54, 'Control baseline', 28, 0.03, 0.14, 0.01, 0.13, 0;
     'Figure 2B', 123, 110, 'MD week 12',       27, 0.38, 0.11, 0.10, 0.09, 0;
     'Figure 2B', 123, 164, 'Control week 12',  28, 0.07, 0.13, 0.04, 0.12, 0;
     'Figure 4A', 456,   0, 'MD',               27, 1.6,  0.9,  2.4,  1.6,  0.42;
     'Figure 4A', 456,  54, 'Control',          28, 0.2,  0.5,  1.3,  1.4,  0.10;
     'Figure 4B', 456, 110, 'MD',               27, 1.1,  0.6,  2.4,  1.6,  0.46;
     'Figure 4B', 456, 164, 'Control',          28, 0.2,  0.35, 1.3,  1.4,  0.08};

fid = fopen('Frontiers-in-Nutrition-2026-PMC13057284-10.3389--fnut.2026.1795528-scatter-plot-points.csv');
fgetl(fid);
C = textscan(fid, '%s %s %f %f %f %f %f %f', 'Delimiter', ','); fclose(fid);

nok = 0; ntot = 0; worst = 0; ndots = 0;
for seed = [123 456]
  if exist('OCTAVE_VERSION', 'builtin')
    z = zig_randn_from_state(220, sprintf('mt19937_seed%d_state.txt', seed));
  else
    rng(seed); z = randn(220, 1);
  end
  for k = find(cell2mat(S(:, 2))' == seed)
    fig = S{k, 1}; grp = S{k, 4}; n = S{k, 5}; p = S{k, 3};
    z1 = z(p+1:p+n); z2 = z(p+n+1:p+2*n);
    gx = S{k, 6} + S{k, 7} * z1;
    gy = S{k, 8} + S{k, 9} * (S{k, 10} * z1 + sqrt(1 - S{k, 10}^2) * z2);
    inf = strcmp(C{1}, fig);
    sx = polyfit(C{5}(inf), C{7}(inf), 1); sy = polyfit(C{6}(inf), C{8}(inf), 1);   % axis units per pt
    idx = find(inf & strcmp(C{2}, grp));
    if numel(idx) ~= n, error('%s %s: %d dots, expected %d', fig, grp, numel(idx), n); end
    dx = abs(C{7}(idx) - gx); dy = abs(C{8}(idx) - gy);
    nok = nok + sum(dx <= TOL_PT * abs(sx(1))) + sum(dy <= TOL_PT * abs(sy(1)));
    ntot = ntot + 2 * n; ndots = ndots + n;
    worst = max([worst; dx / abs(sx(1)); dy / abs(sy(1))]);
  end
end
printf('largest |published - generated| = %.5f pt (tolerance %.3f pt)\n', worst, TOL_PT);
printf('%d of %d plotted coordinates (%d dots, Figures 2B, 4A, 4B) within %.3f pt of MATLAB randn draws (rng(123), rng(456))\n', nok, ntot, ndots, TOL_PT);
