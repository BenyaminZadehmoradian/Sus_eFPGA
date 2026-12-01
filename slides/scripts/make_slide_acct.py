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

# ---- dynamic / static split (same sources as slide 4, make_slide03.py)
imp = next(x for x in csv.DictReader(open(AB.SD + '/implementation_results.csv')) if x['benchmark'] == B and x['variant'] == V)


def cpu(path, case):
    q = next(x for x in csv.DictReader(open(AB.SUS + path)) if x['benchmark'] == B and x['opt'] == 'O3' and x['case'] == case)
    dd, ds = float(q['dyn_dram_uJ']), float(q['static_dram_uJ'])
    return dict(cd=float(q['dynamic_total_uJ']) - dd, cs=float(q['static_total_uJ']) - ds, dd=dd, ds=ds)


k = cpu('/cpu_alone/cpu_dram_case_all_columns.csv', 'cold')
c = cpu('/cpu_alone/cpu_dram_case_all_columns.csv', 'consume_cached')
rd = cpu('/soc/cpu_reads_result/cpu_reads_result_all_columns.csv', 'consume_dram')
leak = E0 - float(imp['E_soc_e2e_total_uJ'])              # eFPGA leakage while the CPU reads the result
# parts as slide 4: eFPGA dyn, eFPGA static, CPU dyn, CPU static (core + caches), DRAM dyn, DRAM static
P = {'CPU alone': (0.0, 0.0, k['cd'] + c['cd'], k['cs'] + c['cs'], k['dd'] + c['dd'], k['ds'] + c['ds'])}
for m, extra in (('SoC A', Ecs), ('SoC B', 0.0)):
    P[m] = (float(imp['E_accel_dyn_uJ']), float(imp['E_efpga_static_uJ']) + leak, rd['cd'], rd['cs'] + extra,
            float(imp['E_L2_DRAM_dyn_uJ']) + rd['dd'], rd['ds'] + Ed)
for m, tot in (('CPU alone', Ec), ('SoC A', EA), ('SoC B', EB)):
    assert abs(sum(P[m]) - tot) < 2e-3, (m, sum(P[m]), tot)

# ---- figure: aes V3301, energy of one run (end to end), every part on its own (colours of slide 4)
fig, ax = plt.subplots(figsize=(6.2, 4.8))
COL = ('#1C4E9C', '#8FB5F2', '#4B5563', '#A9B2BE', '#C55A11', '#F4B183')
NAMES = ('eFPGA dyn', 'eFPGA static', 'CPU dyn', 'CPU static (core + caches)', 'DRAM dyn', 'DRAM static')
for i, name in enumerate(('CPU alone', 'SoC A', 'SoC B')):
    x = 0
    for j, (w, col) in enumerate(zip(P[name], COL)):
        ax.barh(i, w, left=x, color=col, height=0.55, edgecolor='white', linewidth=0.6)
        if w > 0.55:
            ax.text(x + w / 2, i, '%.2f' % w, ha='center', va='center', fontsize=8.5, weight='bold',
                    color='white' if j in (0, 2, 4) else '#222')
        x += w
    d, st = sum(P[name][0::2]), sum(P[name][1::2])
    lab = '%.3f µJ' % x + ('' if name == 'CPU alone' else '  NCF %.3f' % (NA if name == 'SoC A' else NB))
    ax.text(x + 0.1, i - 0.08, lab, va='center', fontsize=10, weight='bold')
    ax.text(x + 0.1, i + 0.2, 'dyn %.3f  ·  static %.3f' % (d, st), va='center', fontsize=8.5, color='#444')
ax.set_yticks(range(3)); ax.set_yticklabels(['CPU alone', 'SoC A', 'SoC B'], fontsize=11); ax.invert_yaxis()
ax.set_xlim(0, Ec * 1.5); ax.set_xlabel('energy of one run, end to end (µJ)')
from matplotlib.patches import Patch  # noqa: E402
ax.legend(handles=[Patch(color=cc, label=nn) for cc, nn in zip(COL, NAMES)],
          fontsize=9, loc='upper center', bbox_to_anchor=(0.45, -0.2), ncol=3, frameon=False)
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
        ['DRAM static while the FPGA runs', 'in row 1', '✓', '✓'],
        ['CPU static (core + caches, %.2f W) while the FPGA runs' % Pc, 'in row 1', '✓', '✗']]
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
    ('E(SoC A) = E(SoC B) + P_CPU,static (core + caches) × T_FPGA', 8.5, True),
    ('A = upper bound, B = lower bound; a real system is in between. Only the last row of the table differs.', 7.5, False)])
MS.picture(s, png, 5.75, 1.45, 3.8)
p.save(f)
print('slide 3: aes %s E_soc %.4f +DRAM %.4f +CPU %.4f -> A %.4f B %.4f CPU %.4f NCF A %.4f B %.4f'
      % (V, E0, Ed, Ecs, EA, EB, Ec, NA, NB))
for m in P:
    print('  %-9s eFPGA %.4f / %.4f  CPU %.4f / %.4f  DRAM %.4f / %.4f (dyn / static)' % ((m,) + P[m]))
