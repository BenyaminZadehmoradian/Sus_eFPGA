import csv
from pptx import Presentation
from pptx.util import Inches as I, Pt
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.oxml.ns import qn
from lxml import etree

import os
SUS = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
f = SUS + '/slides/21_benchmarks/slide.pptx'; p = Presentation(f); s = p.slides[0]
DARK = RGBColor(31, 41, 55); WHITE = RGBColor(255, 255, 255); GREY = RGBColor(0x6B, 0x72, 0x80)
GREEN = RGBColor(0x1E, 0x8E, 0x3E); LGREEN = RGBColor(0xE3, 0xF4, 0xE8)
RED = RGBColor(0xB4, 0x30, 0x30); LRED = RGBColor(0xFB, 0xE6, 0xE6)

# faster: best design (lowest NCF, alpha 0.5, among the designs faster than the CPU) of each benchmark, end-to-end times from the Sus table
best = {}
for r in csv.DictReader(open(SUS + '/simulation/5_sustainability/data/single_design_ncf.csv')):
    if float(r['alpha']) == 0.5 and r['faster_than_cpu_e2e'] == 'yes' and (r['benchmark'] not in best or float(r['NCF_fw_A']) < float(best[r['benchmark']]['NCF_fw_A'])):
        best[r['benchmark']] = r
NAME = {'gemm': 'gemm_ncubed', 'knn': 'md_knn'}
fast = sorted(((NAME.get(b, b), r['variant'], float(r['T_cpu_e2e_us']), float(r['T_soc_e2e_us'])) for b, r in best.items()),
              key=lambda x: -x[2] / x[3])
# not faster: CPU alone vs the lower bound of the SoC (stage-1 cosim of the fastest design + CPU reading the result from DRAM),
# -O3 (eFPGA-CPU docs/report_fa.md 15.57; fft_strided 15.13 / 15.70: fastest design that fits, 15477 + IO 640 cycles)
slow = [("sort_radix", 500.61, 1177.87), ("sort_merge", 162.34, 585.55), ("kmp", 100.67, 1466.35),
        ("bfs_bulk", 38.01, 102.37), ("bfs_queue", 36.13, 106.81), ("spmv_crs", 18.04, 46.77),
        ("md_grid", 264.16, 584.45), ("fft_strided", 62.82, (15477 + 640) * 0.01 + 6.69)]
slow.sort(key=lambda x: x[2] / x[1])

keep = {'334', '335', '336', '337'}
for x in list(s.shapes):
    if not (';' in x.name and x.name.split(';')[1] in keep):
        x._element.getparent().remove(x._element)
for x in s.shapes:
    if x.name.endswith(';335;p17'):
        x.text_frame.paragraphs[0].runs[0].text = '6'
    if x.name.endswith(';337;p17'):
        x.text_frame.paragraphs[0].runs[0].text = 'Benchmarks'


def noshadow(sh):
    etree.SubElement(sh._element.spPr, qn('a:effectLst'))
    st = sh._element.find(qn('p:style'))
    if st is not None:
        sh._element.remove(st)


def box(x, y, w, h, fill, lines, align=PP_ALIGN.LEFT, shape=MSO_SHAPE.RECTANGLE):
    b = s.shapes.add_shape(shape, I(x), I(y), I(w), I(h)); noshadow(b)
    if shape == MSO_SHAPE.ROUNDED_RECTANGLE:
        b.adjustments[0] = 0.05
    if fill is None:
        b.fill.background()
    else:
        b.fill.solid(); b.fill.fore_color.rgb = fill
    b.line.fill.background()
    tf = b.text_frame; tf.word_wrap = True; tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    for m in ('margin_left', 'margin_right', 'margin_top', 'margin_bottom'):
        setattr(tf, m, I(0.04))
    for i, (t, sz, bold, col) in enumerate(lines):
        para = tf.paragraphs[0] if i == 0 else tf.add_paragraph(); para.alignment = align
        r = para.add_run(); r.text = t; r.font.size = Pt(sz); r.font.bold = bold; r.font.name = 'Arial'
        r.font.color.rgb = col
    return b


box(0.8, 0.92, 8.8, 0.3, None, [("MachSuite benchmarks we tried: is the SoC faster than the CPU alone?", 14, True, DARK)])


# designs tried per benchmark = rows of the DSE table (HLS + C/RTL cosimulation of each pragma set): simulation/3_fpga/design_space/data/dse/<b>/all_columns.csv;
# kernels without a faster design: eFPGA-CPU benchmarks/<b>/results/fpga/dse/dse_all_int32.csv (rows counted 2026-12-01)
NDSE = {}
for b in ('aes', 'gemm', 'gemm_blocked', 'knn', 'nw', 'spmv_ellpack', 'stencil2d', 'stencil3d', 'viterbi'):
    NDSE[NAME.get(b, b)] = sum(1 for _ in csv.DictReader(open(SUS + '/simulation/3_fpga/design_space/data/dse/%s/all_columns.csv' % b)))
NDSE.update({'md_grid': 201, 'sort_radix': 201, 'spmv_crs': 201, 'fft_strided': 251, 'bfs_bulk': 201, 'bfs_queue': 201,
             'sort_merge': 201, 'kmp': 201})


def table(x, y, title, col, bg, head, rows, w):
    box(x, y, sum(w), 0.3, col, [(title, 10, True, WHITE)], shape=MSO_SHAPE.ROUNDED_RECTANGLE)
    y += 0.34
    xx = x
    for wi, h in zip(w, head):
        box(xx, y, wi, 0.3, None, [(l, 7, True, GREY) for l in h.split('\n')], align=PP_ALIGN.CENTER if xx > x else PP_ALIGN.LEFT); xx += wi
    y += 0.32
    n = len(w) - 1
    for i, row in enumerate(rows):
        xx = x
        for j, (wi, c) in enumerate(zip(w, row)):
            box(xx, y, wi, 0.255, bg if i % 2 == 0 else None,
                [(c, 8, j in (0, n), (col if j == n else DARK))], align=PP_ALIGN.LEFT if j == 0 else PP_ALIGN.CENTER)
            xx += wi
        y += 0.255


table(0.8, 1.42, "✓  Faster than the CPU  (%d)" % len(fast), GREEN, LGREEN,
      ["benchmark", "designs\ntried", "best\ndesign", "CPU (µs)", "SoC (µs)", "speedup"],
      [(b, str(NDSE[b]), v, "%.1f" % c, "%.1f" % t, "%.2f×" % (c / t)) for b, v, c, t in fast],
      [1.15, 0.55, 0.6, 0.65, 0.65, 0.6])
table(5.3, 1.42, "✗  Not faster  (%d)" % len(slow), RED, LRED,
      ["benchmark", "designs\ntried", "CPU (µs)", "SoC ≥ (µs)", "slower by"],
      [(b, str(NDSE[b]), "%.1f" % c, "%.1f" % t, "%.1f×" % (t / c)) for b, c, t in slow],
      [1.15, 0.7, 0.75, 0.75, 0.9])
print('designs tried', NDSE, sum(NDSE.values()))
p.save(f)
for x in fast: print(x)
for x in slow: print(x)
