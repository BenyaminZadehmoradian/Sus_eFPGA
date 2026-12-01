"""Slide 10: what we changed in the MachSuite benchmarks (owner 2026-12-01, version B). The changes are the result of
diff machsuite/<file> variants/int32/<file> in eFPGA-CPU (gemm.h, spmv.h, viterbi.h: '#define TYPE int32_t' only;
md.h: TYPE, lj1, lj2; md.c: 1.0/ -> 1/ and 'continue' for distance 0; aes, nw, stencil2d, stencil3d: upstream kernel).
Sus has no MachSuite copies, so they are written here as text. Run from anywhere: python3 slides/scripts/make_slide_bench_changes.py"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_ab_slides as MS  # noqa: E402
from slide_shapes import rect, MSO_SHAPE, MSO_ANCHOR, LB, PANEL, DARK, BLUE, ORA, WHITE, C  # noqa: E402

GRN = C(0x2E, 0x7D, 0x32)
GROUPS = [('No change', GRN, 'aes, nw, stencil2d, stencil3d', 'already integer in MachSuite (uint8, char, int32)'),
          ('Number type only', BLUE, 'gemm, gemm_blocked, spmv_ellpack, viterbi', 'double → int32: one line (#define TYPE) in the header'),
          ('Number type + 4 small changes', ORA, 'knn', 'double → int32, lj1 1.5 → 1, lj2 2.0 → 2, 1.0/x → 1/x, skip distance 0')]
SAME = [('Kernel code and sizes', 'MachSuite, unchanged except the changes above'),
        ('Wrapper around the kernel', 'the same for every benchmark (slides 12, 13): read all, kernel, write all; output in its own buffer'),
        ('Input data', 'our own, over the whole value range that fits in int32 without overflow; problem constants kept'),
        ('Same on both sides', 'the CPU runs the same kernel on the same data')]

f, p, s = MS.fresh('11_benchmark_changes', '10', 'Benchmarks')
MS.text(s, 0.8, 0.85, 8.8, 0.3, [('What we changed in the MachSuite benchmarks', 12, True)])
x = 0.8
for a, col, who, what in GROUPS:
    rect(s, x, 1.25, 2.85, 0.36, col, [[(a, 10, True, WHITE)]], anchor=MSO_ANCHOR.MIDDLE, shape=MSO_SHAPE.ROUNDED_RECTANGLE)
    rect(s, x, 1.65, 2.85, 1.0, LB, [[(who, 9, True, col)], [(what, 7.5, False, DARK)]], shape=MSO_SHAPE.ROUNDED_RECTANGLE, anchor=MSO_ANCHOR.MIDDLE)
    x += 2.97
for k, (a, b) in enumerate(SAME):
    rect(s, 0.8 + (k % 2) * 4.45, 2.85 + (k // 2) * 0.78, 4.35, 0.7, PANEL, [[(a, 9, True, DARK)], [(b, 7.5, False, DARK)]],
         shape=MSO_SHAPE.ROUNDED_RECTANGLE, anchor=MSO_ANCHOR.MIDDLE)
p.save(f)
print('slide 10: benchmark changes')
