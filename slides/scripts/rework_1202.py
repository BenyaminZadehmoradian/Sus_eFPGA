"""Owner's hand-edited deck of 2026-12-02 (slides/master/owner_2026-12-02.pptx) -> slides/all_slides.pptx.

The owner edited the merged deck by hand (62 slides, draft builds, new SoC model, CPU/SoC path drawing, rule drawing) and
asked for (2026-12-02 15:43, items 1-13):
  1  slide number as on the title slide, 'NN/TT' (TT = number of main slides), text centred in the blue box with equal
     padding on all four sides
  2  the part footer centred on the slide, as on slide 4
  3  project slide: each scenario first large in the middle, then small in its place, then the next one
  4  SoC model: each part large in the middle, then in its place, step by step
  5  new SoC model: the parts side by side, DRAM in another colour (outside the CPU cluster)
  6  CPU and SoC path on its own slide, sources [n] instead of 'tool', 'CPU' and 'SoC' written above the two rows
  7-11 message boxes: owner's wording, checked against the data, grammar fixed, box in the middle; slides 32 and 37:
     larger charts, two boxes, then the table next to the charts on the following slide
  12 design rule: the owner's two-row drawing, each step first large in the middle then in the flow, colours improved
  13 FPGA area: first the figure alone in the middle, then the area on the next slide
Builds use the PowerPoint Morph transition (shapes named '!!...' so Morph pairs them across slides).
Run from anywhere: python3 slides/scripts/rework_1202.py [owner deck] [output]"""
import copy
import os
import re
import sys

from lxml import etree
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE, MSO_CONNECTOR
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.oxml.ns import qn
from pptx.util import Emu, Inches, Pt

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ab_data as AB  # noqa: E402

SL = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
SRC = sys.argv[1] if len(sys.argv) > 1 else os.path.join(SL, 'master', 'owner_2026-12-02_data_2026-12-03.pptx')   # refresh_master_data.py
OUT = sys.argv[2] if len(sys.argv) > 2 else os.path.join(SL, 'all_slides.pptx')
E = 914400
A = 'http://schemas.openxmlformats.org/drawingml/2006/main'
P = 'http://schemas.openxmlformats.org/presentationml/2006/main'
R = 'http://schemas.openxmlformats.org/officeDocument/2006/relationships'
DARK = RGBColor(0x1F, 0x29, 0x37); WHITE = RGBColor(0xFF, 0xFF, 0xFF); GREY = RGBColor(0x47, 0x55, 0x69)
BLUE = RGBColor(0x4A, 0x86, 0xE8); TEAL = RGBColor(0x00, 0x89, 0x7B); ORANGE = RGBColor(0xE8, 0x74, 0x3B)
RED = RGBColor(0xC6, 0x28, 0x28); GREEN = RGBColor(0x2E, 0x7D, 0x32); VIOLET = RGBColor(0x7E, 0x57, 0xC2)
LBLUE = RGBColor(0xA9, 0xC4, 0xF5)
CX, CY, MAXW, MAXH = 5.25, 2.92, 8.5, 4.1          # centre and largest size of a 'large' build state (inches)

prs = Presentation(SRC)
OWN = list(prs.slides)                               # the owner's slides, 1-based in the comments below
assert len(OWN) == 62, len(OWN)


# ----------------------------------------------------------------------------------------------------- slide helpers
def dup(src):
    """Copy of slide src appended at the end of the deck (shapes, pictures, background)."""
    new = prs.slides.add_slide(src.slide_layout)
    tree = new.shapes._spTree
    for el in list(tree):
        if not (el.tag.endswith('}nvGrpSpPr') or el.tag.endswith('}grpSpPr')):
            tree.remove(el)
    rid = {}
    for k, rel in src.part.rels.items():
        if rel.reltype.endswith('/slideLayout') or rel.reltype.endswith('/notesSlide'):
            continue
        rid[k] = (new.part.relate_to(rel.target_ref, rel.reltype, is_external=True) if rel.is_external
                  else new.part.relate_to(rel.target_part, rel.reltype))
    for el in src.shapes._spTree:
        if not (el.tag.endswith('}nvGrpSpPr') or el.tag.endswith('}grpSpPr')):
            tree.append(copy.deepcopy(el))
    for el in tree.iter():
        for att in list(el.attrib):
            if att.startswith('{%s}' % R) and el.attrib[att] in rid:
                el.attrib[att] = rid[el.attrib[att]]
    bg = src._element.find('.//' + qn('p:bg'))
    if bg is not None:
        new._element.find(qn('p:cSld')).insert(0, copy.deepcopy(bg))
    return new


def by_name(s, name):
    hit = [sh for sh in s.shapes if sh.name == name]
    assert len(hit) == 1, (name, len(hit))
    return hit[0]


def by_text(s, start):
    hit = [sh for sh in s.shapes if sh.has_text_frame and sh.text_frame.text.strip().startswith(start)]
    assert len(hit) == 1, (start, len(hit))
    return hit[0]


def drop(*shapes):
    for sh in shapes:
        sh._element.getparent().remove(sh._element)


def content(s):
    """Shapes of a slide that are not the frame (side bar, side label, number, footer, logos of the layout)."""
    keep = []
    for sh in s.shapes:
        x, y = sh.left / E, sh.top / E
        if sh.name == 'section_nav' or x < 0.05 or x > 9.3 or (sh.has_text_frame and sh.text_frame.text.strip().isdigit()):
            continue
        keep.append(sh)
    return keep


def side_label(s):
    for sh in s.shapes:
        if sh.left < 0 and sh.has_text_frame and sh.text_frame.text.strip():
            return sh


def rename_all(s, tag):
    """Morph pairs '!!' names: every shape gets '!!<tag>:<old name>#<occurrence>'."""
    seen = {}
    for sh in s.shapes:
        base = sh.name.split('!!')[-1]
        seen[base] = seen.get(base, 0) + 1
        sh._element.xpath('./*[1]/p:cNvPr')[0].set('name', '!!%s:%s#%d' % (tag, base, seen[base]))


def morph(s):
    """Morph transition into slide s (fallback: fade)."""
    old = s._element.find(qn('mc:AlternateContent')) if False else None
    for el in list(s._element):
        if el.tag in (qn('p:transition'),) or (el.tag.endswith('}AlternateContent') and el.find('.//' + qn('p:transition')) is not None):
            s._element.remove(el)
    xml = ('<mc:AlternateContent xmlns:mc="http://schemas.openxmlformats.org/markup-compatibility/2006">'
           '<mc:Choice xmlns:p159="http://schemas.microsoft.com/office/powerpoint/2015/09/main" Requires="p159">'
           '<p:transition xmlns:p="%s" spd="slow"><p159:morph option="byObject"/></p:transition></mc:Choice>'
           '<mc:Fallback><p:transition xmlns:p="%s" spd="slow"><p:fade/></p:transition></mc:Fallback>'
           '</mc:AlternateContent>') % (P, P)
    el = etree.fromstring(xml)
    timing = s._element.find(qn('p:timing'))
    if timing is not None:
        timing.addprevious(el)
    else:
        ext = s._element.find(qn('p:extLst'))
        (ext.addprevious(el) if ext is not None else s._element.append(el))


def bbox(shapes):
    x0 = min(sh.left for sh in shapes); y0 = min(sh.top for sh in shapes)
    x1 = max(sh.left + sh.width for sh in shapes); y1 = max(sh.top + sh.height for sh in shapes)
    return x0, y0, x1, y1


def enlarge(s, shapes, kmax=2.4, cx=CX, cy=CY, veil_alpha=88000):
    """The 'large in the middle' state: shapes scaled about their box onto (cx, cy), text and lines scaled too, drawn
    last above a white veil ('!!veil') over the rest of the slide."""
    x0, y0, x1, y1 = bbox(shapes)
    k = min(MAXW * E / (x1 - x0), MAXH * E / (y1 - y0), kmax)
    nx, ny = cx * E - (x1 - x0) * k / 2, cy * E - (y1 - y0) * k / 2
    veil = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.5), 0, Inches(9.5), Inches(5.15))
    veil.fill.solid(); veil.fill.fore_color.rgb = WHITE; veil.line.fill.background(); nostyle(veil)
    alpha = etree.SubElement(veil._element.find('.//' + qn('a:srgbClr')), qn('a:alpha')); alpha.set('val', str(veil_alpha))
    veil._element.xpath('./*[1]/p:cNvPr')[0].set('name', '!!veil')
    tree = s.shapes._spTree
    for sh in shapes:
        el = sh._element
        for xf in el.iter(qn('a:xfrm'), qn('p:xfrm')):
            off, ext = xf.find(qn('a:off')), xf.find(qn('a:ext'))
            if xf.getparent().getparent() is not el and xf.getparent() is not el:   # only the shape's own frame
                continue
            off.set('x', str(int(nx + (int(off.get('x')) - x0) * k))); off.set('y', str(int(ny + (int(off.get('y')) - y0) * k)))
            ext.set('cx', str(int(int(ext.get('cx')) * k))); ext.set('cy', str(int(int(ext.get('cy')) * k)))
            break
        for t in el.iter(qn('a:rPr'), qn('a:defRPr'), qn('a:endParaRPr')):
            if t.get('sz'):
                t.set('sz', str(int(round(int(t.get('sz')) * k / 50.0) * 50)))
        for b in el.iter(qn('a:bodyPr')):
            for a in ('lIns', 'rIns', 'tIns', 'bIns'):
                if b.get(a):
                    b.set(a, str(int(int(b.get(a)) * k)))
            for na in b.findall(qn('a:normAutofit')):
                b.remove(na); etree.SubElement(b, qn('a:noAutofit'))
        for ln in el.iter(qn('a:ln')):
            if ln.get('w'):
                ln.set('w', str(int(min(int(ln.get('w')) * k, 50800))))
        tree.remove(el); tree.append(el)
    return k


