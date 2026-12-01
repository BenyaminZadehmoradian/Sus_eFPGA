"""Shared shape helpers of the hand-built slides (6, 7, 10): rect() without theme shadow, arrow(), colours."""
from pptx.util import Inches as I, Pt
from pptx.dml.color import RGBColor as C
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
DARK, GREY, BLUE, WHITE = C(0x1F, 0x29, 0x37), C(0x5B, 0x64, 0x72), C(0x4A, 0x86, 0xE8), C(255, 255, 255)
PANEL, LB, ORA, GR = C(0xF2, 0xF4, 0xF7), C(0xE8, 0xF0, 0xFC), C(0xE8, 0x74, 0x3B), C(0x8C, 0x96, 0xA3)
TITLE = [('Latency of one 64-byte transaction  ·  ', DARK), ('config → coherency path → FPGA cycles', BLUE)]


def rect(s, x, y, w, h, fill=None, lines=(), align=PP_ALIGN.LEFT, shape=MSO_SHAPE.RECTANGLE, line=None, anchor=MSO_ANCHOR.TOP):
    b = s.shapes.add_shape(shape, I(x), I(y), I(w), I(h)); b.shadow.inherit = False
    st = b._element.find('{http://schemas.openxmlformats.org/presentationml/2006/main}style')
    if st is not None:
        b._element.remove(st)
    if shape == MSO_SHAPE.ROUNDED_RECTANGLE:
        b.adjustments[0] = 0.08
    if fill is None:
        b.fill.background()
    else:
        b.fill.solid(); b.fill.fore_color.rgb = fill
    if line:
        b.line.color.rgb = line; b.line.width = Pt(1)
    else:
        b.line.fill.background()
    tf = b.text_frame; tf.word_wrap = True; tf.vertical_anchor = anchor
    for m in ('margin_left', 'margin_right', 'margin_top', 'margin_bottom'):
        setattr(tf, m, I(0.05))
    for i, parts in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph(); p.alignment = align
        for t, sz, bold, col, *mono in parts:
            r = p.add_run(); r.text = t; r.font.size = Pt(sz); r.font.bold = bold; r.font.color.rgb = col
            r.font.name = 'Courier New' if mono else 'Arial'
    return b


def arrow(s, x, y, w=0.22, h=0.22, down=False):
    a = s.shapes.add_shape(MSO_SHAPE.DOWN_ARROW if down else MSO_SHAPE.RIGHT_ARROW, I(x), I(y), I(w), I(h))
    a.fill.solid(); a.fill.fore_color.rgb = BLUE; a.line.fill.background(); a.shadow.inherit = False
    st = a._element.find('{http://schemas.openxmlformats.org/presentationml/2006/main}style')   # no theme shadow
    if st is not None:
        a._element.remove(st)
