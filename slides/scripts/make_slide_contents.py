"""Slide 2: table of contents in two columns (owner 2026-12-01, as the owner's earlier deck): 01 Introduction,
02 Related Works, 03 Methodology, 04 Results, each number in its part's colour (sections.py), with the slides of each part.
Run from anywhere: python3 slides/scripts/make_slide_contents.py"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_ab_slides as MS  # noqa: E402
from slide_shapes import rect, MSO_ANCHOR, DARK, BLUE  # noqa: E402
from sections import SECTIONS, ranges  # noqa: E402

r = ranges(MS.SL)
f, p, s = MS.fresh('02_contents', '2', 'Contents')
MS.text(s, 0.8, 0.85, 8.8, 0.35, [('Table of contents', 16, True)])
for i, (num, name, col, _) in enumerate(SECTIONS):
    x, y = 1.0 + (i % 2) * 4.4, 1.6 + (i // 2) * 1.45
    rect(s, x, y, 1.25, 1.0, None, [[(num, 44, True, col)]], anchor=MSO_ANCHOR.MIDDLE)
    rect(s, x + 1.3, y, 2.9, 1.0, None, [[(name, 18, True, DARK)]] +
         ([[('slides %d - %d' % r[i], 9, False, BLUE)]] if i in r else []), anchor=MSO_ANCHOR.MIDDLE)
p.save(f)
print('slide 2: contents', r)
