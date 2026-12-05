"""Slide 8: the accelerator top as a skeleton (the same for every benchmark) and why each interface number was chosen
(owner 2026-12-01: version A, without 'result' / 'on-chip arrays' / 'unchanged' in the code panel).
Sources of the reasons (eFPGA-CPU docs/report_fa.md): 256 bit = Arm DSU-110 TRM CLUSTERCFR.ACPW (modelling assumption M31);
burst 2 = DSU-110 TRM Table 10-1 "Max_Transaction_Bytes 64" (§3.1); 16 in flight = our interface study (§15.47: 4 slower,
16 = 32 in speed, ~150 LUT less); II=1, 32-bit addresses, LUT RAM buffers = Vitis HLS UG1399 (§15.38, §15.41);
conservative mode off = AMBA AXI spec A2.6 (§15.41). The pragmas are asserted in every wrapper below.
Run from anywhere: python3 slides/scripts/make_slide_top_code.py"""
import glob
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_ab_slides as MS  # noqa: E402
from slide_shapes import rect, MSO_SHAPE, MSO_ANCHOR, PANEL, LB, DARK, BLUE, GREY, C  # noqa: E402

SUS = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
W = sorted(glob.glob(os.path.join(SUS, 'simulation', '3_fpga', 'interface', '*', 'src', '*_top.cpp')))
assert len(W) == 9, W
for w in W:
    t = open(w).read()
    assert 'max_read_burst_length=2' in t and 'max_write_burst_length=2' in t, w
    assert 'num_read_outstanding=NUM_OUTSTANDING' in t and 'num_write_outstanding=NUM_OUTSTANDING' in t, w
    assert re.search(r'#pragma HLS PIPELINE II=1', t), w
PR = C(0x2B, 0x6C, 0xD9)
SKEL = [('void accel_top(in1, ..., inN, result) {', DARK),
        ('  in1 ... inN  -> read_port   (burst 2, 16 in flight)', PR),
        ('  result       -> write_port  (burst 2, 16 in flight)', PR),
        ('  addresses, start, done -> AXI-Lite control', PR),
        ('', DARK),
        ('  read all                         PIPELINE II=1', DARK),
        ('  kernel(...)', DARK),
        ('  write all                        PIPELINE II=1', DARK),
        ('}', DARK)]
WHY = [('port width', '256 bit', 'the ACP port of the CPU can be 256 bit wide', 'Arm DSU-110 TRM, CLUSTERCFR.ACPW'),
       ('burst length', '2 beats', 'ACP takes at most 64 B per request = 2 × 32 B', 'DSU-110 TRM Table 10-1'),
       ('requests in flight', '16', 'measured: 4 too slow, 16 as fast as 32 and smaller', 'our study (4 / 8 / 16 / 32)'),
       ('copy loops', 'PIPELINE II=1', 'one 32 B beat every clock = full port speed', 'Vitis HLS UG1399'),
       ('addresses', '32 bit', 'smaller interface; buffers in the low 4 GiB', 'Vitis HLS UG1399'),
       ('port buffers', 'LUT RAM', 'no block RAM spent on the port', 'Vitis HLS UG1399'),
       ('conservative mode', 'off', 'write request may go before all its data: AXI allows it', 'AMBA AXI spec A2.6')]

f, p, s = MS.fresh('13_top_code', '8', 'Top code')
rect(s, 0.8, 1.0, 4.6, 3.5, PANEL, [[(t if t else ' ', 9.5, False, c, 'm')] for t, c in SKEL],
     shape=MSO_SHAPE.ROUNDED_RECTANGLE, anchor=MSO_ANCHOR.MIDDLE)
y = 0.95
for a, v, why, src in WHY:
    rect(s, 5.55, y, 4.05, 0.5, LB, [[(a + ': ', 9, True, DARK), (v, 9, True, BLUE)],
                                     [(why, 7.5, False, DARK), ('  (' + src + ')', 6.5, False, GREY)]],
         shape=MSO_SHAPE.ROUNDED_RECTANGLE, anchor=MSO_ANCHOR.MIDDLE)
    y += 0.54
p.save(f)
print('slide 8: skeleton + %d reasons, pragmas checked in %d wrappers' % (len(WHY), len(W)))
