"""Slide 6: latency of one 64-byte transaction, from the CPU config file lines to FPGA cycles, for the case used for every
design (R-U + W-full-U-dw). Config lines: simulation/2_cpu_alone/scripts/config/cortex-a510-FSC.cfg. Owner 2026-12-01: version C.
Run from anywhere: python3 slides/scripts/make_slide_latency.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_ab_slides as MS
from slide_shapes import *  # noqa: F401,F403


def start():
    folder = '10_latency_model'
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

CFGF = os.path.join(MS.AB.SUS, 'simulation/2_cpu_alone/scripts/config/cortex-a510-FSC.cfg')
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
rect(s, 0.8, y + 0.98, 8.8, 0.3, None, [[('cosim stall file: ', 8, True, GREY), ('"read_port rd": "{ delay == 6; }"   "write_port wr": "{ delay == 6; }"', 8, False, DARK, 'm')]])
p.save(f)
print('slide 6: R-U and W-full-U-dw = 51.28 ns = 6 FPGA cycles')
