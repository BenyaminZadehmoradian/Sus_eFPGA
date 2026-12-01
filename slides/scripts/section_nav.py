"""Footer on every slide of a part (owner 2026-12-01: 'show in the slides which part we are in'): the four parts in a row
at the bottom, the current one bold in its colour, the others light. Run AFTER the make_*.py scripts (replaces an old
footer, shape name 'section_nav'). Run from anywhere: python3 slides/scripts/section_nav.py"""
import os
import sys

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.util import Inches, Pt

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sections import SECTIONS, part_of  # noqa: E402

SL = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
LIGHT = RGBColor(0xA9, 0xC4, 0xF5)
n = 0
for d, cur in part_of(SL).items():
    f = os.path.join(SL, d, 'slide.pptx')
    p = Presentation(f); s = p.slides[0]
    for sh in list(s.shapes):
        if sh.name == 'section_nav':
            sh._element.getparent().remove(sh._element)
    if cur is not None:
        tb = s.shapes.add_textbox(Inches(2.0), Inches(5.2), Inches(7.2), Inches(0.35)); tb.name = 'section_nav'
        para = tb.text_frame.paragraphs[0]
        for i, (num, name, col, _) in enumerate(SECTIONS):
            big = i == cur   # the current part: its colour AND a larger font (owner 2026-12-01)
            for t, sz in ((num + ' ', 16 if big else 11), (name + ('     ' if i < 3 else ''), 13 if big else 8.5)):
                r = para.add_run(); r.text = t; r.font.size = Pt(sz); r.font.name = 'Arial'
                r.font.bold = i == cur; r.font.color.rgb = col if i == cur else LIGHT
        n += 1
    p.save(f)
print('section footer on %d slides' % n)
