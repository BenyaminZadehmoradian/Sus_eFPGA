"""Slide 11: how we know the output of every design is right (owner 2026-12-01).
Numbers: DSE tables simulation/3_fpga/design_space/data/dse/*/all_columns.csv (chk_F_function = C simulation + C/RTL cosim against the golden output,
out_axi_check = output rebuilt from the AXI write channel); simulation/3_fpga/implementation/data/implementation_results.csv (status_acp =
SoC simulation with the output read back from memory, netlist_output_vs_RTL = routed netlist run). Extra data sets and the
negative controls come from eFPGA-CPU report 15.72 (k71: 217 cosims), 15.80 (k89: 92 whole flows), 15.82 (k92) and
15.85 (k97, knn check set); they are constants here (EXTRA), checked against nothing in this repository.
Run from anywhere: python3 slides/scripts/make_slide_output_check.py"""
import collections
import csv
import glob
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_ab_slides as MS  # noqa: E402
from slide_shapes import rect, MSO_SHAPE, MSO_ANCHOR, PP_ALIGN, LB, DARK, BLUE, GREY, WHITE, C  # noqa: E402

SUS = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
dse = [r for f in sorted(glob.glob(os.path.join(SUS, 'simulation', '3_fpga', 'design_space', 'data', 'dse', '*', 'all_columns.csv'))) for r in csv.DictReader(open(f))]
imp = list(csv.DictReader(open(os.path.join(SUS, 'simulation', '3_fpga', 'implementation', 'data', 'implementation_results.csv'))))
F = collections.Counter(r['chk_F_function'] for r in dse)
n_imp = len(imp); assert all(r['status_acp'] == 'OK' for r in imp)
pw = [r for r in imp if r['status_power'] == 'OK']; assert all(r['netlist_output_vs_RTL'] == 'PASS' for r in pw)
GRN = C(0x2E, 0x7D, 0x32)
STEPS = [('1  C simulation', 'wrapper + unchanged kernel', 'output = golden'),
         ('2  C/RTL cosim', 'the RTL made by HLS, same test bench', 'output = golden'),
         ('3  AXI write channel', 'output rebuilt from the words the RTL writes', 'output = golden'),
         ('4  SoC simulation', 'RTL + interface path + memory model', 'memory after the run = golden'),
         ('5  routed netlist', 'the design after place and route', '= golden, every write at the same clock as the RTL')]
WHERE = ['every design of the DSE (%s); a design that fails is dropped' % format(len(dse), ','),
         'every implemented design (%d)' % n_imp, 'every design with power (%d)' % len(pw)]

f, p, s = MS.fresh('16_output_check', '11', 'Output check')
MS.text(s, 0.8, 0.85, 8.8, 0.3, [('How we know the output is right: golden = output of the unchanged MachSuite kernel on the same data', 11, True)])
x = 0.8
for i, (a, b, c) in enumerate(STEPS):
    rect(s, x, 1.3, 1.68, 1.25, LB, [[(a, 9, True, BLUE)], [(b, 7.5, False, DARK)], [(c, 7.5, True, GRN)]],
         shape=MSO_SHAPE.ROUNDED_RECTANGLE, anchor=MSO_ANCHOR.MIDDLE)
    if i < 4:
        MS.text(s, x + 1.66, 1.75, 0.16, 0.3, [('›', 14, True)])
    x += 1.78
for (x0, x1, t) in ((0.8, 6.14, WHERE[0]), (6.14, 7.92, WHERE[1]), (7.92, 9.7, WHERE[2])):
    rect(s, x0, 2.62, x1 - x0 - 0.1, 0.3, C(0xE8, 0xF5, 0xE9), [[(t, 7.5, True, GRN)]], anchor=MSO_ANCHOR.MIDDLE, align=PP_ALIGN.CENTER)
EXTRA = [('Other input data', ['the published designs again on extra data sets: 217 cosims and 92 whole flows, all PASS']),
         ('Does the check catch errors?', ['we broke designs on purpose (an input forced to 0): the check FAILS']),
         ('knn', ['its normal output is all 0, so an extra check set with non-zero output: 13 knn designs, all PASS'])]
x = 0.8
for a, L in EXTRA:
    rect(s, x, 3.1, 2.86, 1.2, LB, [[(a, 9.5, True, DARK)]] + [[(t, 8, False, DARK)] for t in L],
         shape=MSO_SHAPE.ROUNDED_RECTANGLE, anchor=MSO_ANCHOR.MIDDLE)
    x += 2.97
p.save(f)
print('slide 11: DSE %d designs (F FAIL %d), implemented %d, with power %d' % (len(dse), F['FAIL'], n_imp, len(pw)))
