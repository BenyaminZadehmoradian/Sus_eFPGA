"""Message slides (owner 2026-12-01, as his earlier deck): after a result slide, the same slide again with the answer in
large type. Folder NNm_<name>_msg right after NN_<name>. Run after theme/footer/font floor (copies the finished slide).
The counts are checked against the data (ab_data) and the slide tables; the f_c and s_max ranges are the values the
charts print (make_ab_slides.py output of 2026-12-01). Run from anywhere: python3 slides/scripts/make_message_slides.py"""
import os
import shutil
import sys

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.util import Inches, Pt

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ab_data as AB  # noqa: E402

SL = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
D = AB.table()
below = {(m, a): sum(1 for d in AB.best(D, m).values() if d['ncf'][(m, a)] < 1) for m in AB.MODES for a in AB.ALPHAS}
assert (below[('A', 0.2)], below[('B', 0.2)], below[('A', 0.5)], below[('B', 0.5)], below[('A', 0.8)], below[('B', 0.8)]) == (6, 8, 1, 2, 0, 0), below


def table_of(folder_key):
    d = [x for x in os.listdir(SL) if x[3:] == folder_key][0]
    for sh in Presentation(os.path.join(SL, d, 'slide.pptx')).slides[0].shapes:
        if sh.has_table:
            return [[c.text for c in r.cells] for r in sh.table.rows]


assert table_of('coresident')[1:] == [['0.2', '3', '4', '4', '5'], ['0.5', '1', '1', '1', '1'], ['0.8', '0', '0', '0', '0']]
assert table_of('reprogramming')[1:] == [['0.2', '9', '9', '9', '9'], ['0.5', '1', '1', '3', '3'], ['0.8', '0', '0', '0', '0']]
MSG = {'one_benchmark': 'At α = 0.2 most benchmarks are more sustainable on the SoC (6 of 9 in A, 8 of 9 in B); at α = 0.5 only aes (A) or aes and gemm_blocked (B); at α = 0.8 none.',
       'one_benchmark_smax': 'Only a small eFPGA pays off: the best designs (7.7–27.4 % of the chip) stay sustainable only up to α = 0.35–0.66.',
       'intermittent': 'At α = 0.2 the FPGA must run 19–69 % (A) / 16–95 % (B) of the runs; at α = 0.5 only aes (A: 77 %) or aes and gemm_blocked (B: 65 %, 91 %) can reach NCF < 1.',
       'coresident': 'One shared eFPGA: at α = 0.2 up to 4 (A) / 5 (B) benchmarks stay sustainable when the designs are chosen together; at α = 0.5 only 1; at α = 0.8 none.',
       'reprogramming': 'Taking turns: at α = 0.2 all 9 benchmarks stay sustainable; at α = 0.5 only 1 (A) / 3 (B); at α = 0.8 none.'}
for d in sorted(x for x in os.listdir(SL) if x.endswith('_msg')):
    shutil.rmtree(os.path.join(SL, d))
for d in sorted(x for x in os.listdir(SL) if x[:2].isdigit()):
    if d[3:] not in MSG:
        continue
    m = d[:2] + 'm_' + d[3:] + '_msg'; os.makedirs(os.path.join(SL, m))
    f = os.path.join(SL, m, 'slide.pptx'); shutil.copy(os.path.join(SL, d, 'slide.pptx'), f)
    p = Presentation(f); s = p.slides[0]
    b = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.9), Inches(2.05), Inches(8.6), Inches(1.55))
    b.fill.solid(); b.fill.fore_color.rgb = RGBColor(0xD9, 0xEC, 0xF7)
    b.line.color.rgb = RGBColor(0x1F, 0x29, 0x37); b.line.width = Pt(1.5); b.shadow.inherit = False
    tf = b.text_frame; tf.word_wrap = True; tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    tf.margin_left = tf.margin_right = Inches(0.2)
    pa = tf.paragraphs[0]; pa.alignment = PP_ALIGN.CENTER
    for t, c in (('Answer: ', RGBColor(0xC6, 0x28, 0x28)), (MSG[d[3:]], RGBColor(0x1F, 0x29, 0x37))):
        r = pa.add_run(); r.text = t; r.font.size = Pt(20); r.font.name = 'Arial'; r.font.color.rgb = c
    p.save(f); print('message slide', m)
