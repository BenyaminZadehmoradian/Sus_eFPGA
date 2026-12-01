"""Slide 3: what SoC A and SoC B count (soc/sustainability/accounting_modes.md), with the aes V3301 example.
Numbers only from soc/sustainability/single_design_ncf.csv (columns P_dram_static_W, P_cpu_static_noDRAM_W, T_soc_us,
E_soc_e2e_total_uJ, E_soc_e2e_A_uJ / _B_uJ, E_cpu_e2e_total_uJ, NCF_fw_A / _B). Run from anywhere:
    python3 slides/scripts/make_slide_acct.py"""
import csv
import os
import sys

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from pptx.dml.color import RGBColor
from pptx.util import Inches as I, Pt

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ab_data as AB  # noqa: E402
import make_ab_slides as MS  # noqa: E402

FOLDER, B, V = '03_soc_accounting', 'aes', 'V3301'
os.makedirs(os.path.join(MS.SL, FOLDER), exist_ok=True)
r = next(x for x in csv.DictReader(open(AB.SD + '/single_design_ncf.csv'))
         if x['benchmark'] == B and x['variant'] == V and abs(float(x['alpha']) - 0.5) < 1e-9)
T = float(r['T_soc_us']); Pd = float(r['P_dram_static_W']); Pc = float(r['P_cpu_static_noDRAM_W'])
E0 = float(r['E_soc_e2e_total_uJ']); Ec = float(r['E_cpu_e2e_total_uJ'])
Ed, Ecs = Pd * T, Pc * T                       # W x us = uJ
EB, EA = E0 + Ed, E0 + Ed + Ecs
assert abs(EA - float(r['E_soc_e2e_A_uJ'])) < 1e-3 and abs(EB - float(r['E_soc_e2e_B_uJ'])) < 1e-3, (EA, EB)
emb = float(r['s']) * float(r['A_die_mm2']) / float(r['A_cpu_mm2'])
NA, NB = 0.5 * (1 + emb) + 0.5 * EA / Ec, 0.5 * (1 + emb) + 0.5 * EB / Ec
assert abs(NA - float(r['NCF_fw_A'])) < 2e-4 and abs(NB - float(r['NCF_fw_B'])) < 2e-4, (NA, NB)

# ---- figure: aes V3301, energy of one run (end to end)
fig, ax = plt.subplots(figsize=(6.2, 4.8))
C = {'soc': '#2E7D32', 'dram': '#1C4E9C', 'cpu': '#E08A1E', 'cpualone': '#8A8F98'}
rows = [('CPU alone', [(Ec, C['cpualone'], None)]),
        ('SoC A', [(E0, C['soc'], None), (Ed, C['dram'], None), (Ecs, C['cpu'], None)]),
        ('SoC B', [(E0, C['soc'], None), (Ed, C['dram'], None)])]
for i, (name, parts) in enumerate(rows):
    x = 0
    for w, c, _ in parts:
        ax.barh(i, w, left=x, color=c, height=0.55, edgecolor='white'); x += w
    lab = '%.3f µJ' % x + ('' if name == 'CPU alone' else '   NCF %.3f' % (NA if name == 'SoC A' else NB))
    ax.text(x + 0.1, i, lab, va='center', fontsize=10, weight='bold')
ax.set_yticks(range(3)); ax.set_yticklabels([n for n, _ in rows], fontsize=11); ax.invert_yaxis()
ax.set_xlim(0, Ec * 1.45); ax.set_xlabel('energy of one run, end to end (µJ)')
from matplotlib.patches import Patch  # noqa: E402
ax.legend(handles=[Patch(color=C['soc'], label='SoC work: accelerator + eFPGA static share\n+ DRAM reads/writes + CPU reads result (%.3f)' % E0),
                   Patch(color=C['dram'], label='DRAM static %.1f W × %.3f µs (%.3f)' % (Pd, T, Ed)),
                   Patch(color=C['cpu'], label='CPU static (no DRAM) %.4f W × %.3f µs (%.3f)' % (Pc, T, Ecs)),
                   Patch(color=C['cpualone'], label='CPU alone: whole CPU system, dyn + static (%.3f)' % Ec)],
          fontsize=9, loc='upper center', bbox_to_anchor=(0.42, -0.2), frameon=False)