def nostyle(sh):
    """No theme style (no shadow, no theme line): every colour is set explicitly."""
    st = sh._element.find(qn('p:style'))
    if st is not None:
        sh._element.remove(st)


def box(s, name, x, y, w, h, fill=None, line=None, shape=MSO_SHAPE.ROUNDED_RECTANGLE, paras=(), anchor=MSO_ANCHOR.MIDDLE,
        align=PP_ALIGN.CENTER, inset=0.05, radius=None, lw=1.0):
    """paras = [[(text, size, bold, colour), ...], ...]."""
    sh = s.shapes.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h))
    sh._element.xpath('./*[1]/p:cNvPr')[0].set('name', name)
    nostyle(sh)
    if fill is None:
        sh.fill.background()
    else:
        sh.fill.solid(); sh.fill.fore_color.rgb = fill
    if line is None:
        sh.line.fill.background()
    else:
        sh.line.color.rgb = line; sh.line.width = Pt(lw)
    if radius is not None and shape == MSO_SHAPE.ROUNDED_RECTANGLE:
        sh.adjustments[0] = radius
    tf = sh.text_frame; tf.word_wrap = True; tf.vertical_anchor = anchor
    tf.margin_left = tf.margin_right = Inches(inset); tf.margin_top = tf.margin_bottom = Inches(0.02)
    for i, runs in enumerate(paras):
        pa = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        pa.alignment = align
        for t, sz, b, c in runs:
            r = pa.add_run(); r.text = t; r.font.size = Pt(sz); r.font.bold = b; r.font.name = 'Arial'
            r.font.color.rgb = c
    return sh


def arrow(s, name, x0, y0, x1, y1, colour=GREY, w=2.0, points=None):
    """Straight arrow (x0, y0) -> (x1, y1), or a polyline through points with the head at the end."""
    if points is None:
        c = s.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x0), Inches(y0), Inches(x1), Inches(y1))
    else:
        fb = s.shapes.build_freeform(Inches(points[0][0]), Inches(points[0][1]), scale=1.0)
        fb.add_line_segments([(Inches(px), Inches(py)) for px, py in points[1:]], close=False)
        c = fb.convert_to_shape(); c.fill.background()
    c._element.xpath('./*[1]/p:cNvPr')[0].set('name', name)
    nostyle(c)
    c.line.color.rgb = colour; c.line.width = Pt(w)
    ln = c.line._get_or_add_ln()
    tail = etree.SubElement(ln, qn('a:tailEnd')); tail.set('type', 'triangle'); tail.set('w', 'med'); tail.set('len', 'med')
    return c


_TITLE_EL = {}


def title(s, text, ref):
    """Slide title in the style of the deck (copy of the title shape of slide ref, as it was first seen)."""
    if id(ref) not in _TITLE_EL:
        src = [sh for sh in ref.shapes if sh.name == 'Rectangle 2005562350'][0]
        _TITLE_EL[id(ref)] = copy.deepcopy(src._element)
    el = copy.deepcopy(_TITLE_EL[id(ref)]); s.shapes._spTree.append(el)
    sh = s.shapes[-1]; sh.text_frame.paragraphs[0].runs[0].text = text
    for r in sh.text_frame.paragraphs[0].runs[1:]:
        r._r.getparent().remove(r._r)
    sh._element.xpath('./*[1]/p:cNvPr')[0].set('name', 'title')
    return sh


ORDER = []                                            # (slide, group key) in presentation order


def add(s, key):
    ORDER.append((s, key))


def seq(slides, key, tag):
    """A build sequence: one number for all, '!!' names, Morph into every slide after the first."""
    for i, s in enumerate(slides):
        rename_all(s, tag)
        if i:
            morph(s)
        add(s, key)


# ===================================================================================================== 1-5: unchanged
for i in (1, 2, 3):
    add(OWN[i - 1], 'o%d' % i)


# owner 2026-12-02 18:41: slides 4 and 5 built step by step for the talk (each part first large in the middle, then
# in its place, as the rule slide); the last step of each is the owner's slide as it was
def build_step(src, parts, keep, big=(), narrow=None):
    """Copy of src with only the parts in keep (+ frame); the parts in big drawn large in the middle
    (narrow = width in inches a single wide text line is wrapped to first, so it can grow)."""
    s = dup(src)
    names = {n for k in parts for n in parts[k]}
    for sh in list(s.shapes):
        if sh.name in names and not any(sh.name in parts[k] for k in keep):
            drop(sh)
    if narrow:
        for sh in s.shapes:
            if any(sh.name in parts[k] for k in big):
                sh.height = int(sh.height * 2.2); sh.width = Inches(narrow)
                sh.text_frame.word_wrap = True
    if big:
        enlarge(s, [sh for sh in s.shapes if any(sh.name in parts[k] for k in big)], kmax=1.9, veil_alpha=95000)
    return s


G = lambda *n: ['Google Shape;%d;p3' % i for i in n]
CP = {'def': G(26), 'emb': G(27, 29, 30, 31, 32), 'op': G(28, 33, 34, 35, 36), 'tot': G(37)}


def round_poly(pts, r):
    """custGeom path (EMU) through pts [(x, y, rounded?)], each flagged corner rounded with radius r."""
    n = len(pts); cmds = []
    for i, (x, y, rd) in enumerate(pts):
        if not rd:
            cmds.append(('L', [(x, y)])); continue
        px, py, _ = pts[i - 1]; nx, ny, _ = pts[(i + 1) % n]
        def toward(ax, ay, bx, by):
            d = ((bx - ax) ** 2 + (by - ay) ** 2) ** 0.5
            return ax + (bx - ax) * r / d, ay + (by - ay) * r / d
        cmds.append(('L', [toward(x, y, px, py)])); cmds.append(('Q', [(x, y), toward(x, y, nx, ny)]))
    return cmds


def set_custgeom(sh, pts, r):
    """Replace a shape's preset outline by its own polygon with rounded corners (owner 2026-12-02 19:13)."""
    w, h = sh.width, sh.height
    sp = sh._element.find(qn('p:spPr'))
    old = sp.find(qn('a:prstGeom'))
    cg = etree.Element(qn('a:custGeom'))
    for tag in ('a:avLst', 'a:gdLst', 'a:ahLst', 'a:cxnLst'):
        etree.SubElement(cg, qn(tag))
    rect = etree.SubElement(cg, qn('a:rect')); rect.set('l', '0'); rect.set('t', '0'); rect.set('r', 'r'); rect.set('b', 'b')
    pl = etree.SubElement(cg, qn('a:pathLst')); path = etree.SubElement(pl, qn('a:path')); path.set('w', str(w)); path.set('h', str(h))
    cmds = round_poly([(int(x * w), int(y * h), rd) for x, y, rd in pts], r)
    for k, (c, ps) in enumerate(cmds):
        el = etree.SubElement(path, qn('a:moveTo' if k == 0 else ('a:lnTo' if c == 'L' else 'a:quadBezTo')))
        for (x, y) in (ps if k else ps[-1:]):
            p = etree.SubElement(el, qn('a:pt')); p.set('x', str(int(x))); p.set('y', str(int(y)))
    etree.SubElement(path, qn('a:close'))
    sp.replace(old, cg)


# BUILD arrow: left corners rounded; USE: right side straight, outer corners rounded (owner 2026-12-02 19:13)
for sh in OWN[3].shapes:
    if sh.name in ('Google Shape;27;p3', 'Google Shape;28;p3'):
        d = 0.5 * sh.height / sh.width               # the preset's point / notch depth (adj 50000 of the height)
        if sh.name.endswith('27;p3'):
            set_custgeom(sh, [(0, 0, True), (1 - d, 0, False), (1, 0.5, False), (1 - d, 1, False), (0, 1, True)], Inches(0.09))
        else:
            set_custgeom(sh, [(d, 0.5, False), (0, 0, True), (1, 0, True), (1, 1, True), (0, 1, True)], Inches(0.09))


def def_big(s):
    """Step 1 of slide 4: 'Sustainability' large in the middle, the definition under it on two lines."""
    sh = by_name(s, 'Google Shape;26;p3')
    enlarge(s, [sh], kmax=1.0, veil_alpha=95000)
    sh.left, sh.top, sh.width, sh.height = Inches(0.9), Inches(1.55), Inches(8.6), Inches(2.0)
    tf = sh.text_frame; tf.word_wrap = True
    p0 = tf.paragraphs[0]
    runs = p0._p.findall(qn('a:r'))
    r0, r1 = runs[0], runs[1]
    r0.find(qn('a:t')).text = 'Sustainability'; r0.find(qn('a:rPr')).set('sz', '4800')
    p0._p.remove(r1)
    p0.alignment = PP_ALIGN.CENTER
    for line in ('designing processors and systems', 'to minimize their environmental impact.'):
        p = copy.deepcopy(p0._p)
        for r in p.findall(qn('a:r')):
            p.remove(r)
        rr = copy.deepcopy(r1); rr.find(qn('a:rPr')).set('sz', '2600'); rr.find(qn('a:t')).text = line
        p.insert(1, rr)
        if line.startswith('designing'):
            sb = p.find(qn('a:pPr')).find(qn('a:spcBef')); sb.find(qn('a:spcPts')).set('val', '1200')
        tf._txBody.append(p)
    return s


