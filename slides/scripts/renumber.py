"""Write the slide number (= its position in folder order) into every slides/NN_*/slide.pptx. The number box is the
shape at the bottom right (left ~9.36 in, top ~5.19 in, with text). Run from anywhere: python3 slides/scripts/renumber.py"""
import os
from pptx import Presentation
from pptx.util import Pt
from pptx.dml.color import RGBColor

SL = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
DS = [x for x in sorted(os.listdir(SL)) if x[:2].isdigit() and os.path.exists(os.path.join(SL, x, 'slide.pptx'))]
for pos, d in enumerate(DS, 1):   # owner 2026-12-01: the number is the position in the deck (message slides NNm_ share NN)
    f = os.path.join(SL, d, 'slide.pptx')
    p = Presentation(f); n = str(pos); done = 0
    for sh in p.slides[0].shapes:
        if sh.has_text_frame and sh.text_frame.text.strip() and abs(sh.left / 914400 - 9.36) < 0.05 and abs(sh.top / 914400 - 5.19) < 0.05:
            para = sh.text_frame.paragraphs[0]
            els = [el for el in para._p if el.tag.endswith('}r') or el.tag.endswith('}fld')]   # runs or a slide-number field
            if not els:
                continue
            first = els[0]
            if first.tag.endswith('}fld'):               # a field becomes a plain run, same text properties
                first.tag = first.tag[:-3] + 'r'
                for a in list(first.attrib):
                    del first.attrib[a]
            for el in els[1:]:
                para._p.remove(el)
            first.find('{http://schemas.openxmlformats.org/drawingml/2006/main}t').text = n
            para.runs[0].font.color.rgb = RGBColor(255, 255, 255)   # white on the blue box, as on every slide
            done += 1
    assert done == 1 or d.startswith('01_'), (d, done)
    p.save(f)
    print(d, n)
