"""Slide 3: aes V3301, CPU alone vs SoC, energy with the two accounting modes A and B side by side.
Every number read from the published tables of this repository (k103 data, 2026-11-30)."""
import csv
import os
import shutil
import sys

from lxml import etree
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.oxml.ns import qn
from pptx.util import Inches as I, Pt

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ab_data as AB  # noqa: E402

SUS = AB.SUS
B_, V_ = 'aes', 'V3301'
f = SUS + '/slides/04_comparing_scenario/slide.pptx'
p = Presentation(f); s = p.slides[0]
BLUE = RGBColor(0x4A, 0x86, 0xE8); GREY = RGBColor(0x5F, 0x67, 0x73); LGREY = RGBColor(0xB8, 0xC0, 0xCC)
DARK = RGBColor(31, 41, 55); WHITE = RGBColor(255, 255, 255); GREEN = RGBColor(0x1E, 0x8E, 0x3E)
PANEL = RGBColor(0xEE, 0xF2, 0xFA)
DGREY, LGREY2 = RGBColor(0x4B, 0x55, 0x63), RGBColor(0xA9, 0xB2, 0xBE)
DBLUE, LBLUE = RGBColor(0x1C, 0x4E, 0x9C), RGBColor(0x8F, 0xB5, 0xF2)
ORD, ORL = RGBColor(0xC5, 0x5A, 0x11), RGBColor(0xF4, 0xB1, 0x83)


def one(path, **kv):
    return next(r for r in csv.DictReader(open(SUS + path)) if all(r[k] == v for k, v in kv.items()))


imp = one('/soc/sustainability/implementation_results.csv', benchmark=B_, variant=V_)
n5 = next(r for r in csv.DictReader(open(SUS + '/soc/sustainability/single_design_ncf.csv'))
          if r['benchmark'] == B_ and r['variant'] == V_ and abs(float(r['alpha']) - 0.5) < 1e-9)
Tc, Tce = float(imp['T_cpu_us']), float(n5['T_cpu_e2e_us'])
Ts, Tse = float(imp['T_soc_us']), float(n5['T_soc_e2e_us'])
Pd, Pst, s_ = float(imp['P_fpga_dyn_W']), float(imp['P_fpga_static_W']), float(n5['s'])
Af, Acpu = float(n5['A_fpga_mm2']), float(n5['A_cpu_mm2'])


def cpu(path, case):
    r = one(path, benchmark=B_, opt='O3', case=case)
    dd, ds = float(r['dyn_dram_uJ']), float(r['static_dram_uJ'])
    return dict(cd=float(r['dynamic_total_uJ']) - dd, cs=float(r['static_total_uJ']) - ds, dd=dd, ds=ds,
                T=float(r['core_roi_time_us']))


k = cpu('/cpu_alone/cpu_dram_case_all_columns.csv', 'cold')
c = cpu('/cpu_alone/cpu_dram_case_all_columns.csv', 'consume_cached')
rd = cpu('/soc/cpu_reads_result/cpu_reads_result_all_columns.csv', 'consume_dram')
CPU = [k['cd'] + c['cd'], k['cs'] + c['cs'], k['dd'] + c['dd'], k['ds'] + c['ds']]
Ece = float(n5['E_cpu_e2e_total_uJ'])
assert abs(sum(CPU) - Ece) < 2e-3
P_dram, P_cst = k['ds'] / k['T'], k['cs'] / k['T']
leak = float(n5['E_soc_e2e_total_uJ']) - float(imp['E_soc_e2e_total_uJ'])     # eFPGA static while the CPU reads
E_run_dram, E_run_cpu = float(n5['E_dram_static_fpga_run_uJ']), float(n5['E_cpu_static_fpga_run_uJ'])
assert abs(E_run_dram - P_dram * Ts) < 2e-3 and abs(E_run_cpu - P_cst * Ts) < 2e-3
SOC = {}
for m in AB.MODES:
    SOC[m] = [float(imp['E_accel_dyn_uJ']), float(imp['E_efpga_static_uJ']) + leak, rd['cd'],
              rd['cs'] + (E_run_cpu if m == 'A' else 0.0), float(imp['E_L2_DRAM_dyn_uJ']) + rd['dd'], rd['ds'] + E_run_dram]
    assert abs(sum(SOC[m]) - float(n5['E_soc_e2e_%s_uJ' % m])) < 2e-3, (m, sum(SOC[m]))
