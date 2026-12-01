"""Slide 2: table of contents (owner 2026-12-01): Introduction, Related Works, Methodology, Results, with the slides of each
part (from the folder numbers). Related Works has no slide yet. Run from anywhere: python3 slides/scripts/make_slide_contents.py"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_ab_slides as MS  # noqa: E402
from slide_shapes import rect, MSO_SHAPE, MSO_ANCHOR, PP_ALIGN, LB, DARK, BLUE, WHITE  # noqa: E402

SL = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
n = {d[3:]: int(d[:2]) for d in os.listdir(SL) if d[:2].isdigit()}
PARTS = [('Introduction', 'carbon footprint, the NCF metric, the project', (n['background_carbon'], n['project'])),
         ('Related Works', 'earlier studies on the sustainability of FPGAs and accelerators', None),
         ('Methodology', 'SoC model, latency, top module, pragmas, benchmarks, output check, FPGA area, energy, design choice',
          (n['soc_model'], n['benchmarks'])),
         ('Results', 'one benchmark, intermittent, co-resident and reprogramming scenarios', (n['one_benchmark'], n['reprogram_ratio']))]

f, p, s = MS.fresh('02_contents', '2', 'Contents')
MS.text(s, 0.8, 0.85, 8.8, 0.35, [('Table of contents', 14, True)])
y = 1.4
for i, (t, sub, rng) in enumerate(PARTS, 1):
    rect(s, 0.8, y, 0.62, 0.62, BLUE, [[(str(i), 18, True, WHITE)]], align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE,
         shape=MSO_SHAPE.ROUNDED_RECTANGLE)
    rect(s, 1.55, y, 8.05, 0.62, LB, [[(t, 13, True, DARK)] + ([('   slides %d - %d' % rng, 9, False, BLUE)] if rng else []),
                                      [(sub, 8.5, False, DARK)]], shape=MSO_SHAPE.ROUNDED_RECTANGLE, anchor=MSO_ANCHOR.MIDDLE)
    y += 0.76
p.save(f)
print('slide 2: contents', [(t, r) for t, _, r in PARTS])
