"""Slide 6: latency of one 64-byte transaction, from the CPU config file lines to FPGA cycles, for the case used for every
design (R-U + W-full-U-dw). Config lines: cpu_alone/config/cortex-a510-FSC.cfg. Owner 2026-12-01: version C.
Run from anywhere: python3 slides/scripts/make_slide_latency.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_ab_slides as MS
from pptx.util import Inches as I, Pt
from pptx.dml.color import RGBColor as C
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
DARK, GREY, BLUE, WHITE = C(0x1F, 0x29, 0x37), C(0x5B, 0x64, 0x72), C(0x4A, 0x86, 0xE8), C(255, 255, 255)
PANEL, LB, ORA, GR = C(0xF2, 0xF4, 0xF7), C(0xE8, 0xF0, 0xFC), C(0xE8, 0x74, 0x3B), C(0x8C, 0x96, 0xA3)
TITLE = [('Latency of one 64-byte transaction  ·  ', DARK), ('config → coherency path → FPGA cycles', BLUE)]


def rect(s, x, y, w, h, fill=None, lines=(), align=PP_ALIGN.LEFT, shape=MSO_SHAPE.RECTANGLE, line=None, anchor=MSO_ANCHOR.TOP):
    b = s.shapes.add_shape(shape, I(x), I(y), I(w), I(h)); b.shadow.inherit = False
    st = b._element.find('{http://schemas.openxmlformats.org/presentationml/2006/main}style')
    if st is not None:
        b._element.remove(st)
    if shape == MSO_SHAPE.ROUNDED_RECTANGLE:
        b.adjustments[0] = 0.08
    if fill is None:
        b.fill.background()
    else:
        b.fill.solid(); b.fill.fore_color.rgb = fill
    if line:
        b.line.color.rgb = line; b.line.width = Pt(1)
    else:
        b.line.fill.background()
    tf = b.text_frame; tf.word_wrap = True; tf.vertical_anchor = anchor
    for m in ('margin_left', 'margin_right', 'margin_top', 'margin_bottom'):
        setattr(tf, m, I(0.05))
    for i, parts in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph(); p.alignment = align
        for t, sz, bold, col, *mono in parts:
            r = p.add_run(); r.text = t; r.font.size = Pt(sz); r.font.bold = bold; r.font.color.rgb = col
            r.font.name = 'Courier New' if mono else 'Arial'
    return b


def arrow(s, x, y, w=0.22, h=0.22, down=False):
    a = s.shapes.add_shape(MSO_SHAPE.DOWN_ARROW if down else MSO_SHAPE.RIGHT_ARROW, I(x), I(y), I(w), I(h))
    a.fill.solid(); a.fill.fore_color.rgb = BLUE; a.line.fill.background(); a.shadow.inherit = False
    st = a._element.find('{http://schemas.openxmlformats.org/presentationml/2006/main}style')   # no theme shadow
    if st is not None:
        a._element.remove(st)


def start():
    folder = '06_latency_model'
    for x in os.listdir(os.path.join(MS.SL, folder)):        # pictures of the earlier version
        if x.endswith('.png') and x != 'slide.png':
            os.remove(os.path.join(MS.SL, folder, x))
    f, p, s = MS.fresh(folder, '6', 'Latency model')
    rect(s, 0.8, 0.9, 8.8, 0.32, None, [[(t, 12.5, True, c) for t, c in TITLE]])
    return folder, f, p, s


CFG = [('frequency = 2.00', 'line 105', '1 cycle = 0.5 ns'),
       ('directory_cache_access_time = 10', 'line 258', 'TD = 10 × 0.5 = 5 ns'),
       ('dram latency = 45', 'line 241', ''),
       ('per_controller_bandwidth = 50', 'line 243', 'DRAM = 45 + 64 B / 50 GB/s = 46.28 ns')]
CASES = [('R-U', 'read, line in no cache', 'TD + DRAM read'), ('W-full-U-dw', 'write, line in no cache, write done only after the DRAM write', 'TD + DRAM write')]

# C: one calculation table, from config line to FPGA cycles
folder, f, p, s = start()
ws = [3.3, 0.9, 3.2, 1.4]; hdr = ['config line (cortex-a510-FSC.cfg)', 'line', 'meaning', 'ns']   # 8.8 in = width of the box below
rows = [('frequency = 2.00', '105', 'CPU clock 2 GHz, 1 cycle = 0.5 ns', '0.5'),
        ('directory_cache_access_time = 10', '258', 'TD: directory lookup, 10 cycles', '5'),
        ('dram latency = 45', '241', 'DRAM access', '45'),
        ('per_controller_bandwidth = 50', '243', '64-byte line at 50 GB/s', '1.28')]

CFGF = os.path.join(MS.AB.SUS, 'cpu_alone/config/cortex-a510-FSC.cfg')
L_ = open(CFGF).read().split('\n')
for txt, ln, _, _ in rows:
    key, val = txt.split(' = ')
    assert L_[int(ln) - 1].split('#')[0].replace(' ', '') == (key.split()[-1] + '=' + val), (ln, L_[int(ln) - 1])
y = 1.4; x = 0.8
for w_, h_ in zip(ws, hdr):
    rect(s, x, y, w_, 0.3, BLUE, [[(h_, 8.5, True, WHITE)]], align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE); x += w_
for i, r in enumerate(rows):
    y += 0.31; x = 0.8
    for j, (w_, v) in enumerate(zip(ws, r)):
        rect(s, x, y, w_, 0.29, LB if i % 2 == 0 else None, [[(v, 8, j == 3, DARK, *(['m'] if j == 0 else []))]],
             align=PP_ALIGN.LEFT if j in (0, 2) else PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE); x += w_
y += 0.36
rect(s, 0.8, y, 8.8, 0.42, None, [[('TD', 8.5, True, BLUE), ('  = tag directory lookup in the DSU (shared unit of the CPU cluster): every ACP request first checks whether a CPU cache '
                                   'holds the line. In our case no cache holds it, so the request goes on to DRAM.', 8, False, DARK)]])
y += 0.55
arrow(s, 4.55, y - 0.12, 0.26, 0.22, down=True)
rect(s, 0.8, y + 0.15, 8.8, 0.8, PANEL, [
    [('R-U', 10, True, BLUE), ('   (read, line in no cache)       TD + DRAM read  = 5 + 45 + 1.28 = 51.28 ns  →  ⌈51.28 / 10⌉ = ', 9, False, DARK), ('6 FPGA cycles', 10, True, BLUE)],
    [(' ', 5, False, DARK)],
    [('W-full-U-dw', 10, True, BLUE), ('   (write done only after the DRAM write)   TD + DRAM write  = 51.28 ns  →  ', 9, False, DARK), ('6 FPGA cycles', 10, True, BLUE)]],
    shape=MSO_SHAPE.ROUNDED_RECTANGLE, anchor=MSO_ANCHOR.MIDDLE)
rect(s, 0.8, y + 0.98, 8.8, 0.3, None, [[('cosim stall file: ', 8, True, GREY), ('"gmem_rd rd": "{ delay == 6; }"   "gmem_wr wr": "{ delay == 6; }"', 8, False, DARK, 'm')]])
p.save(f)
print('slide 6: R-U and W-full-U-dw = 51.28 ns = 6 FPGA cycles')