E = {m: float(n5['E_soc_e2e_%s_uJ' % m]) for m in AB.MODES}
NCF = {(m, a): a * (1 + Af / Acpu) + (1 - a) * E[m] / Ece for m in AB.MODES for a in AB.ALPHAS}
assert all(abs(NCF[(m, 0.5)] - float(n5['NCF_fw_' + m])) < 2e-4 for m in AB.MODES)
emb = 0.5 * (1 + Af / Acpu)

# --- start from the template frame, keep only the frame shapes ---
shutil.copy(os.path.join(SUS, 'slides', 'scripts', 'frame.pptx'), f)
p = Presentation(f); s = p.slides[0]
keep = {'334', '335', '336', '337'}
for x in list(s.shapes):
    if not (';' in x.name and x.name.split(';')[1] in keep):
        x._element.getparent().remove(x._element)
for x in s.shapes:
    if x.name.endswith(';335;p17'):
        x.text_frame.paragraphs[0].runs[0].text = '4'
    if x.name.endswith(';337;p17'):
        x.text_frame.paragraphs[0].runs[0].text = 'Comparing Scenario'


def noshadow(sh):
    etree.SubElement(sh._element.spPr, qn('a:effectLst'))
    st = sh._element.find(qn('p:style'))
    if st is not None:
        sh._element.remove(st)


def rect(x, y, w, h, fill, text='', sz=7, bold=True, col=WHITE, shape=MSO_SHAPE.RECTANGLE, align=PP_ALIGN.CENTER):
    b = s.shapes.add_shape(shape, I(x), I(y), I(w), I(h)); noshadow(b)
    if fill is None:
        b.fill.background()
    else:
        b.fill.solid(); b.fill.fore_color.rgb = fill
    b.line.fill.background()
    tf = b.text_frame; tf.word_wrap = True; tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    for mm in ('margin_left', 'margin_right', 'margin_top', 'margin_bottom'):
        setattr(tf, mm, I(0.02))
    for i, line in enumerate(text.split('\n') if text else []):
        para = tf.paragraphs[0] if i == 0 else tf.add_paragraph(); para.alignment = align
        r = para.add_run(); r.text = line; r.font.size = Pt(sz); r.font.bold = bold; r.font.name = 'Arial'
        r.font.color.rgb = col
    return b


def text(x, y, w, h, t, sz=8, bold=False, col=DARK, align=PP_ALIGN.LEFT):
    return rect(x, y, w, h, None, t, sz, bold, col, align=align)


text(0.8, 0.95, 8.7, 0.25, "aes, best design V3301  ·  CPU alone vs SoC", 13, True)

# panel 1: time
rect(0.78, 1.5, 4.0, 2.0, PANEL, shape=MSO_SHAPE.ROUNDED_RECTANGLE).adjustments[0] = 0.06
text(0.9, 1.56, 3.0, 0.18, "Time (µs)", 9, True)
X0, WMAX = 1.7, 2.35; kk = WMAX / Tce
for y, lab, segs, tot in ((1.85, "CPU alone", [(Tc, GREY, "computes"), (Tce - Tc, LGREY, "")], Tce),
                          (2.3, "SoC", [(Ts, BLUE, "FPGA"), (Tse - Ts, LGREY, "")], Tse)):
    text(0.9, y + 0.07, 0.8, 0.18, lab, 8, True)
    x = X0
    for v, cc, t in segs:
        rect(x, y, max(v * kk, 0.04), 0.32, cc, t if v * kk > 0.5 else '', 7)
        x += max(v * kk, 0.04)
    text(x + 0.06, y + 0.07, 0.6, 0.18, "%.3f" % tot, 8, True)
rect(0.95, 2.78, 0.13, 0.11, BLUE); text(1.12, 2.75, 1.25, 0.3, "CPU starts it, FPGA reads,\ncomputes, writes", 6.2)
rect(2.45, 2.78, 0.13, 0.11, GREY); text(2.62, 2.75, 0.75, 0.16, "CPU computes", 6.2)
rect(3.35, 2.78, 0.13, 0.11, LGREY); text(3.52, 2.75, 1.2, 0.3, "CPU reads\nthe output", 6.2)
text(0.95, 3.12, 3.7, 0.18, "SoC is %.2f× faster" % (Tce / Tse), 8, True, GREEN)

