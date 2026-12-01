"""Slide 9: critical normalized consumption P_c against alpha (fixed work), same layout as slide 8.
NCF = alpha (1 + A_n) + (1 - alpha) E_SoC / E_CPU < 1  ->  P_c = 1 - alpha A_n / (1 - alpha),  A_n = s A_FPGA / A_cpu.
Generic curves A_n = 0.01 .. 2 (as Figure 2 of the ICCAD paper) + the band of our best designs' A_n (ab_data.best, alpha 0.5)."""
import os
import shutil
import sys

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
from pptx import Presentation

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ab_data as AB  # noqa: E402
import make_ab_slides as MS  # noqa: E402

FOLDER = '09_critical_power'
bb = AB.best(MS.D, 'A')
assert {b: d['variant'] for b, d in bb.items()} == {b: d['variant'] for b, d in AB.best(MS.D, 'B').items()}
An = {d['name']: d['emb'] for d in bb.values()}
lo, hi = min(An, key=An.get), max(An, key=An.get)

a = np.linspace(0.05, 0.95, 600)
pc = lambda x: 1 - a * x / (1 - a)   # noqa: E731
fig, ax = plt.subplots(figsize=(8.6, 4.3))
pl, ph = pc(An[lo]), pc(An[hi])
ax.fill_between(a, np.clip(ph, 0, None), np.clip(pl, 0, None), where=pl > 0, color='#c0392b', alpha=0.10, lw=0,
                label='our designs: A_n %.2f (%s) … %.2f (%s)' % (An[lo], lo, An[hi], hi))
cmap = plt.get_cmap('viridis')
ANs = (0.01, 0.02, 0.05, 0.1, 0.2, 0.5, 1, 2)
for i, x in enumerate(ANs):
    y = pc(x); y[y < 0] = np.nan
    ax.plot(a, y, color=cmap(i / (len(ANs) - 1)), lw=2, label='A_n = %g' % x)
ax.set_xlim(0.05, 0.95); ax.set_ylim(0, 1.05)
ax.set_xlabel('α (weight of the embodied part)', fontsize=10)
ax.set_ylabel('P_c  (largest E_SoC / E_CPU with NCF < 1)', fontsize=10)
ax.grid(alpha=0.3); ax.legend(fontsize=7.5, loc='lower center', bbox_to_anchor=(0.5, 1.0), ncol=5, frameon=False)
fig.tight_layout(); png = os.path.join(MS.SL, FOLDER, 'pc.png'); fig.savefig(png, dpi=200); plt.close(fig)

ff = plt.figure(figsize=(8, 1.2))
ff.text(0, .5, r'$\mathrm{NCF} < 1 \quad\Longrightarrow\quad \alpha\,(1 + A_n) + (1-\alpha)\,\dfrac{E_{SoC}}{E_{CPU}} < 1'
               r'\quad\Longrightarrow\quad P_c \;=\; 1 - \dfrac{\alpha}{1-\alpha}\,A_n, \qquad A_n = s\,\dfrac{A_{FPGA}}{A_{cpu}}$',
        fontsize=14, va='center')
fp = os.path.join(MS.SL, FOLDER, 'formula.png')
ff.savefig(fp, dpi=300, transparent=True, bbox_inches='tight', pad_inches=0.02); plt.close(ff)

f, p, s = MS.fresh(FOLDER, '9', 'Critical Consumption')
MS.text(s, 0.8, 0.88, 8.8, 0.4, [("How low must the SoC energy be?  (largest E_SoC / E_CPU that keeps NCF < 1)", 14, True)])
MS.picture(s, fp, 0.9, 1.3, 6.6)
MS.picture(s, png, 1.8, 1.75, 7.2)
p.save(f)
old = os.path.join(MS.SL, FOLDER, 'pc_left.png')
if os.path.exists(old):
    os.remove(old)
print('slide 9: A_n of the best designs', {k: round(v, 3) for k, v in sorted(An.items(), key=lambda t: t[1])})