carbon = [def_big(build_step(OWN[3], CP, ['def'])),
          build_step(OWN[3], CP, ['def', 'emb'], big=['emb']),
          build_step(OWN[3], CP, ['def', 'emb']),             # BUILD back in its place (owner 19:13)
          build_step(OWN[3], CP, ['def', 'emb', 'op'], big=['op']),
          build_step(OWN[3], CP, ['def', 'emb', 'op', 'tot'])]
seq(carbon, 'o4', 'cfp')

H = lambda *n: ['Google Shape;%d;p4' % i for i in n]
NP = {'fw': H(47, 48) + ['Picture 56', 'Picture 57'], 'ft': H(51, 52) + ['Picture 58', 'Picture 59'], 'leg': H(55, 56)}
ncf = [build_step(OWN[4], NP, ['fw'], big=['fw']),
       build_step(OWN[4], NP, ['fw']),                        # fixed-work back in its place (owner 19:13)
       build_step(OWN[4], NP, ['fw', 'ft'], big=['ft']),
       build_step(OWN[4], NP, ['fw', 'ft', 'leg'])]
seq(ncf, 'o5', 'ncf')

# ===================================================================================================== 6: project (item 3)
FIN = OWN[12]                                         # the owner's finished project slide
GN = {1: range(75, 82), 2: range(82, 89), 3: range(89, 98)}


def groups(s):
    return {g: [by_name(s, 'Google Shape;%d;p5' % n) for n in rng] for g, rng in GN.items()}


from PIL import ImageFont  # noqa: E402

FONTS = {False: '/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf',
         True: '/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf'}    # Arial metrics


def text_w(text, pt, bold=False):
    """Width in inches of one line of Arial text."""
    return ImageFont.truetype(FONTS[bold], 100).getlength(text) * pt / 100.0 / 72.0


def run_pt(sh):
    return [r.font.size.pt for p in sh.text_frame.paragraphs for r in p.runs if r.font.size][0]


def centre_big(s, g):
    """Large scenario (owner 2026-12-02 item 3: 'a little to the left'): title row, drawing and text each centred."""
    circle, label, desc = g[0], g[1], g[-1]
    draw = g[2:-1]
    x0, _, x1, _ = bbox(draw)
    dx = int(CX * E - (x0 + x1) / 2)
    for sh in draw:
        sh.left = sh.left + dx
    lw = text_w(label.text_frame.text, run_pt(label), True) + 0.25
    tot = circle.width / E + 0.15 + lw
    circle.left = Inches(CX - tot / 2); label.left = Inches(CX - tot / 2 + circle.width / E + 0.15); label.width = Inches(lw)
    desc.left, desc.width = Inches(CX - 4.0), Inches(8.0)
    for p in desc.text_frame.paragraphs:
        p.alignment = PP_ALIGN.CENTER


def header_centre(s):
    """Owner 2026-12-02 item 2: before the scenarios, the CPU vs CPU + eFPGA drawing in the middle, the formula and the
    two lines on area and energy under it."""
    draw = [by_name(s, 'Google Shape;%d;p5' % n) for n in range(67, 73)]
    formula = [sh for sh in s.shapes if sh.name == 'Picture 97'][0]
    note = by_name(s, 'Google Shape;74;p5')
    x0, y0, x1, y1 = bbox(draw); k = 1.55
    nx, ny = CX * E - (x1 - x0) * k / 2, 1.45 * E
    for sh in draw:
        sh.left, sh.top = int(nx + (sh.left - x0) * k), int(ny + (sh.top - y0) * k)
        sh.width, sh.height = int(sh.width * k), int(sh.height * k)
        for t in sh._element.iter(qn('a:rPr'), qn('a:endParaRPr')):
            if t.get('sz'):
                t.set('sz', str(int(int(t.get('sz')) * k / 50) * 50))
    kf = 1.45
    formula.width, formula.height = int(formula.width * kf), int(formula.height * kf)
    formula.left, formula.top = int(CX * E - formula.width / 2), int(ny + (y1 - y0) * k + 0.30 * E)
    kt = 1.3
    note.width, note.height = Inches(6.5), int(note.height * kt)
    note.left, note.top = Inches(CX - 3.25), formula.top + formula.height + int(0.15 * E)
    for t in note._element.iter(qn('a:rPr'), qn('a:endParaRPr')):
        if t.get('sz'):
            t.set('sz', str(int(int(t.get('sz')) * kt / 50) * 50))
    for p in note.text_frame.paragraphs:
        p.alignment = PP_ALIGN.CENTER


states = []
for shown, big in (('hdr', None), (0, None), (1, 1), (1, None), (2, 2), (2, None), (3, 3), (3, None)):
    s = dup(FIN); g = groups(s)
    for k in range((1 if shown == 'hdr' else shown + 1), 4):
        drop(*g[k])
    if shown == 'hdr':
        header_centre(s)
    if big:
        enlarge(s, g[big])
        centre_big(s, g[big])
    states.append(s)
seq(states, 'project', 'prj')

# ===================================================================================================== 7, 8: dividers
add(OWN[13], 'o14'); add(OWN[14], 'o15')

# ===================================================================================================== 9: SoC model (items 4, 5)
BASE = OWN[19]                                        # frame of the SoC model slide (side label, number, footer)


def soc_slide(parts):
    s = dup(BASE)
    drop(*content(s))
    G = {}
    # --- FPGA ---------------------------------------------------------------------------------------------------
    f = [box(s, '!!F:panel', 0.75, 0.95, 1.95, 2.85, RGBColor(0xEE, 0xF3, 0xFC), radius=0.08),
         box(s, '!!F:label', 0.80, 1.00, 1.85, 0.30, paras=[[('FPGA  ·  100 MHz [1, 2]', 9, True, DARK)]]),
         box(s, '!!F:acc', 0.90, 1.40, 1.65, 2.15, BLUE, radius=0.08,
             paras=[[('Accelerator', 12, True, WHITE)], [('simulated + implemented [1, 2]', 8.5, False, WHITE)],
                    [('cycles · power · area', 8.5, True, RGBColor(0xFF, 0xF1, 0x76))]])]
    G['F'] = f
    # --- processor side -----------------------------------------------------------------------------------------
    p = [box(s, '!!P:panel', 2.82, 0.95, 3.55, 2.85, RGBColor(0xF3, 0xF6, 0xFB), radius=0.06),
         box(s, '!!P:label', 2.87, 1.00, 3.45, 0.45, paras=[[('processor side (hard logic)', 9, True, DARK)],
                                                          [('cycles  ·  ', 8.5, True, GREEN), ('no power, no area', 8.5, True, RED)]]),
         box(s, '!!P:cdc', 2.95, 2.55, 1.45, 1.00, LBLUE, radius=0.1,
             paras=[[('Clock converter', 10.5, True, DARK)], [('cycles', 8.5, True, GREEN)], [('no power, no area', 8.5, False, RED)]]),
         box(s, '!!P:ada', 4.80, 2.55, 1.45, 1.00, LBLUE, radius=0.1,
             paras=[[('ACE5-Lite adapter', 10.5, True, DARK)], [('cycles', 8.5, True, GREEN)], [('no power, no area', 8.5, False, RED)]]),
         arrow(s, '!!P:a1', 2.58, 3.05, 2.92, 3.05, BLUE, 2.5), arrow(s, '!!P:a2', 4.43, 3.05, 4.77, 3.05, BLUE, 2.5)]
    G['P'] = p
    # --- CPU cluster ---------------------------------------------------------------------------------------------
    c = [box(s, '!!C:panel', 6.49, 0.95, 3.26, 2.85, RGBColor(0xE6, 0xF4, 0xF2), radius=0.06),
         box(s, '!!C:label', 6.54, 1.00, 3.15, 0.30, paras=[[('CPU cluster  ·  2.00 GHz [3]', 9, True, DARK)]]),
         box(s, '!!C:core', 6.64, 1.35, 2.96, 0.85, TEAL, radius=0.1,
             paras=[[('Cortex-A510 core', 11, True, WHITE)], [('L1 64 KB · L2 512 KB · no L3 [3]', 8, False, WHITE)],
                    [('cycles [4] · energy [4, 5] · area [5]', 8, True, RGBColor(0xFF, 0xF1, 0x76))]]),
         box(s, '!!C:dsu', 6.64, 2.55, 2.96, 1.00, TEAL, radius=0.1,
             paras=[[('DSU-110', 11, True, WHITE)], [('ACP port + SCU', 8, False, WHITE)],
                    [('cycles [3] · L2 energy [5]', 8, True, RGBColor(0xFF, 0xF1, 0x76))]]),
         box(s, '!!C:a', 7.98, 2.21, 0.28, 0.33, BLUE, shape=MSO_SHAPE.UP_DOWN_ARROW),
         arrow(s, '!!C:a2', 6.28, 3.05, 6.61, 3.05, BLUE, 2.5)]
    G['C'] = c
    # --- DRAM: outside the CPU cluster (owner: other colour) ----------------------------------------------------
    d = [box(s, '!!D:dram', 6.64, 4.02, 2.96, 0.68, ORANGE, radius=0.12,
             paras=[[('DRAM', 11, True, WHITE)], [('cycles [3] · energy [4] · no area', 8, False, WHITE)]]),
         box(s, '!!D:a', 7.98, 3.58, 0.28, 0.42, ORANGE, shape=MSO_SHAPE.UP_DOWN_ARROW)]
    G['D'] = d
    src = box(s, '!!src', 0.75, 4.05, 5.6, 0.62, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP,
              paras=[[('Sources', 8.5, True, DARK)],
                     [('[1] Vitis    [2] Vivado    [3] Sniper config file    [4] Sniper simulation    [5] McPAT', 8.5, False, GREY)]])
    for k in 'FPCD':
        if k not in parts:
            drop(*G[k])
    return s, G


