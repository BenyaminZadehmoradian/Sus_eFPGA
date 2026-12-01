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

# ---- figure: aes V3301, energy of one run (end to end): one row per part, log scale (owner 2026-12-01 option 1)
import numpy as np  # noqa: E402
fig, ax = plt.subplots(figsize=(6.2, 4.8))
NAMES = ('eFPGA dyn', 'eFPGA static', 'CPU dyn', 'CPU static\n(core + caches)', 'DRAM dyn', 'DRAM static')
SYS = (('CPU alone', '#8A8F98', 'CPU alone: total %.3f µJ' % Ec),
       ('SoC A', '#2E7D32', 'SoC A: total %.3f µJ, NCF %.3f' % (EA, NA)),
       ('SoC B', '#7CB342', 'SoC B: total %.3f µJ, NCF %.3f' % (EB, NB)))
y = np.arange(6); h = 0.26
for j, (m, cc, lab) in enumerate(SYS):
    v = np.array(P[m])
    ax.barh(y + (j - 1) * h, np.where(v > 0, v, np.nan), h, color=cc, label=lab)
    for yy, vv in zip(y + (j - 1) * h, v):
        if vv > 0:
            ax.text(vv * 1.1, yy, '%.3f' % vv, va='center', fontsize=8)
ax.set_xscale('log'); ax.set_xlim(1e-3, 30); ax.set_yticks(y); ax.set_yticklabels(NAMES, fontsize=9.5); ax.invert_yaxis()
ax.set_xlabel('energy of one run, end to end (µJ, log scale)')
ax.legend(fontsize=8.5, loc='upper center', bbox_to_anchor=(0.4, -0.14), frameon=False)
ax.grid(axis='x', alpha=.3, which='both'); ax.spines[['top', 'right']].set_visible(False)
ax.set_title('example: aes %s, α = 0.5' % V, fontsize=11, weight='bold')
fig.tight_layout()
png = os.path.join(MS.SL, FOLDER, 'example_aes.png'); fig.savefig(png); plt.close(fig)

# ---- slide
f, p, s = MS.fresh(FOLDER, '3', 'SoC A and SoC B')
MS.text(s, 0.8, 0.95, 8.8, 0.6, [('A: CPU stays on and waits', 13, True),
                                   ('B: CPU is switched off (power-gated).', 13, True)])
# table: one row per part (same rows as the chart), what is counted + its energy (µJ)
ac, ef, ld = float(imp['E_accel_dyn_uJ']), float(imp['E_efpga_static_uJ']) + leak, float(imp['E_L2_DRAM_dyn_uJ'])
rows = [
    ('eFPGA dyn', ('–', None), ('accelerator', ac), ('accelerator', ac)),
    ('eFPGA static', ('–', None), ('s × chip static', ef), ('s × chip static', ef)),
    ('CPU dyn', ('kernel + read result', k['cd'] + c['cd']), ('read result', rd['cd']), ('read result', rd['cd'])),
    ('CPU static\n(core + caches)', ('kernel + read result', k['cs'] + c['cs']),
     ('while FPGA runs (%.3f)\n+ read result (%.3f)' % (Ecs, rd['cs']), Ecs + rd['cs']),
     ('off while FPGA runs (0)\n+ read result (%.3f)' % rd['cs'], rd['cs'])),
    ('DRAM dyn', ('kernel + read result', k['dd'] + c['dd']),
     ('FPGA reads / writes (%.3f)\n+ read result (%.3f)' % (ld, rd['dd']), ld + rd['dd']),
     ('FPGA reads / writes (%.3f)\n+ read result (%.3f)' % (ld, rd['dd']), ld + rd['dd'])),
    ('DRAM static', ('kernel + read result', k['ds'] + c['ds']),
     ('while FPGA runs (%.3f)\n+ read result (%.3f)' % (Ed, rd['ds']), Ed + rd['ds']),
     ('while FPGA runs (%.3f)\n+ read result (%.3f)' % (Ed, rd['ds']), Ed + rd['ds'])),
    ('total', ('', Ec), ('', EA), ('', EB))]