ax.spines[['top', 'right']].set_visible(False); ax.grid(axis='x', alpha=.3)
ax.set_title('example: aes %s, α = 0.5' % V, fontsize=11, weight='bold')
fig.tight_layout()
png = os.path.join(MS.SL, FOLDER, 'example_aes.png'); fig.savefig(png); plt.close(fig)

# ---- slide
f, p, s = MS.fresh(FOLDER, '3', 'SoC A and SoC B')
MS.text(s, 0.8, 0.9, 8.8, 0.55, [('Two ways to count the SoC energy: SoC A and SoC B', 14, True),
                                  ('while the FPGA works, what does the CPU do? A: it stays on and waits (idle).  '
                                   'B: it is switched off (power-gated).', 8, False),
                                  ('worst case for the FPGA (all 199 designs): inputs read from DRAM, output written to DRAM, '
                                   'no L2 hit; 4.096 nJ per 64-B line (Sniper fork DRAM model)', 7, False)])
data = [['what is counted', 'CPU\nalone', 'SoC\nA', 'SoC\nB'],
        ['CPU runs the kernel (all McPAT parts incl. L2, DRAM; dyn + static)', '✓', '–', '–'],
        ['accelerator dynamic (routed design, one SAIF)', '–', '✓', '✓'],
        ['eFPGA static = s × chip static', '–', '✓', '✓'],
        ['DRAM reads / writes of the accelerator (dynamic)', '–', '✓', '✓'],
        ['CPU reads the result once', '✓', '✓', '✓'],
        ['DRAM static (%.1f W) while the FPGA runs' % Pd, 'in row 1', '✓', '✓'],
        ['CPU static without DRAM (%.2f W) while the FPGA runs' % Pc, 'in row 1', '✓', '✗']]
t = MS.table(s, 0.8, 1.95, 4.75, 2.45, data, 'What each side counts')
for ri in range(len(data)):
    t.rows[ri].height = I(0.4 if ri == 0 else 0.29)
for ci, w in enumerate((3.25, 0.55, 0.475, 0.475)):
    t.columns[ci].width = I(w)
GREEN, RED = RGBColor(0x2E, 0x7D, 0x32), RGBColor(0xC6, 0x28, 0x28)
for ri in range(1, len(data)):
    c0 = t.cell(ri, 0).text_frame.paragraphs[0]
    c0.alignment = 1  # left
    for run in c0.runs:
        run.font.size = Pt(8); run.font.bold = False
    for ci in range(1, 4):
        for run in t.cell(ri, ci).text_frame.paragraphs[0].runs:
            run.font.size = Pt(7 if run.text == 'in row 1' else 12); run.font.bold = run.text in '✓✗'
            if run.text == '✓':
                run.font.color.rgb = GREEN
            elif run.text == '✗':
                run.font.color.rgb = RED
    if ri == len(data) - 1:
        for ci in range(4):
            t.cell(ri, ci).fill.solid(); t.cell(ri, ci).fill.fore_color.rgb = RGBColor(0xFD, 0xEB, 0xD0)
MS.text(s, 5.75, 4.45, 3.6, 0.75, [
    ('E(SoC B) = E(SoC) + P_DRAM,static × T_FPGA', 8.5, True),
    ('E(SoC A) = E(SoC B) + P_CPU,static (no DRAM) × T_FPGA', 8.5, True),
    ('A = upper bound, B = lower bound; a real system is in between. Only the last row of the table differs.', 7.5, False)])
MS.picture(s, png, 5.75, 1.45, 3.8)
p.save(f)
print('slide 3: aes %s E_soc %.4f +DRAM %.4f +CPU %.4f -> A %.4f B %.4f CPU %.4f NCF A %.4f B %.4f'
      % (V, E0, Ed, Ecs, EA, EB, Ec, NA, NB))