socs = []
for parts, big in (('F', 'F'), ('F', None), ('FP', 'P'), ('FP', None), ('FPC', 'C'), ('FPC', None), ('FPCD', 'D'), ('FPCD', None)):
    s, G = soc_slide(parts)
    if big:
        enlarge(s, G[big], kmax=1.9)
    socs.append(s)
seq(socs[1:] if False else socs, 'soc', 'soc')

# ===================================================================================================== CPU and SoC path (item 6)
s = dup(OWN[22]); drop(*content(s))
side_label(s).text_frame.paragraphs[0].runs[0].text = 'One Run: CPU vs SoC'
title(s, 'One run of a benchmark: CPU alone vs SoC', OWN[30])
bw, gap = 1.258, 0.27
X = [0.80 + i * (bw + gap) for i in range(6)]
YEL = RGBColor(0xFF, 0xF1, 0x76)


def step(name, x, y, w, h, fill, head, detail, refs):
    return box(s, name, x, y, w, h, fill, radius=0.12,
               paras=[[(head, 10.5, True, WHITE)], [(detail, 9, False, WHITE)], [(refs, 9, True, YEL)]])


box(s, 'cpu_tag', 0.80, 1.42, 1.10, 0.32, TEAL, radius=0.5, paras=[[('CPU', 12, True, WHITE)]])
step('cpu_run', 0.80, 1.82, X[4] + bw - 0.80, 0.90, TEAL, 'CPU runs the kernel', 'inputs from DRAM, output stays in its cache', '[4, 5]')
arrow(s, 'cpu_a', X[4] + bw + 0.02, 2.27, X[5] - 0.02, 2.27, GREY, 2)
step('cpu_read', X[5], 1.82, bw, 0.90, TEAL, 'CPU reads the output', 'from its cache', '[4, 5]')
box(s, 'soc_tag', 0.80, 2.98, 1.10, 0.32, BLUE, radius=0.5, paras=[[('SoC', 12, True, WHITE)]])
SOC = [(TEAL, 'CPU starts the FPGA', 'writes AXI-Lite registers', '[2]'),
       (BLUE, 'FPGA reads the inputs', 'from DRAM, through ACP', '[2, 3]'),
       (BLUE, 'FPGA computes', 'on-chip arrays', '[1, 2]'),
       (BLUE, 'FPGA writes the output', 'to DRAM, through ACP', '[2, 3]'),
       (BLUE, 'FPGA tells the CPU', 'done (interrupt)', '[2]'),
       (TEAL, 'CPU reads the output', 'from DRAM', '[4, 5]')]
for i, (col, h, d, r) in enumerate(SOC):
    step('soc_%d' % i, X[i], 3.38, bw, 1.05, col, h, d, r)
    if i:
        arrow(s, 'soc_a%d' % i, X[i - 1] + bw + 0.02, 3.905, X[i] - 0.02, 3.905, GREY, 2)
box(s, 'legend', 0.80, 4.55, 8.9, 0.3, align=PP_ALIGN.LEFT,
    paras=[[('Sources:  ', 8.5, True, DARK), ('[1] Vitis    [2] Vivado    [3] Sniper config file    [4] Sniper simulation    [5] McPAT', 8.5, False, GREY),
            ('        ', 8.5, False, GREY), ('■ ', 9, False, TEAL), ('CPU  ', 8.5, False, GREY), ('■ ', 9, False, BLUE), ('FPGA', 8.5, False, GREY)]])
add(s, 'path')

# ===================================================================================================== 10-14: unchanged (latency, benchmarks, top module, top code, pragmas)
MONO_RED, MONO_GREEN = RGBColor(0xC6, 0x28, 0x28), RGBColor(0x2E, 0x7D, 0x32)


def code_box(s, name, x, y, w, h, lines, pt=9):
    """lines = [(sign, text)], sign '-' (MachSuite, red), '+' (ours, green), ' ' (note, grey)."""
    col = {'-': MONO_RED, '+': MONO_GREEN, ' ': GREY}
    sh = box(s, name, x, y, w, h, RGBColor(0xF6, 0xF8, 0xFA), RGBColor(0xD0, 0xD7, 0xDE), anchor=MSO_ANCHOR.TOP,
             align=PP_ALIGN.LEFT, inset=0.08, radius=0.05, lw=0.75,
             paras=[[(('%s %s' % (g, t)) if g != ' ' else t, pt, False, col[g])] for g, t in lines])
    for pa in sh.text_frame.paragraphs:
        for r in pa.runs:
            r.font.name = 'Courier New'
    return sh


def bench_changes_slide():
    """owner 2026-12-02 18:28: one slide with the exact changes we made to the MachSuite benchmarks (code lines,
    from eFPGA-CPU benchmarks/<b>/variants/int32 against benchmarks/<b>/machsuite)."""
    s = dup(OWN[26]); drop(*content(s))
    title(s, 'Benchmark changes: the only lines we changed in MachSuite', OWN[30])
    r = side_label(s).text_frame.paragraphs[0].runs
    r[0].text = 'Benchmarks'
    for x in r[1:]:
        x.text = ''
    cols = [('No change', GREEN, 'aes, nw, stencil2d, stencil3d',
             [(' ', 'already integer in MachSuite'), (' ', '(uint8, char, int32)'), (' ', ''), (' ', 'kernel used as it is')]),
            ('Number type only', BLUE, 'gemm, gemm_blocked, spmv_ellpack, viterbi',
             [(' ', '// <bench>.h'), ('-', '#define TYPE double'), ('+', '#define TYPE int32_t')]),
            ('Fixed point (int32)', ORANGE, 'knn (md.h, md.c)',   # 2026-12-03: knn = fixed-point kernel (Sus benchmarks/knn)
             [(' ', '// md.h'), ('-', '#define TYPE double'), ('+', '#define TYPE int32_t'),
              ('+', '#define POS_Q 18, FRC_Q 26'), ('-', '#define lj1 1.5'), ('+', 'lj1 = 3 << (FRC_Q - 1)'),
              (' ', '// md.c'), ('-', 'r2inv = 1.0/(...);'), ('+', 'if (den == 0) continue;'),
              ('+', 'r2inv = (1 << 62) / den;'), ('+', 'x * y  ->  (x * y) >> Q')])]
    w, g = 2.85, 0.12
    for i, (head, col, who, lines) in enumerate(cols):
        x = 0.8 + i * (w + g)
        box(s, '!!bh%d' % i, x, 1.25, w, 0.36, col, radius=0.12, align=PP_ALIGN.LEFT, inset=0.1,
            paras=[[(head, 11, True, WHITE)]])
        box(s, '!!bw%d' % i, x, 1.66, w, 0.3, align=PP_ALIGN.LEFT, inset=0.02, paras=[[(who, 9, True, col)]])
        code_box(s, '!!bc%d' % i, x, 2.0, w, 2.2, lines, pt=10)
    box(s, '!!bn', 0.8, 4.35, 8.8, 0.55, align=PP_ALIGN.LEFT, inset=0.02,
        paras=[[('Everything else in the kernels is MachSuite as published; ', 10, False, DARK),
                ('- ', 10, True, MONO_RED), ('MachSuite line   ', 10, False, DARK), ('+ ', 10, True, MONO_GREEN),
                ('our line', 10, False, DARK)],
               [('knn: positions with 18 fraction bits, forces with 26, 64-bit intermediates; lj1, lj2 = 1.5 and 2.0 exactly; a pair at distance 0 is skipped.',
                 9, False, GREY)]])
    return s


for i in (21, 22, 24, 25, 26):
    add(OWN[i - 1], 'o%d' % i)
    if i == 22:
        add(bench_changes_slide(), 'bchg')

# ===================================================================================================== 15: design rule (item 12)
RB = OWN[26]
CARDS = [(1, 'Keep', 'only designs with a correct output that are faster than the CPU', RGBColor(0x2F, 0x6F, 0xDB)),
         (2, 'Correct', 'build a few designs in Vivado; scale every HLS resource number by routed / HLS', RGBColor(0x76, 0x4B, 0xC4)),
         (3, 'Remove', 'every design that is both bigger and slower than another one', RGBColor(0x0B, 0x8A, 0x7E)),
         (4, 'Pick', 'the 3 designs with the smallest corrected share of the chip (s)', RGBColor(0xE2, 0x6D, 0x2A)),
         (5, 'Build', 'all 3 in Vivado; keep the one with the lowest measured NCF', RGBColor(0x2E, 0x8B, 0x47))]
