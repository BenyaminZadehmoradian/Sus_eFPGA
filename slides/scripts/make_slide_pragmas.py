"""Slide 9: the HLS pragmas of the design space exploration, by group, one line each (owner 2026-12-01: general, version B,
no design counts, no footnote). Every pragma named here is checked to occur in the DSE tables of the 9 benchmarks
(simulation/3_fpga/design_space/data/dse/*/all_columns.csv, column 'pragmas'); BIND_OP = set_directive_bind_op + config_op (same function).
Run from anywhere: python3 slides/scripts/make_slide_pragmas.py"""
import csv
import glob
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_ab_slides as MS  # noqa: E402
from slide_shapes import rect, MSO_SHAPE, MSO_ANCHOR, LB, DARK, BLUE, ORA, WHITE, C  # noqa: E402

SUS = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
KEY = {'set_directive_pipeline': 'PIPELINE', 'set_directive_unroll': 'UNROLL', 'set_directive_loop_flatten': 'LOOP_FLATTEN',
       'set_directive_array_partition': 'ARRAY_PARTITION', 'set_directive_array_reshape': 'ARRAY_RESHAPE',
       'set_directive_bind_storage': 'BIND_STORAGE', 'set_directive_allocation': 'ALLOCATION', 'set_directive_bind_op': 'BIND_OP',
       'config_op': 'BIND_OP', 'set_directive_expression_balance': 'EXPRESSION_BALANCE', 'set_directive_inline': 'INLINE',
       'set_directive_disaggregate': 'DISAGGREGATE', 'set_directive_latency': 'LATENCY', 'set_directive_performance': 'PERFORMANCE',
       'set_directive_dataflow': 'DATAFLOW', 'set_clock_uncertainty': 'clock uncertainty', 'config_array_partition': 'config',
       'config_rtl': 'config', 'config_compile': 'config'}
used = set()
NINE = ['aes', 'gemm', 'gemm_blocked', 'knn', 'nw', 'spmv_ellpack', 'stencil2d', 'stencil3d', 'viterbi']
files = [os.path.join(SUS, 'simulation', '3_fpga', 'design_space', 'data', 'dse', b, 'all_columns.csv') for b in NINE]
for f in files:
    for r in csv.DictReader(open(f)):
        used |= {KEY[d.split()[0]] for d in r['pragmas'].split(' ; ') if d.strip()}
GROUPS = [('Loops', [('PIPELINE', 'start a new iteration every II cycles'), ('UNROLL', 'copy the loop body: N iterations at once'),
                     ('LOOP_FLATTEN', 'keep or merge nested loops')]),
          ('Memory', [('ARRAY_PARTITION', 'split an array into banks: more reads per cycle'),
                      ('BIND_STORAGE', 'block RAM or LUT RAM, 1 or 2 ports'), ('ARRAY_RESHAPE', 'wider words instead of banks')]),
          ('Operators', [('BIND_OP', 'multiplier on DSP or LUT, its latency'), ('ALLOCATION', 'at most k multipliers'),
                         ('EXPRESSION_BALANCE', 'reorder additions')]),
          ('Functions and tool', [('INLINE', 'merge a function into its caller'), ('DISAGGREGATE', 'split a struct into its fields'),
                                  ('clock uncertainty', 'extra timing margin for 100 MHz'),
                                  ('DATAFLOW, LATENCY, PERFORMANCE, config', 'used in only a few designs')])]
for _, items in GROUPS:
    for k, _ in items:
        for x in k.split(', '):
            assert x in used, x
assert used == {x for _, items in GROUPS for k, _ in items for x in k.split(', ')}, used
GC = [BLUE, C(0x2E, 0x7D, 0x32), ORA, C(0x6B, 0x72, 0x80)]

f, p, s = MS.fresh('14_pragmas', '9', 'Pragmas')
MS.text(s, 0.8, 0.85, 8.8, 0.3, [('HLS pragmas we used in the design space exploration', 12, True)])
for n, (g, items) in enumerate(GROUPS):
    x, y = 0.8 + (n % 2) * 4.45, 1.25 + (n // 2) * 1.62
    rect(s, x, y, 4.35, 0.32, GC[n], [[(g, 10, True, WHITE)]], anchor=MSO_ANCHOR.MIDDLE, shape=MSO_SHAPE.ROUNDED_RECTANGLE)
    L = []
    for k, w in items:
        L += [[(k, 8.5, True, GC[n])], [(w, 7.5, False, DARK)]]
    rect(s, x, y + 0.36, 4.35, 1.18, LB, L, shape=MSO_SHAPE.ROUNDED_RECTANGLE, anchor=MSO_ANCHOR.MIDDLE)
p.save(f)
print('slide 9: %d pragma kinds, all found in the DSE tables of %d benchmarks' % (len(used), len(files)))
