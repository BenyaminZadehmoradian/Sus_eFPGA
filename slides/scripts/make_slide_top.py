"""Slide 7: the top module of every benchmark as a timeline of one run (owner 2026-12-01: version C).
read all -> compute -> write all, no overlap; the read and write loops of the wrapper are #pragma HLS PIPELINE II=1,
ports max_*_burst_length=2 and num_*_outstanding=NUM_OUTSTANDING = 16 (-DNUM_OUTSTANDING=16, soc/method/worked_example.md)
(soc/accelerator_wrapper/<b>/src/<b>_top.cpp). Run from anywhere: python3 slides/scripts/make_slide_top.py"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from slide_shapes import *  # noqa: F401,F403,E402
from slide_shapes import C  # noqa: E402
import make_ab_slides as MS  # noqa: E402

SUS = MS.AB.SUS
W_ = os.path.join(SUS, 'soc/accelerator_wrapper')
for b in sorted(os.listdir(W_)):                       # every wrapper: copy loops pipelined with II=1
    src = os.path.join(W_, b, 'src')
    if os.path.isdir(src):
        code = ''.join(open(os.path.join(src, x)).read() for x in os.listdir(src) if x.endswith('_top.cpp'))
        assert '#pragma HLS PIPELINE II=1' in code and 'max_read_burst_length=2' in code and 'num_read_outstanding=NUM_OUTSTANDING' in code, b
C2 = dict(align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, shape=MSO_SHAPE.ROUNDED_RECTANGLE)
f, p, s = MS.fresh('07_top_module', '7', 'Top module')
rect(s, 0.8, 0.88, 8.8, 0.35, None, [[('<benchmark>_top  ·  ', 12.5, True, DARK), ('read all  →  compute  →  write all', 12.5, True, BLUE)]])
x0, W = 2.45, 7.05
rows = [('CPU', [(0.0, 0.07, GR, ['start'])]), ('FPGA read port', [(0.07, 0.27, BLUE, ['read every input array once', 'PIPELINE II=1', 'burst 2 · outstanding 16'])]),
        ('FPGA compute', [(0.34, 0.40, ORA, ['kernel()  on on-chip RAM'])]), ('FPGA write port', [(0.74, 0.19, BLUE, ['write the output', 'PIPELINE II=1', 'burst 2 · outstanding 16'])])]
rows[0][1].append((0.93, 0.07, GR, ['done']))
for i, (name, segs) in enumerate(rows):
    y = 1.4 + i * 0.6
    rect(s, 0.8, y, 1.6, 0.52, None, [[(name, 10, True, DARK)]], anchor=MSO_ANCHOR.MIDDLE)
    rect(s, x0, y + 0.24, W, 0.04, C(0xD1, 0xD5, 0xDB), [])
    for a, w, col, lab in segs:
        rect(s, x0 + a * W, y, w * W, 0.52, col, [[(lab[0], 8, True, WHITE)]] + [[(t, 7, False, WHITE)] for t in lab[1:]], **C2)
yb = 1.4 + 4 * 0.6 - 0.02
for a, w, lab in ((0.07, 0.27, 'T_read'), (0.34, 0.40, 'T_compute'), (0.74, 0.19, 'T_write')):
    rect(s, x0 + a * W + 0.02, yb, w * W - 0.04, 0.05, DARK, [])
    rect(s, x0 + a * W, yb + 0.06, w * W, 0.25, None, [[(lab, 9, True, DARK)]], align=PP_ALIGN.CENTER)
rect(s, 0.8, yb + 0.4, 8.8, 0.42, PANEL, [[('One run = T_read + T_compute + T_write, one after the other (no overlap).  ', 9, True, DARK),
                                             ('Same for every benchmark; only kernel() and the arrays change.', 8.5, False, GREY)]], **C2)
p.save(f)
print('slide 7: top module timeline')