CARD_R = 0.16                                         # owner 2026-12-02 16:51: rounder corners (share of the short side)
CW, CH = 2.35, 1.25                                   # card (sharp corners, as the owner's drawing)
ROWY = (1.35, 2.85 + 20 / 192.0)                      # top of card row 1 and row 2 (owner 18:16: rows 20 px further apart)
HEAD_PT = 16
CUT_TAG = ''                                          # cut picture file suffix (other card sizes)
SLOT = {1: (0.72, 1.35), 2: (3.80, 1.35), 3: (6.88, 1.35), 4: (2.26, 2.85), 5: (5.34, 2.85)}   # left of the digit
DIGIT_NUDGE = float(os.environ.get('RULE_DIGIT_NUDGE', '0'))   # owner 2026-12-02 17:22: digit a little right, over its cut's white edge
DIGIT_PIC_DX = 2 / 192.0                                  # owner 2026-12-02 17:47: digit 2 px (at 1920 px) right of its cut
DPAD = 0.30                                           # the digit picture (with its cut-out) is this much taller than the card
EDGE = RGBColor(0x1F, 0x29, 0x37)                    # outline of the digits: the dark text colour of the deck
DIGIT_DIR = os.path.join(SL, 'master', 'digits')


def shade(c, f=0.30):
    return RGBColor(*[int(v * (1 - f)) for v in c])


_DIGITS = set()


