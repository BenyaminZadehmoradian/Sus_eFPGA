"""Project slide: the two lower columns in the order of the Results, SECOND then THIRD (owner 2026-12-01 22:32:
Reprogramming first, then Co-Resident; the slide from the owner's earlier deck, make_slides_bg.py, already has that order).
Swaps the columns when needed. Idempotent: it looks at the titles.
Run from anywhere: python3 slides/scripts/project_order.py"""
import os
from pptx import Presentation
from pptx.util import Inches

SL = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
d = [x for x in os.listdir(SL) if x.endswith('_project')][0]
f = os.path.join(SL, d, 'slide.pptx'); p = Presentation(f)
sh = [x for x in p.slides[0].shapes if Inches(2.9) < x.top < Inches(5.1)]
c2 = [x for x in sh if Inches(3.5) <= x.left < Inches(6.4)]; c3 = [x for x in sh if Inches(6.4) <= x.left < Inches(9.3)]
title = lambda c: [x.text_frame.text.strip() for x in c if x.has_text_frame and x.text_frame.text.strip() in ('Reprogramming', 'Co-Resident')]
SECOND, THIRD = 'Reprogramming', 'Co-Resident'
if title(c2) == [THIRD]:
    dx = min(x.left for x in c3) - min(x.left for x in c2)
    for x in c2: x.left += dx
    for x in c3: x.left -= dx
    for x in c2 + c3:       # numbers 2, 3 stay in reading order
        if x.has_text_frame and x.text_frame.text.strip() in ('2', '3'):
            x.text_frame.paragraphs[0].runs[0].text = '3' if x in c2 else '2'
    p.save(f); print('project slide: %s now second' % SECOND)
else:
    print('project slide: already in order', title(c2), title(c3))