# panel 2: energy, everything counted (DRAM on both sides), A and B side by side
rect(4.88, 1.5, 4.67, 2.0, PANEL, shape=MSO_SHAPE.ROUNDED_RECTANGLE).adjustments[0] = 0.06
text(5.0, 1.56, 4.5, 0.18, "Energy (µJ)  ·  DRAM counted on both sides", 9, True)
X1, W1 = 5.72, 3.15; k1 = W1 / Ece
COLS_CPU = (DGREY, LGREY2, ORD, ORL)
COLS_SOC = (DBLUE, LBLUE, DGREY, LGREY2, ORD, ORL)
for y, lab, segs, cols, tot in ((1.83, "CPU alone", CPU, COLS_CPU, Ece),
                                (2.23, "SoC, A", SOC['A'], COLS_SOC, E['A']),
                                (2.63, "SoC, B", SOC['B'], COLS_SOC, E['B'])):
    text(5.0, y + 0.06, 0.72, 0.18, lab, 7.5, True)
    x = X1
    for v, cc in zip(segs, cols):
        w = v * k1
        rect(x, y, max(w, 0.012), 0.3, cc, "%.2f" % v if w > 0.27 else '', 6.3, True, WHITE if cc in (DGREY, DBLUE, ORD) else DARK)
        x += max(w, 0.012)
    text(x + 0.05, y + 0.06, 0.5, 0.18, "%.3f" % tot, 7.5, True)
yl = 2.99
for xl, cc, t in ((5.02, DBLUE, "eFPGA dyn"), (5.6, LBLUE, "eFPGA static"), (6.3, DGREY, "CPU dyn"), (6.8, LGREY2, "CPU static"),
                  (7.43, ORD, "L2/DRAM dyn"), (8.13, ORL, "DRAM static")):
    rect(xl, yl + 0.02, 0.1, 0.09, cc); text(xl + 0.12, yl, 0.68, 0.14, t, 5.8)
text(5.02, 3.14, 3.3, 0.32, "while the FPGA runs (%.3f µs): DRAM static %.2f W × T = %.4f (A and B),\nCPU static without DRAM %.2f W × T = %.4f (A only)"
     % (Ts, P_dram, E_run_dram, P_cst, E_run_cpu), 5.8)
text(8.35, 3.12, 1.2, 0.34, "SoC uses %.1f× (A)\n/ %.1f× (B) less" % (Ece / E['A'], Ece / E['B']), 7.2, True, GREEN)

# panel 3: power, area, NCF
rect(0.78, 3.6, 8.77, 1.32, PANEL, shape=MSO_SHAPE.ROUNDED_RECTANGLE).adjustments[0] = 0.06
text(0.9, 3.65, 3.0, 0.18, "Power and area", 9, True)
pw = [("accelerator, dynamic", "%.1f mW" % (Pd * 1e3)),
      ("eFPGA static  (s = %.2f %% %s of the chip)" % (s_ * 100, n5['s_res']), "%.1f mW" % (s_ * Pst * 1e3)),
      ("CPU static without DRAM / DRAM static (McPAT)", "%.2f / %.2f W" % (P_cst, P_dram)),
      ("eFPGA area  (s × die)", "%.2f mm²" % Af),
      ("CPU area  (McPAT processor area)", "%.2f mm²" % Acpu)]
y = 3.88
for t, v in pw:
    text(0.95, y, 2.9, 0.16, t, 7); text(3.55, y, 1.0, 0.16, v, 7, True, DARK, PP_ALIGN.RIGHT); y += 0.17
text(4.85, 3.65, 3.0, 0.18, "NCF  (fixed work, α = 0.5)", 9, True)
text(4.9, 3.87, 4.6, 0.16, "NCF = α (1 + A_fpga / A_cpu) + (1 − α) E_soc / E_cpu;   embodied 0.5 × (1 + %.2f / %.2f) = %.4f"
     % (Af, Acpu, emb), 6.8)
for i, m in enumerate(AB.MODES):
    yy = 4.08 + i * 0.36
    text(4.9, yy, 4.6, 0.16, "%s:  operational 0.5 × %.4f / %.4f = %.4f   →   NCF = %.4f"
         % (m, E[m], Ece, 0.5 * E[m] / Ece, NCF[(m, 0.5)]), 8, True, GREEN if NCF[(m, 0.5)] < 1 else DARK)
    text(4.9, yy + 0.17, 4.6, 0.14, "α = 0.2: %.4f   ·   α = 0.8: %.4f" % (NCF[(m, 0.2)], NCF[(m, 0.8)]), 6.5)
p.save(f)
print('slide 4: CPU %.4f  SoC A %.4f B %.4f  NCF A %.4f B %.4f' % (Ece, E['A'], E['B'], NCF[('A', 0.5)], NCF[('B', 0.5)]))
