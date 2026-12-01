"""Readability (owner 2026-12-01): every text run under 9 pt grows by up to 35 %, at most to 9.5 pt. Not on the title slide,
the SoC model and the top module slides (their boxes have no room). Run ONCE after the make_*.py scripts (it is not
idempotent for very small text). Run from anywhere: python3 slides/scripts/font_floor.py"""
import os
from pptx import Presentation
from pptx.util import Pt

SL = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
SKIP = ('title', 'soc_model', 'top_module', 'coresident_ratio', 'reprogram_ratio')   # run-ratio slides: kept as they were (owner 2026-12-01)


def runs(shapes):
    for sh in shapes:
        if sh.shape_type == 6:
            yield from runs(sh.shapes)
        elif sh.has_text_frame:
            for p in sh.text_frame.paragraphs:
                yield from p.runs
        elif getattr(sh, 'has_table', False) and sh.has_table:
            for r in sh.table.rows:
                for c in r.cells:
                    for p in c.text_frame.paragraphs:
                        yield from p.runs


n = 0
for d in sorted(x for x in os.listdir(SL) if x[:2].isdigit()):
    if d[3:] in SKIP or d.endswith('_msg'):
        continue
    f = os.path.join(SL, d, 'slide.pptx'); p = Presentation(f)
    for r in runs(p.slides[0].shapes):
        if r.font.size and r.font.size.pt < 9:
            r.font.size = Pt(round(min(9.5, r.font.size.pt * 1.35), 1)); n += 1
    p.save(f)
print('font floor: %d runs' % n)
