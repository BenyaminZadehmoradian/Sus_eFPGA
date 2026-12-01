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
fig, ax = plt.subplots(figsize=(9.6, 4.3))
pl, ph = pc(An[lo]), pc(An[hi])
ax.fill_between(a, np.clip(ph, 0, None), np.clip(pl, 0, None), where=pl > 0, color='#c0392b', alpha=0.10, lw=0,
                label='our designs: %.2f (%s) … %.2f (%s)' % (An[lo], lo, An[hi], hi))
cmap = plt.get_cmap('viridis')
ANs = (0.01, 0.02, 0.05, 0.1, 0.2, 0.5, 1, 2)
for i, x in enumerate(ANs):
    y = pc(x); y[y < 0] = np.nan
    ax.plot(a, y, color=cmap(i / (len(ANs) - 1)), lw=2, label='%g' % x)
ax.set_xlim(0.05, 0.95); ax.set_ylim(0, 1.05)
ax.set_xlabel('α (weight of the embodied part)', fontsize=10)
ax.set_ylabel(r'$E_{SoC}\,/\,E_{CPU}$', fontsize=12)
ax.grid(alpha=0.3); hs, ls = ax.get_legend_handles_labels()
hs, ls = hs[1:] + hs[:1], ls[1:] + [ls[0].replace('our designs: ', 'our designs:\n')]   # curves first, our band last
ax.legend(hs, ls, fontsize=8.5, loc='center left', bbox_to_anchor=(1.02, 0.5), frameon=False,
          title='s · A_FPGA / A_cpu', title_fontsize=9, labelspacing=0.7, alignment='left')
fig.tight_layout(); png = os.path.join(MS.SL, FOLDER, 'pc.png'); fig.savefig(png, dpi=200); plt.close(fig)

f, p, s = MS.fresh(FOLDER, '9', 'Critical Energy Ratio')
MS.text(s, 0.8, 0.88, 8.8, 0.4, [("How low must the energy ratio E_SoC / E_CPU be?", 14, True)])
FA, AR = MS.FA, MS.ARROW
y = MS.derivation(s, FOLDER, [
    (r'$\mathrm{NCF} < 1 \quad\Longrightarrow$',
     r'$\alpha\left(1 + ' + FA + r'\right) + (1-\alpha)\,\dfrac{E_{SoC}}{E_{CPU}} \;<\; 1' + AR +
     r'(1-\alpha)\,\dfrac{E_{SoC}}{E_{CPU}} \;<\; 1 - \alpha - \alpha\,' + FA + '$'),
    (r'$\Longrightarrow$',
     r'$\dfrac{E_{SoC}}{E_{CPU}} \;<\; 1-\dfrac{\alpha}{1-\alpha}\cdot ' + FA + '$')], y=1.35)
MS.picture(s, png, 1.9, y + 0.02, 6.9)
p.save(f)
old = os.path.join(MS.SL, FOLDER, 'pc_left.png')
if os.path.exists(old):
    os.remove(old)
print('slide 9: A_n of the best designs', {k: round(v, 3) for k, v in sorted(An.items(), key=lambda t: t[1])})