def digit_png(n, fill):
    """Owner 2026-12-02: a heavy digit with a wide outline of another colour, standing on the left edge of its card;
    the card is cut away under the digit (white cut-out around it), so the card's left edge is not seen through the
    digit. Drawn as a picture: a text outline is not drawn by every viewer."""
    from PIL import Image, ImageDraw, ImageFilter
    os.makedirs(DIGIT_DIR, exist_ok=True)
    out = os.path.join(DIGIT_DIR, 'digit_%d.png' % n)
    if out in _DIGITS:
        return out
    _DIGITS.add(out)
    size, stroke, margin = 700, 34, 0     # owner 17:25: no white halo; the cut follows the outline itself
    font = ImageFont.truetype(FONTS[True], size)
    dig = Image.new('RGBA', (size * 2, size * 2), (0, 0, 0, 0)); d = ImageDraw.Draw(dig)
    d.text((size // 2, size // 4), str(n), font=font, fill=tuple(fill) + (255,), stroke_width=stroke,
           stroke_fill=tuple(EDGE) + (255,))
    a = dig.split()[-1].point(lambda v: 255 if v > 0 else 0)
    # owner 2026-12-02 17:25: the cut is the digit's own silhouette at full size (no dilation = no white halo);
    # owner 16:57: open bays stay card, only closed holes (inside 4, 6, 8, 9, 0) are filled
    from PIL import ImageDraw as _D
    ff = a.copy(); _D.floodfill(ff, (0, 0), 128)
    cut = a.copy(); cut.paste(255, mask=ff.point(lambda v: 255 if v == 0 else 0))
    if margin:
        cut = cut.filter(ImageFilter.MaxFilter(2 * margin + 1))
    box_ = cut.getbbox()                              # the picture and its cut-out mask share one frame
    dig.crop(box_).save(out)                          # owner 2026-12-02 16:51: no white edge on the digit itself
    cut.crop(box_).save(out.replace('digit_', 'cutmask_'))
    return out


def card_cut_png(n, png, dx, dw, dh, x, y, col=None):
    """Picture between the card and the digit (owner 2026-12-02 17:41, his edits of slides 30-38 in Claude Slides):
    - white under the digit, 3 px inside its outline (no light seam where the digit's soft edge meets the card);
    - white over card pieces cut off from the card body by the digit (5: the lower bowl's inside);
    - card colour in a bay of the digit that opens toward the card, up to the digit (5: under the top bar)."""
    from PIL import Image, ImageChops, ImageDraw, ImageFilter
    import numpy as np
    from scipy import ndimage
    m = Image.open(png.replace('digit_', 'cutmask_')).convert('L')
    ppi = m.width / dw
    top = DPAD / 2
    card = Image.new('L', m.size, 0)
    r = CARD_R * min(CW, CH) * ppi
    x0, y0, y1 = (x - dx) * ppi, top * ppi, (top + CH) * ppi
    ImageDraw.Draw(card).rounded_rectangle([x0, y0, (x - dx + CW) * ppi, y1], radius=r, fill=255)
    D = np.array(m) > 127
    R = np.array(card) > 127
    H, W = D.shape
    D2 = ndimage.binary_dilation(D, np.ones((11, 11), bool))   # thin channels along the outline do not join pieces
    lab, _ = ndimage.label(R & ~D2)
    body = set(lab[:, -1][lab[:, -1] > 0])                      # card pieces that reach past the digit
    _, (iy, ix) = ndimage.distance_transform_edt(lab == 0, return_indices=True)
    lab = lab[iy, ix]                                            # band along the outline joins its nearest piece
    K = np.isin(lab, list(body)) & R & ~D
    dead = R & ~D & ~K
    ix0 = int(round(x0))
    strip = np.zeros_like(D); strip[int(y0):int(y1) + 1, :ix0 + 1] = True
    L = strip & ~D
    lab2, n2 = ndimage.label(L)
    open_ = set(lab2[:, 0]) | set(lab2[int(y0), :]) | set(lab2[min(int(y1), H - 1), :])
    edge = K[:, ix0 + 1] if ix0 + 1 < W else np.zeros(H, bool)
    touch = set(lab2[:, ix0][edge]) - {0}
    bay = np.isin(lab2, [k for k in touch if k not in open_])
    under = np.array(Image.fromarray((D & R).astype(np.uint8) * 255).filter(ImageFilter.MinFilter(7))) > 127
    grow = np.ones((13, 13), bool)                                # 6 px past the card edge (owner 18:16: no white seam)
    dead = ndimage.binary_dilation(dead, grow) & ~K
    bay = ndimage.binary_dilation(bay, grow) & ~dead
    white = under | dead
    # owner 18:16 (digit drawn 2 px right of its cut): the 3 px band inside the outline stays card-coloured only
    # where card lies on both sides; next to white (page or cut-off piece) it is white, so no card sliver shows
    plain = (~R & ~D & ~bay) | dead
    white |= ndimage.binary_dilation(plain, np.ones((9, 9), bool)) & D & R
    pad = 10                                                     # the card edge may land a screen pixel off: white
    for yy in range(max(int(y0), 0), min(int(y1) + 1, H)):       # continues 10 px left of it wherever it meets the edge
        if white[yy, min(ix0 + 2, W - 1)]:
            white[yy, max(ix0 - pad, 0):ix0 + 3] = True
    out = np.zeros((H, W, 4), np.uint8)
    out[white] = (255, 255, 255, 255)
    if col is not None:
        out[bay] = (col[0], col[1], col[2], 255)
    path = os.path.join(DIGIT_DIR, 'cut_%d%s.png' % (n, CUT_TAG))
    Image.fromarray(out, 'RGBA').save(path)
    return path


CARDX = {}


def mid_right(png):
    """Right edge of the digit at half its height, as a share of the picture width (the card starts there)."""
    from PIL import Image
    im = Image.open(png); a = im.split()[-1]; w, h = im.size
    row = [a.getpixel((x, h // 2)) for x in range(w)]
    return max(x for x in range(w) if row[x] > 128) / float(w)


def slots():
    """Left of each digit: units (digit + card) with equal gaps, row 1 across 0.72-9.72 in, row 2 centred."""
    from PIL import Image
    unit = {}
    for n, _, _, col in CARDS:
        iw, ih = Image.open(digit_png(n, col)).size
        unit[n] = (CH + DPAD) * iw / ih * 0.58 + CW
    gap = 25 / 192.0                                  # owner 2026-12-02 17:50: 5 px, 18:16: 20 px more = 25 px (at 1920 px)
    out, x = {}, 0.72 + (9.0 - sum(unit[k] for k in (1, 2, 3)) - 2 * gap) / 2
    for k in (1, 2, 3):
        out[k] = (x, ROWY[0]); x += unit[k] + gap
    w2 = unit[4] + gap + unit[5]; x = 0.72 + (9.0 - w2) / 2
    out[4] = (x, ROWY[1]); out[5] = (x + unit[4] + gap, ROWY[1])
    return out


def rule_slide(n_shown, big=None, feedback=False, cards=None, head_title='Our rule: how one design per benchmark is chosen',
               final=None, title_ref=None, side=None):
    """Five numbered cards (3 + 2), one built per step. cards = [(n, head, text, colour)] or
    [(n, head, [paragraph runs...], colour)]; final(s) draws what the last slide adds."""
    s = dup(RB); drop(*content(s))
    title(s, head_title, title_ref or OWN[30])
    if side:
        r = side_label(s).text_frame.paragraphs[0].runs
        r[0].text = side
        for x in r[1:]:
            x.text = ''
    G = {}
    for n, head, text, col in (cards or CARDS):
        if n > n_shown:
            continue
        png = digit_png(n, col)
        from PIL import Image
        iw, ih = Image.open(png).size
        dh = CH + DPAD; dw = dh * iw / ih
        dx, y = slots()[n]
        x = dx + dw * 0.58                            # the card starts right of the digit's open bays (owner's example)
        tx0 = dx + dw + 0.04                          # text right of the whole digit
        dx -= float(os.environ.get('RULE_DIGIT_SHIFT', '0'))   # check only: the digit further left, the cut follows it
        card = box(s, '!!c%d' % n, x, y, CW, CH, col, radius=CARD_R)
        cutp = card_cut_png(n, png, dx + DIGIT_NUDGE, dw, dh, x, y, col)
        cut = s.shapes.add_picture(cutp, Inches(dx + DIGIT_NUDGE), Inches(y - DPAD / 2), Inches(dw), Inches(dh))
        cut._element.xpath('./*[1]/p:cNvPr')[0].set('name', '!!c%dx' % n)
        k = CH / 1.25
        hd = box(s, '!!c%dh' % n, tx0, y + 0.10 * k, x + CW - 0.08 - tx0, 0.36 * k, inset=0, paras=[[(head, HEAD_PT, True, WHITE)]])
        tx = box(s, '!!c%dt' % n, tx0, y + 0.48 * k, x + CW - 0.08 - tx0, CH - 0.54 * k, anchor=MSO_ANCHOR.TOP, inset=0,
                 paras=[[(text, 9, False, WHITE)]] if isinstance(text, str) else text)
        pic = s.shapes.add_picture(png, Inches(dx + DIGIT_NUDGE + DIGIT_PIC_DX), Inches(y - DPAD / 2), Inches(dw), Inches(dh))
        pic._element.xpath('./*[1]/p:cNvPr')[0].set('name', '!!c%dd' % n)
        G[n] = [card, cut, hd, tx, pic]; CARDX[n] = x
    if feedback:
        box(s, '!!fb', 2.75, 4.45, 5.55, 0.42, RGBColor(0xFD, 0xEC, 0xEC), RED, radius=0.3, lw=1.25,
            paras=[[('Vivado misses 100 MHz  →  take the next design of the list', 12, True, RED)]])
        x4, x5 = [CARDX[k] + CW / 2 for k in (4, 5)]
        yb = ROWY[1] + CH + 0.02
        arrow(s, '!!fb1', x5, yb, x5, 4.43, RED, 2)
        arrow(s, '!!fb2', x4, 4.43, x4, yb, RED, 2)
    if final:
        final(s)
    if big:
        enlarge(s, G[big], kmax=2.2)
    return s


rules = []
for n in range(1, 6):
    rules.append(rule_slide(n, big=n))
    rules.append(rule_slide(n))
rules.append(rule_slide(5, feedback=True))
seq(rules, 'rule', 'rul')

# ===================================================================================================== 16: output check
# owner 2026-12-02 18:16: his old output-check slide removed (the card build below replaces it)

# owner 2026-12-02 17:56: the output check built like the rule slide (cards one by one), AFTER the old slide 17,
# which stays for comparison (same number 17)
def _ck(desc):
    return [[(desc, 9, False, WHITE)]]


# owner 2026-12-02 18:11 (his edit of the last build page): short card texts only, no bottom boxes, the 'dropped'
# sentence in a red box of the same size as the cards, all cards a little smaller, three rows
CHECK = [(1, 'C simulation', _ck('wrapper + unchanged kernel'), CARDS[0][3]),
         (2, 'C/RTL cosim', _ck('the RTL made by HLS, same test bench'), CARDS[1][3]),
         (3, 'AXI output', _ck('rebuilt from the words the RTL writes'), CARDS[2][3]),
         (4, 'SoC simulation', _ck('RTL + interface + memory model'), CARDS[3][3]),
         (5, 'Routed netlist', _ck('every write at the same clock as the RTL'), CARDS[4][3])]
CK_TITLE = 'How we know the output is right: golden = output of the unchanged MachSuite kernel on the same data'


def check_final(s):
    w2 = slots()[5][0] + (slots()[5][0] - slots()[4][0]) - slots()[4][0]   # width of row 2 (two units + gap)
    cx = slots()[4][0] + (CARDX[5] + CW - slots()[4][0]) / 2               # centre of row 2
    box(s, '!!ckd', cx - CW / 2, ROWY[1] + CH + (ROWY[1] - ROWY[0] - CH), CW, CH, RGBColor(0xFD, 0xEC, 0xEC), RED,
        radius=CARD_R, lw=1.5, paras=[[('a design that fails a check is dropped', 13, True, RED)]])


_saved = (CW, CH, ROWY, HEAD_PT, CUT_TAG)
CW, CH, ROWY, HEAD_PT, CUT_TAG = 1.95, 1.0, (1.28, 2.53 + 20 / 192.0), 13, '_ck'
CK = dict(cards=CHECK, head_title=CK_TITLE, title_ref=OWN[29], side='Output check')
checks = []
for n in range(1, 6):
    checks.append(rule_slide(n, big=n, **CK))
    checks.append(rule_slide(n, **CK))
checks.append(rule_slide(5, final=check_final, **CK))
CW, CH, ROWY, HEAD_PT, CUT_TAG = _saved
seq(checks, 'o30', 'ock')

# ===================================================================================================== 17: FPGA area (item 13)
a1, a2 = OWN[30], OWN[31]
f1, c1 = by_name(a1, 'Picture 2005562351'), by_name(a1, 'Rectangle 2005562352')
h = 3.62; w = f1.width / f1.height * h
f1.left, f1.top, f1.width, f1.height = Inches(CX - w / 2), Inches(1.32), Inches(w), Inches(h)
c1.left, c1.width, c1.top = Inches(CX - 2.6), Inches(5.2), Inches(1.32 + h + 0.02)
c1.text_frame.paragraphs[0].alignment = PP_ALIGN.CENTER
c2 = by_name(a2, 'Rectangle 2005562352'); c2.text_frame.paragraphs[0].alignment = PP_ALIGN.LEFT
seq([a1, a2], 'area', 'area')

# ===================================================================================================== 18-21
for i in (33, 34, 35, 36):
    add(OWN[i - 1], 'o%d' % i)


# ----- owner 2026-12-02 item 4: the text of slides 20 (comparing scenario) and 22 (benchmarks) ran into each other
def rect_n(s, n):
    return by_name(s, 'Rectangle %d' % (2005560000 + n))


def legend_row(s, items, x, y, pt):
    """items = [(square no, text no)]: squares and labels one after the other, label widths from the text."""
    for sq, tx in items:
        q, t = rect_n(s, sq), rect_n(s, tx)
        q.left, q.top = Inches(x), Inches(y + 0.035)
        text = t.text_frame.text.replace('\n', ' ')
        for p in list(t.text_frame.paragraphs)[1:]:
            p._p.getparent().remove(p._p)
        r0 = t.text_frame.paragraphs[0].runs
        r0[0].text = text
        for r in r0[1:]:
            r._r.getparent().remove(r._r)
        r0[0].font.size = Pt(pt)
        w = text_w(text, pt) + 0.08
        t.left, t.top, t.width, t.height = Inches(x + 0.16), Inches(y), Inches(w), Inches(0.18)
        t.text_frame.word_wrap = False; t.text_frame.margin_left = t.text_frame.margin_right = Inches(0.02)
        x += 0.16 + w + 0.14


cs = OWN[33]
legend_row(cs, [(2361, 2362)], 0.95, 2.56, 8.5)
legend_row(cs, [(2363, 2364), (2365, 2366)], 0.95, 2.76, 8.5)
legend_row(cs, [(2392, 2393), (2394, 2395), (2396, 2397)], 5.02, 2.78, 8)
legend_row(cs, [(2398, 2399), (2400, 2401), (2402, 2403)], 5.02, 2.96, 8)
rect_n(cs, 2404).top = Inches(3.14)

bm = OWN[35]
COLS = {0.80: (0.80, 1.12), 1.95: (1.92, 0.62), 2.50: (2.54, 0.62), 3.10: (3.16, 0.62), 3.75: (3.78, 0.62), 4.40: (4.40, 0.65),
        5.30: (5.30, 1.10), 6.45: (6.40, 0.72), 7.15: (7.12, 0.78), 7.90: (7.90, 0.78), 8.65: (8.68, 0.87)}
for sh in list(bm.shapes):
    if not sh.name.startswith('Rectangle 20055'):
        continue
    x = round(sh.left / E, 2)
    if x in COLS and 1.7 < sh.top / E < 4.4:
        nx, nw = COLS[x]; sh.left, sh.width = Inches(nx), Inches(nw)
        tf = sh.text_frame; tf.margin_left = tf.margin_right = Inches(0.03)
        if 1.7 < sh.top / E < 1.9:                     # header row: two short lines at 8.5 pt
            for r in sh._element.iter(qn('a:rPr')):
                r.set('sz', '850')
by_name(bm, 'Rounded Rectangle 2005562351').width = Inches(4.25)

# ===================================================================================================== message boxes (items 7-11)
D = AB.table()
below = {(m, a): sum(1 for d in AB.best(D, m).values() if d['ncf'][(m, a)] < 1) for m in AB.MODES for a in AB.ALPHAS}
assert (below[('A', 0.2)], below[('B', 0.2)], below[('A', 0.5)], below[('B', 0.5)], below[('A', 0.8)], below[('B', 0.8)]) == (6, 8, 1, 2, 0, 0), below
G5 = 'g'


def rewrite(sh, paras):
    """New text with the owner's style: same size, dark text, highlights in the owner's colour (accent 5), red."""
    tf = sh.text_frame; p0 = tf.paragraphs[0]
    size = [r.font.size for p in tf.paragraphs for r in p.runs if r.font.size][0]
    hi = [r for p in tf.paragraphs for r in p.runs if r._r.find('.//' + qn('a:schemeClr')) is not None]
    hi_rpr = copy.deepcopy(hi[0]._r.find(qn('a:rPr'))) if hi else None
    for p in list(tf.paragraphs)[1:]:
        p._p.getparent().remove(p._p)
    for r in list(p0.runs):
        r._r.getparent().remove(r._r)
    for i, runs in enumerate(paras):
        pa = p0 if i == 0 else tf.add_paragraph()
        pa.alignment = PP_ALIGN.CENTER
        for t, kind in runs:
            r = pa.add_run(); r.text = t; r.font.size = size; r.font.name = 'Arial'
            if kind == G5 and hi_rpr is not None:
                r._r.remove(r._r.find(qn('a:rPr'))); n = copy.deepcopy(hi_rpr); n.set('sz', str(int(size.pt * 100)))
                r._r.insert(0, n)
            else:
                r.font.color.rgb = RED if kind == 'r' else DARK


def centre(*boxes, gap=0.12):
    tot = sum(b.height for b in boxes) / E + gap * (len(boxes) - 1)
    y = CY - tot / 2
    for b in boxes:
        b.left = Inches(CX - b.width / E / 2); b.top = Inches(y); y += b.height / E + gap


def msg(i):
    return [sh for sh in OWN[i - 1].shapes if sh.name.startswith('Rounded Rectangle')]


# 22/23 one benchmark (owner said 1 of 9 in B at alpha 0.5: the data say 2, aes and gemm_blocked)
m = msg(38)[0]
rewrite(m, [[('At α = 0.2: ', ''), ('6 of 9', G5), (' in A, ', ''), ('8 of 9', G5), (' in B;', '')],
            [('At α = 0.5: ', ''), ('1 of 9', G5), (' in A, ', ''), ('2 of 9', G5), (' in B;', '')],
            [('At α = 0.8: ', ''), ('none', 'r'), ('.', '')]])
centre(m)
seq([OWN[36], OWN[37]], 'one', 'one')
# 24/25 s_max
m = msg(40)[0]; rewrite(m, [[('Only a ', ''), ('small', G5), (' eFPGA pays off.', '')]]); centre(m)
seq([OWN[38], OWN[39]], 'smax', 'smax')
# ----------------------------------------------------------------------------------------- formula slides (owner 2026-12-02 21:26 .. 23:20)
# Reprogramming (29/38) and Co-Resident (33/38) formulas as build steps: each row first large in the middle with its
# name above and one plain sentence under it (key words in the formula colours), SoC and CPU energy side by side, the
# slide title stays readable, then the whole slide with the rows a little larger. Rows = LaTeX pictures made by
# formula_rows.py (master/formulas/). The stacked 'NCF per set size' chart follows the formula slide.
FD = os.path.join(SL, 'master', 'formulas')
F_OR, F_BL, F_TE = RGBColor(0xD9, 0x66, 0x1F), RGBColor(0x4A, 0x86, 0xE8), RGBColor(0x1E, 0x8C, 0x7E)
F_TITLE = 'Rectangle 2005562350'
F_LAB = ['Rectangle %d' % n for n in (2005562353, 2005562356, 2005562359, 2005562362, 2005562365)]
F_PICS = [('Picture 2005562351', 'Picture 2005562352'), ('Picture 2005562354', 'Picture 2005562355'),
          ('Picture 2005562357', 'Picture 2005562358'), ('Picture 2005562360', 'Picture 2005562361'),
          ('Picture 2005562363', 'Picture 2005562364')]
F_SCF = 1.25 / 600                                  # inches per pixel of the 600-dpi rows on the whole-slide step
_g = lambda t: (t, 16, False, GREY)                 # noqa: E731
_k = lambda t, c: (t, 16, True, c)                  # noqa: E731
F_S_RUN = [_g('The end-to-end energy of b already holds the static power of its '), _k('own', F_OR),
           _g(' eFPGA share. We take it out here and add it back below, at the size of the '), _k('set', F_OR), _g('.')]
F_S_NCF = [_g('An area part ('), _k('embodied', F_OR), _g(') plus an energy part ('), _k('operational', F_TE),
           _g('). '), _k('NCF < 1', DARK), _g(': the SoC is more sustainable than the CPU alone.')]
F_SENT = {
    'reprogram': [[_g('The benchmarks take turns on one eFPGA, so it is sized for the '), _k('largest design', F_OR),
                   _g('; a smaller design leaves part of it unused.')], F_S_RUN,
                  [_k('SoC', F_BL), _g(': every run pays the static power of the whole eFPGA, sized for the set.  '),
                   _k('CPU', F_TE), _g(': the same benchmarks run on the CPU alone.')], F_S_NCF],
    'coresident': [[_g('All designs stay on one eFPGA '), _k('together', F_OR),
                    _g(', with one shared interface; the fullest of the four resources sets its size.')], F_S_RUN,
                   [_k('SoC', F_BL), _g(': the shared eFPGA leaks the whole time, at the highest static power of the set.  '),
                    _k('CPU', F_TE), _g(': the same benchmarks run on the CPU alone.')], F_S_NCF]}
F_NOTES = {
    'reprogram': ['FPGA share. The benchmarks take turns: the FPGA is reprogrammed for each one. So the chip must be big '
                  'enough for the largest design of the set: s_set is the max of the shares s_b.',
                  'One run. E_b is the published end-to-end energy of benchmark b on the SoC; it already holds the static '
                  'power of its own share s_b. We take that out, because below every run pays the static power of the whole '
                  'set share s_set.',
                  'SoC and CPU energy. The SoC side adds all runs plus the eFPGA static of each run at the size s_set '
                  '(framed). The CPU alone runs the same benchmarks. These two energies are compared in the NCF.',
                  'Result. An embodied part with the chip area and an operational part with the energy ratio. Colours: '
                  's_set from the first row, E_SoC and E_CPU from the energy rows. NCF below 1: the SoC is more sustainable.',
                  'The whole slide.'],
    'coresident': ['FPGA share. All designs stay on the FPGA together, one runs at a time. The chip must hold all of them '
                   'plus one interface: per resource we add the designs, and the fullest resource gives s_set.',
                   'One run. As before: E_b already holds the static power of its own share s_b; we take it out here.',
                   'SoC and CPU energy. The shared eFPGA leaks during the total time of all runs, at the largest static '
                   'power of the members. The CPU alone runs the same benchmarks.',
                   'Result. Same NCF as before: embodied part with the area, operational part with the energy ratio.',
                   'The whole slide.']}


def f_shape(s, name):
    return [sh for sh in s.shapes if sh.name == name][0]


def f_veil(s):
    v = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.5), 0, Inches(9.5), Inches(5.15))
    v.fill.solid(); v.fill.fore_color.rgb = WHITE; v.line.fill.background(); nostyle(v)
    etree.SubElement(v._element.find('.//' + qn('a:srgbClr')), qn('a:alpha')).set('val', '98000')
    v._element.xpath('./*[1]/p:cNvPr')[0].set('name', '!!veil')
    t = f_shape(s, F_TITLE)._element; tree = s.shapes._spTree
    tree.remove(t); tree.append(t)                    # the slide title stays readable on every step


def f_rows(s, scen):
    """The deck's prefix + expression pictures -> one LaTeX row each, stacked from y = 1.45 in, 0.15 in apart; each
    row name (16 pt) centred on its row's main line. The row keeps the expression picture's name (Morph pairs it)."""
    import json
    from PIL import Image as _I
    rows = []; y = 1.45
    for i, (pa, pb) in enumerate(F_PICS):
        lab = f_shape(s, F_LAB[i])
        png = os.path.join(FD, 'row%s%d.png' % (scen, i + 1)); meta = json.load(open(png[:-4] + '.json'))
        w, h = _I.open(png).size; W_, H_ = w * F_SCF, h * F_SCF
        pic = s.shapes.add_picture(png, Inches(2.5), Inches(y), Inches(W_), Inches(H_))
        pic._element.xpath('./*[1]/p:cNvPr')[0].set('name', pb)
        for para in lab.text_frame.paragraphs:
            for r in para.runs:
                r.font.size = Pt(16)
        lab.top = int(Inches(y + meta['axis'] * H_) - lab.height / 2)
        drop(f_shape(s, pa), f_shape(s, pb))
        rows.append((lab, pic)); y += H_ + 0.15
    return rows


def f_big(s, rows, idx, sentence):
    """Rows idx large: one in the middle, or two side by side; each name centred above, the sentence under them."""
    labs = [rows[i][0] for i in idx]; pics = [rows[i][1] for i in idx]
    tree = s.shapes._spTree
    for sh in labs + pics:
        tree.remove(sh._element)
    f_veil(s)
    for sh in labs + pics:
        tree.append(sh._element)
    ws = [p.width / E for p in pics]; hs = [p.height / E for p in pics]
    LH, LG, SG, SH, HG = 0.45, 0.2, 0.3, 0.62, 0.55
    top, bot = 1.4, 5.05
    k = min(2.8, (8.6 - HG * (len(idx) - 1)) / sum(ws), (bot - top - LH - LG - SG - SH) / max(hs))
    y = top + (bot - top - (LH + LG + k * max(hs) + SG + SH)) / 2
    x = CX - (k * sum(ws) + HG * (len(idx) - 1)) / 2
    for lab, pic, w, h in zip(labs, pics, ws, hs):
        lab.left, lab.top, lab.width, lab.height = Inches(x + k * w / 2 - 2.0), Inches(y), Inches(4.0), Inches(LH)
        for para in lab.text_frame.paragraphs:
            para.alignment = PP_ALIGN.CENTER
            for r in para.runs:
                r.font.size = Pt(24)
        pic.width, pic.height = Inches(w * k), Inches(h * k)
        pic.left, pic.top = Inches(x), Inches(y + LH + LG + (max(hs) - h) * k / 2)
        x += w * k + HG
    box(s, '!!sentence', CX - 4.3, y + LH + LG + k * max(hs) + SG, 8.6, SH, inset=0, paras=[sentence])


def formula_steps(src, scen):
    steps = []
    for idx, si in (([0], 0), ([1], 1), ([2, 3], 2), ([4], 3), (None, None)):
        s = dup(src)
        rows = f_rows(s, scen)
        if idx is not None:
            for i in range(max(idx) + 1, 5):
                drop(*rows[i])
            f_big(s, rows, idx, F_SENT[scen][si])
        steps.append(s)
    for s, note in zip(steps, F_NOTES[scen]):
        s.notes_slide.notes_text_frame.text = note
    return steps


def stacked_chart(s, scen):
    """'NCF per set size' with each bar split into embodied (patterned) and operational (formula_rows.py)."""
    old = [sh for sh in s.shapes if sh.shape_type == 13 and sh.width > Inches(5)][0]
    s.shapes.add_picture(os.path.join(FD, 'ncf_stacked_%s.png' % scen), old.left, old.top, width=old.width)
    drop(old)
    return s


add(OWN[40], 'o41'); add(OWN[41], 'o42')
# 28/29 intermittent: f_c is the smallest share, so 'at least'
m = msg(44)[0]
rewrite(m, [[('At α = 0.2: at least ', ''), ('19–69 % (A)', G5), (' / ', ''), ('16–95 % (B)', G5)],
            [('At α = 0.5: at least ', ''), ('78 % (A)', G5), (' / ', ''), ('65 %, 91 % (B)', G5)],
            [('of the runs on the eFPGA.', '')]])
centre(m)
seq([OWN[42], OWN[43]], 'fc', 'fc')
seq(formula_steps(OWN[44], 'reprogram'), 'o45', 'rpf')
add(stacked_chart(OWN[49], 'reprogram'), 'o50')   # owner 23:19: the chart right after the formulas


def two_box_set(first, a, b, tbl, key, line2):
    """Charts large (no box), + box 1, + box 2, then the charts smaller with the table next to them (items 10, 11)."""
    pics = []
    for s in (first, a, b):
        pic = by_name(s, 'Picture 2005562351'); pics.append(pic)
        w = 9.15; h = pic.height / pic.width * w
        pic.left, pic.top, pic.width, pic.height = Inches(0.62), Inches(1.36), Inches(w), Inches(h)
        for sh in list(s.shapes):
            if sh.name == 'TextBox 2005562352':
                drop(sh)
    one = msg_shapes(a)[0]
    one_b, two = msg_shapes(b)
    for bx in (one, one_b):
        rewrite(bx, [[('Look at the ', ''), ('set', 'r'), (' of benchmarks, ', ''), ('not one by one', 'r'), ('.', '')]])
    rewrite(two, line2)
    centre(one)
    centre(one_b, two)
    seq([first, a, b, tbl], key, key)


def msg_shapes(s):
    return [sh for sh in s.shapes if sh.name.startswith('Rounded Rectangle')]


two_box_set(OWN[45], OWN[46], OWN[47], OWN[48], 'rep',
            [[('At α = 0.2: ', ''), ('all 9', G5), (' benchmarks stay sustainable;', '')],
             [('At α = 0.5: only ', ''), ('1', G5), (' (A) / ', ''), ('3', G5), (' (B);', '')],
             [('At α = 0.8: ', ''), ('none', 'r'), ('.', '')]])
add(OWN[50], 'o51')
seq(formula_steps(OWN[51], 'coresident'), 'o52', 'crf')
add(stacked_chart(OWN[56], 'coresident'), 'o57')
two_box_set(OWN[52], OWN[53], OWN[54], OWN[55], 'cor',
            [[('At α = 0.2: up to ', ''), ('4', G5), (' (A and B) benchmarks stay sustainable;', '')],
             [('At α = 0.5: only ', ''), ('1', G5), (';', '')],
             [('At α = 0.8: ', ''), ('none', 'r'), ('.', '')]])
add(OWN[57], 'o58'); add(OWN[58], 'git')

# owner 2026-12-02 18:28: references and a thank-you slide at the end (before the backup)
REFS = [
    'L. Eeckhout, "FOCAL: A first-order carbon model to assess processor sustainability," in Proc. ASPLOS, Vol. 2, 2024, pp. 401–415, doi: 10.1145/3620665.3640415.',
    'B. Reagen, R. Adolf, Y. S. Shao, G.-Y. Wei, and D. Brooks, "MachSuite: Benchmarks for accelerator design and customized architectures," in Proc. IISWC, 2014, pp. 110–119.',
    'T. E. Carlson, W. Heirman, and L. Eeckhout, "Sniper: Exploring the level of abstraction for scalable and accurate parallel multi-core simulation," in Proc. SC, 2011, Art. no. 52.',
    'S. Li, J. H. Ahn, R. D. Strong, J. B. Brockman, D. M. Tullsen, and N. P. Jouppi, "McPAT: An integrated power, area, and timing modeling framework for multicore and manycore architectures," in Proc. MICRO, 2009, pp. 469–480.',
    'Advanced Micro Devices, Inc., Vitis High-Level Synthesis User Guide, UG1399 (v2025.2), 2025.',
    'Advanced Micro Devices, Inc., Vivado Design Suite User Guide: Logic Simulation, UG900, and Power Analysis and Optimization, UG907 (v2022.2), 2022.',
    'Advanced Micro Devices, Inc., 7 Series FPGAs Packaging and Pinout Product Specification, UG475 (v1.20), Mar. 2024.',
    'Arm Ltd., Arm DynamIQ Shared Unit-110 Technical Reference Manual, r4p0, Doc. ID 101381_0400_11_en, Jun. 2022.',
]


def refs_slide():
    s = dup(OWN[58]); drop(*content(s))                # frame of the GIT slide (footer part: Results)
    title(s, 'References', OWN[30])
    r = side_label(s).text_frame.paragraphs[0].runs
    r[0].text = 'References'
    for x in r[1:]:
        x.text = ''
    box(s, '!!refs', 0.8, 1.25, 8.8, 3.75, anchor=MSO_ANCHOR.TOP, align=PP_ALIGN.LEFT, inset=0.02,
        paras=[[('[%d]  ' % (i + 1), 10, True, BLUE), (t, 10, False, DARK)] for i, t in enumerate(REFS)])
    for pa in s.shapes[-1].text_frame.paragraphs:
        pa.space_after = Pt(5)
    return s


def thanks_slide():
    s = dup(OWN[59])                                   # the divider layout of the Backup slide
    for sh in s.shapes:
        if sh.has_text_frame and sh.text_frame.text.strip() == 'Backup':
            sh.text_frame.paragraphs[0].runs[0].text = 'Thank you' if sh.left > 0 else 'Thank you'
    box(s, '!!q', 0.8, 3.45, 8.8, 0.5, paras=[[('Questions?', 20, False, GREY)]])
    return s


add(refs_slide(), 'refs'); add(thanks_slide(), 'thanks')
add(OWN[59], 'backup'); add(OWN[60], 'b1'); add(OWN[61], 'b2')

# ===================================================================================================== order, drop the rest
used = {id(s) for s, _ in ORDER}
lst = prs.slides._sldIdLst
ids = {s.slide_id: el for el in lst for s in prs.slides if int(el.get('id')) == s.slide_id}
for s in list(prs.slides):
    if id(s) not in used:
        el = ids[s.slide_id]; prs.part.drop_rel(el.get(qn('r:id'))); lst.remove(el)
for s, _ in ORDER:
    el = ids[s.slide_id]; lst.remove(el); lst.append(el)

# ===================================================================================================== numbers (item 1), footer (item 2)
MAIN = []
for s, k in ORDER:
    if k == 'backup':
        break
    if k not in MAIN and k != 'thanks':
        MAIN.append(k)
TOT = len(MAIN)
NUM_W, NUM_H = 0.80, 0.43                           # 13 pt Open Sans: '00/00' ~ 0.48 in wide, digits ~ 0.13 in high


def number_text(k):
    if k in MAIN:
        return '%02d/%02d' % (MAIN.index(k) + 1, TOT)
    if k == 'thanks':
        return None
    if k.startswith('b') and k != 'backup' and k != 'bchg':
        return 'B%s' % k[1:]
    return None


for s, k in ORDER:
    old = [sh for sh in s.shapes if sh.left / E > 9.25 and sh.top / E > 5.0 and sh.name != 'section_nav'
           and not sh.name.startswith('!!num')]
    drop(*old)
    t = number_text(k)
    if t:
        nb = box(s, '!!num', 10 - NUM_W, 5.625 - NUM_H, NUM_W, NUM_H, BLUE, shape=MSO_SHAPE.RECTANGLE, inset=0,
                 paras=[[(t, 13, False, WHITE)]])
        nb.text_frame.margin_top = nb.text_frame.margin_bottom = 0
        r = nb.text_frame.paragraphs[0].runs[0]; r.font.name = 'Open Sans'
    for sh in s.shapes:
        if 'section_nav' in sh.name:
            sh.left, sh.width, sh.top, sh.height = Inches(1.4), Inches(7.2), Inches(5.2), Inches(0.37)
            tf = sh.text_frame; tf.word_wrap = False; tf.vertical_anchor = MSO_ANCHOR.MIDDLE
            tf.paragraphs[0].alignment = PP_ALIGN.CENTER

for s, _ in ORDER:                                   # shape ids unique on every slide (copied shapes keep their id)
    seen, ids_ = set(), [int(e.get('id')) for e in s.shapes._spTree.iter(qn('p:cNvPr'))]
    top = max(ids_ + [1])
    for e in s.shapes._spTree.iter(qn('p:cNvPr')):
        if int(e.get('id')) in seen:
            top += 1; e.set('id', str(top))
        seen.add(int(e.get('id')))

prs.save(OUT)
print('slides', len(ORDER), 'main numbers', TOT, '->', OUT)