for i, m in enumerate(('CPU alone', 'SoC A', 'SoC B')):   # same numbers as the chart
    assert all(abs((r[1 + i][1] or 0.0) - P[m][j]) < 1e-9 for j, r in enumerate(rows[:6])), m
GREEN, RED, BLUE = RGBColor(0x2E, 0x7D, 0x32), RGBColor(0xC6, 0x28, 0x28), RGBColor(0x1C, 0x4E, 0x9C)
X0, Y0, WS = 0.8, 1.75, (0.95, 1.2, 1.3, 1.3)
tb = s.shapes.add_table(len(rows) + 1, 4, I(X0), I(Y0), I(sum(WS)), I(2.5)).table
for ci, w in enumerate(WS):
    tb.columns[ci].width = I(w)


def put(cell, lines, fill=None):
    tf = cell.text_frame; tf.word_wrap = True
    for m_ in ('margin_left', 'margin_right'):
        setattr(cell, m_, I(0.03))
    cell.text_frame.word_wrap = True
    cell.margin_top = cell.margin_bottom = I(0.01)
    cell.vertical_anchor = MSO_ANCHOR.MIDDLE
    for li, (txt, sz, bold, col) in enumerate(lines):
        para = tf.paragraphs[0] if li == 0 else tf.add_paragraph(); para.alignment = 2
        if li == 0:
            for r_ in list(para.runs):
                r_._r.getparent().remove(r_._r)
        r_ = para.add_run(); r_.text = txt
        r_.font.size = Pt(sz); r_.font.bold = bold; r_.font.name = 'Arial'; r_.font.color.rgb = col
    if fill is not None:
        cell.fill.solid(); cell.fill.fore_color.rgb = fill


from pptx.enum.text import MSO_ANCHOR  # noqa: E402
WHITE, DARK = RGBColor(255, 255, 255), RGBColor(31, 41, 55)
for ci, h_ in enumerate(('part', 'CPU alone', 'SoC A\n(CPU on, waits)', 'SoC B\n(CPU off)')):
    put(tb.cell(0, ci), [(x_, 8, True, WHITE) for x_ in h_.split('\n')], BLUE)
tb.rows[0].height = I(0.36)
for ri, r in enumerate(rows, 1):
    hl = r[0].startswith('CPU static')
    bg = RGBColor(0xFD, 0xEB, 0xD0) if hl else (RGBColor(0xF5, 0xF7, 0xFB) if ri % 2 else RGBColor(255, 255, 255))
    if r[0] == 'total':
        bg = RGBColor(0xE3, 0xEA, 0xF5)
    put(tb.cell(ri, 0), [(x_, 8, True, DARK) for x_ in r[0].split('\n')], bg)
    for ci in (1, 2, 3):
        txt, v = r[ci]
        lines = []
        for part in txt.split('\n'):
            if part:
                lines.append((part, 6.5, False, RED if part.startswith('off') else DARK))
        if v is not None:
            lines.append(('%.3f µJ' % v, 8.5 if r[0] == 'total' else 8, True, RED if (hl and ci == 3) else DARK))
        elif txt == '–':
            lines = [('–', 8, False, DARK)]
        put(tb.cell(ri, ci), lines, bg)
    tb.rows[ri].height = I(0.26 if r[0] in ('eFPGA dyn', 'eFPGA static', 'total') else 0.38)
MS.text(s, 5.75, 4.45, 3.6, 0.5, [('only the CPU static row differs between A and B: in A the CPU keeps leaking while the FPGA '
                                          'runs, in B it is off. "read result" = the CPU reads the output once at the end.', 6.5, False)])
MS.picture(s, png, 5.75, 1.45, 3.8)
p.save(f)
print('slide 3: aes %s E_soc %.4f +DRAM %.4f +CPU %.4f -> A %.4f B %.4f CPU %.4f NCF A %.4f B %.4f'
      % (V, E0, Ed, Ecs, EA, EB, Ec, NA, NB))
for m in P:
    print('  %-9s eFPGA %.4f / %.4f  CPU %.4f / %.4f  DRAM %.4f / %.4f (dyn / static)' % ((m,) + P[m]))
