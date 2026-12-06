"""Owner 2026-12-06: the deck in the template of Methodology_slides_with_animations.html (two blue bands, white
logos, section dots + 'NN | Section' label in the bottom band, big page number 'N / TT'), with its animations
rebuilt as PowerPoint animations:
  - page change: fade (350 ms in the HTML -> PowerPoint 'fast' fade);
  - page number: only the digit that changes rolls (HTML v11): old digit Peek Out to the top, new digit Peek In
    from the bottom, both clipped to the band;
  - first page of a section: the section dot ignites (zoom with overshoot) with two waves, the label slides in, the
    dots after it are pushed to the right;
  - first page of each numbered slide: the content rises (fade + 18 px up, staggered by rows);
  - section divider: big coloured number, title, bar (HTML sec-div), rising in; the label of the section before is
    drawn into its dot and the dots close up (HTML exit01).
The old frame (left bar, rotated title, logos, section footer, number badge) is removed; the content is moved (and
only if it does not fit, scaled with its fonts) into the area between the bands.
Shapes that exist only for an animation (old digit, waves, old label on a divider) are named '!!anim...'; the PDF
is made from a copy without them (they would all be drawn on top of each other in a static PDF).
  python3 slides/scripts/template_1206.py <in.pptx> <out.pptx> [<out_for_pdf.pptx>]"""
import copy
import os
import re
import sys

from lxml import etree
from PIL import ImageFont
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Emu, Pt

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tpl_common import EMU, SH, SW, divider, is_frame, offslide, page_num, text  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
PX = SW / 1920                       # one HTML pixel in EMU (1920 x 1080 page)
BLUE = RGBColor(0x1E, 0x64, 0xC8)
PAPER = RGBColor(0xF7, 0xF9, 0xFC)
INK = RGBColor(0x14, 0x21, 0x3D)
DOT = RGBColor(0xA9, 0xC4, 0xF5)
TOT = RGBColor(0xE0, 0xE9, 0xFA)
# section: number, word, colour, light colour (01 and 03 = HTML; 02 purple and 04 red: the HTML has no colour for them,
# 02 is purple because the deck's blue would disappear on the blue band)
SECS = [('01', 'Introduction', '2E7D32', '43A047'), ('02', 'Related Works', '7B3FB5', 'A779D9'),
        ('03', 'Methodology', 'E8743B', 'F09A6B'), ('04', 'Results', 'C62828', 'EF5350')]
OLD02 = '4A86E8'
FONT = 'Arial'
BOLD = ImageFont.truetype('/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf', 1000)
REG = ImageFont.truetype('/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf', 1000)
TOP_Y, BOT_Y = 120 * PX, 960 * PX    # content area between the bands
AREA = (0.45 * EMU, 0.78 * EMU, 9.55 * EMU, 4.92 * EMU)   # where the content goes (left, top, right, bottom)
P = 'http://schemas.openxmlformats.org/presentationml/2006/main'


def rgb(h):
    return RGBColor.from_string(h)


def width_px(txt, size_px, bold=True):
    return (BOLD if bold else REG).getlength(txt) * size_px / 1000


# ---------------------------------------------------------------- shapes
def box(s, x, y, w, h, name, fill=None, shape=MSO_SHAPE.RECTANGLE, line=None, line_w=None):
    sp = s.shapes.add_shape(shape, Emu(int(x)), Emu(int(y)), Emu(int(w)), Emu(int(h)))
    sp.name = name
    if fill is None:
        sp.fill.background()
    else:
        sp.fill.solid(); sp.fill.fore_color.rgb = fill
    if line is None:
        sp.line.fill.background()
    else:
        sp.line.color.rgb = line; sp.line.width = line_w
    sp.shadow.inherit = False
    return sp


def label(s, x, y, w, h, txt, size_pt, color, name, bold=True, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.BOTTOM,
          outline=None):
    tb = s.shapes.add_textbox(Emu(int(x)), Emu(int(y)), Emu(int(w)), Emu(int(h)))
    tb.name = name
    tf = tb.text_frame
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf.word_wrap = False; tf.vertical_anchor = anchor
    tf.auto_size = None
    para = tf.paragraphs[0]; para.alignment = align
    r = para.add_run(); r.text = txt
    f = r.font; f.size = Pt(size_pt); f.bold = bold; f.name = FONT; f.color.rgb = color
    if outline:
        ln = etree.SubElement(r._r.get_or_add_rPr(), qn('a:ln'), w=str(int(Pt(outline[1]))))
        sf = etree.SubElement(ln, qn('a:solidFill')); etree.SubElement(sf, qn('a:srgbClr'), val=outline[0])
        rpr = r._r.get_or_add_rPr()            # a:ln must come before the fill in a:rPr
        rpr.remove(ln); rpr.insert(0, ln)
    return tb


def glow(sp, color, rad_pt, alpha):
    spPr = sp._element.spPr
    eff = spPr.find(qn('a:effectLst'))
    if eff is None:
        eff = etree.SubElement(spPr, qn('a:effectLst'))
    g = etree.SubElement(eff, qn('a:glow'), rad=str(int(Pt(rad_pt))))
    c = etree.SubElement(g, qn('a:srgbClr'), val=color); etree.SubElement(c, qn('a:alpha'), val=str(alpha * 1000))


def to_back(s, shapes):
    tree = s.shapes._spTree
    for k, sh in enumerate(shapes):
        tree.remove(sh._element); tree.insert(2 + k, sh._element)


# ---------------------------------------------------------------- frame
def bands(s, logos):
    made = [box(s, 0, 0, SW, TOP_Y, '!!tpl:band_top', BLUE), box(s, 0, BOT_Y, SW, SH - BOT_Y, '!!tpl:band_bottom', BLUE)]
    for key, (x, w) in (('fac', (128, 546)), ('ug', (1479, 313))):
        pic = s.shapes.add_picture(logos[key], Emu(int(x * PX)), Emu(int(18 * PX)), Emu(int(w * PX)), Emu(int(84 * PX)))
        pic.name = '!!tpl:logo_' + key; made.append(pic)
    to_back(s, made)


DOT_CY = 1020


def label_parts(cur):
    """x positions (px) of the bottom band for section cur (0..3): dots before, lit dot, label pieces, dots after."""
    num, word = SECS[cur][0], SECS[cur][1]
    x = 128; pos = {}
    for k in range(cur):
        pos[k] = x + 20; x += 62
    pos['lit'] = x + 20; x += 40 + 22
    nw = width_px(num, 112); pos['num'] = (x, nw); x += nw + 25
    pos['bar'] = x; x += 5 + 17
    ww = width_px(word, 80); pos['word'] = (x, ww); x += ww + 22
    for k in range(cur + 1, 4):
        pos[k] = x + 20; x += 62
    return pos


def dot(s, cx, d, color, name):
    return box(s, (cx - d / 2) * PX, (DOT_CY - d / 2) * PX, d * PX, d * PX, name, color, MSO_SHAPE.OVAL)


def section_band(s, cur, prefix='!!tpl'):
    """Dots and label in the bottom band. Returns dict of the shapes (for the animations)."""
    out = {'rest': []}
    if cur is None:
        for k in range(4):
            out['rest'].append(dot(s, 148 + 62 * k, 26, DOT, '%s:dot%d' % (prefix, k + 1)))
        return out
    num, word, col, light = SECS[cur]
    pos = label_parts(cur)
    for k in range(4):
        if k == cur:
            continue
        sp = dot(s, pos[k], 26, DOT, '%s:dot%d' % (prefix, k + 1))
        if k > cur:
            out['rest'].append(sp)
    lit = dot(s, pos['lit'], 40, rgb(col), '%s:dot%d_on' % (prefix, cur + 1)); glow(lit, light, 5, 55)
    out['lit'] = lit
    x, w = pos['num']
    out['num'] = label(s, x * PX, 960 * PX, (w + 8) * PX, (1083 - 960) * PX, num, 42, rgb(col), prefix + ':sec_num',
                       outline=('F7F9FC', 2.2))
    out['bar'] = box(s, pos['bar'] * PX, 984 * PX, 5 * PX, 72 * PX, prefix + ':sec_bar', PAPER,
                     MSO_SHAPE.ROUNDED_RECTANGLE)
    x, w = pos['word']
    out['word'] = label(s, x * PX, 960 * PX, (w + 10) * PX, (1069 - 960) * PX, word, 30, PAPER, prefix + ':sec_word')
    out['pos'] = pos
    return out


def page_number(s, n, tot, prev):
    """Big page number 'N / TT'; one text box per digit so that only the changed digit rolls. Returns
    [(new digit shape, old digit shape or None)] of the digits that change."""
    t = '/ %d' % tot if tot else ''
    tw = width_px(t, 60, bold=False) if t else 0
    right = 1792
    label(s, (right - tw - 4) * PX, 960 * PX, (tw + 8) * PX, (1068 - 960) * PX, t, 22.5, TOT, '!!tpl:pg_tot', bold=False,
          align=PP_ALIGN.RIGHT)
    ds = str(n); adv = width_px('0', 116)
    x_end = right - tw - (10 if t else 0)
    ps = str(prev) if isinstance(prev, int) else ''
    roll = []
    for i, ch in enumerate(reversed(ds)):
        x = x_end - adv * (i + 1)
        sp = label(s, x * PX, 960 * PX, adv * PX, (1080 - 960) * PX, ch, 43.5, PAPER, '!!tpl:pg_d%d' % i,
                   align=PP_ALIGN.CENTER)
        old = ps[-1 - i] if i < len(ps) else None
        if ps and old != ch:
            o = label(s, x * PX, 960 * PX, adv * PX, (1080 - 960) * PX, old, 43.5, PAPER, '!!anim:pg_old%d' % i,
                      align=PP_ALIGN.CENTER) if old is not None else None
            roll.append((sp, o))
    return roll


# ---------------------------------------------------------------- content fit
SZ_TAGS = (qn('a:rPr'), qn('a:defRPr'), qn('a:endParaRPr'))


def scale_shape(sh, s_, ox, oy, nx, ny):
    """Move the shape so that point (ox, oy) goes to (nx, ny), scaled by s_ around it."""
    sh.left = int(nx + (sh.left - ox) * s_); sh.top = int(ny + (sh.top - oy) * s_)
    if s_ != 1:
        sh.width = int(sh.width * s_); sh.height = int(sh.height * s_)
        for el in sh._element.iter(*SZ_TAGS):
            if el.get('sz'):
                el.set('sz', str(max(100, int(round(int(el.get('sz')) * s_)))))
        for g in sh._element.iter(qn('a:gridCol')):
            g.set('w', str(int(int(g.get('w')) * s_)))
        for tr in sh._element.iter(qn('a:tr')):
            tr.set('h', str(int(int(tr.get('h')) * s_)))


def invisible(sh):
    """An empty shape with no fill and no line (left over from Google Slides): not part of the content box."""
    if sh.shape_type not in (1, 17) or text(sh):
        return False
    spPr = sh._element.spPr
    ln = spPr.find(qn('a:ln'))
    return spPr.find(qn('a:noFill')) is not None and (ln is None or ln.find(qn('a:noFill')) is not None)


def full_page(sh):
    return sh.top <= 0.06 * EMU and sh.top + sh.height >= SH - 0.06 * EMU


def fit_group(pages):
    """One transform for all pages of one numbered slide (builds must not move between pages)."""
    l = t = 10 ** 12; r = b = -10 ** 12
    for s in pages:
        for sh in s.shapes:
            if is_frame(sh) or offslide(sh) or 'veil' in sh.name or full_page(sh) or invisible(sh):
                continue
            l = min(l, sh.left); t = min(t, sh.top); r = max(r, sh.left + sh.width); b = max(b, sh.top + sh.height)
    if r < l:
        return None
    al, at, ar, ab = AREA
    s_ = min(1.0, (ab - at) / (b - t), (ar - al) / max(r - l, 1))
    nx = l if (l >= al and l + (r - l) * s_ <= ar) else max(al, min(l, ar - (r - l) * s_))
    if s_ < 1 and (r - l) * s_ < ar - al:
        nx = al + ((ar - al) - (r - l) * s_) / 2 if l < al or r > ar else l
    ny = at if (b - t) * s_ <= ab - at else at
    return (s_, l, t, nx, ny)


def apply_fit(s, tf):
    s_, ox, oy, nx, ny = tf
    for sh in list(s.shapes):
        if is_frame(sh) or offslide(sh) or sh.name.startswith('!!tpl') or sh.name.startswith('!!anim'):
            continue
        if 'veil' in sh.name:                       # a build veil covers the whole content area
            sh.left, sh.top, sh.width, sh.height = 0, int(TOP_Y), SW, int(BOT_Y - TOP_Y)
            continue
        if full_page(sh) and sh.shape_type != 13:   # a panel over the whole height: keep it between the bands
            scale_shape(sh, 1, ox, oy, nx, ny)
            sh.top, sh.height = int(TOP_Y), int(BOT_Y - TOP_Y)
            continue
        scale_shape(sh, s_, ox, oy, nx, ny)


# ---------------------------------------------------------------- animations
class Timing:
    def __init__(self):
        self.id = 2; self.effects = []

    def nid(self):
        self.id += 1; return str(self.id)

    def _tgt(self, parent, spid):
        t = etree.SubElement(parent, qn('p:tgtEl')); etree.SubElement(t, qn('p:spTgt'), spid=str(spid))

    def _bhvr(self, parent, spid, dur, attr=None, delay=None, additive=None):
        b = etree.SubElement(parent, qn('p:cBhvr'))
        if additive:
            b.set('additive', additive)
        c = etree.SubElement(b, qn('p:cTn'), id=self.nid(), dur=str(dur), fill='hold')
        if delay is not None:
            sc = etree.SubElement(c, qn('p:stCondLst')); etree.SubElement(sc, qn('p:cond'), delay=str(delay))
        self._tgt(b, spid)
        if attr:
            al = etree.SubElement(b, qn('p:attrNameLst')); etree.SubElement(al, qn('p:attrName')).text = attr
        return b

    def set_vis(self, kids, spid, val, delay=0):
        st = etree.SubElement(kids, qn('p:set'))
        self._bhvr(st, spid, 1, 'style.visibility', delay)
        to = etree.SubElement(st, qn('p:to')); etree.SubElement(to, qn('p:strVal'), val=val)

    def anim(self, kids, spid, attr, dur, keys):
        a = etree.SubElement(kids, qn('p:anim'), calcmode='lin', valueType='num')
        self._bhvr(a, spid, dur, attr, additive='base')
        tl = etree.SubElement(a, qn('p:tavLst'))
        for tm, v in keys:
            tv = etree.SubElement(tl, qn('p:tav'), tm=str(int(tm * 1000)))
            vv = etree.SubElement(tv, qn('p:val')); etree.SubElement(vv, qn('p:strVal'), val=v)

    def effect(self, kids, spid, dur, filt, transition):
        e = etree.SubElement(kids, qn('p:animEffect'), transition=transition, filter=filt)
        self._bhvr(e, spid, dur)

    def scale(self, kids, spid, dur, pct):
        a = etree.SubElement(kids, qn('p:animScale'))
        self._bhvr(a, spid, dur)
        etree.SubElement(a, qn('p:by'), x=str(pct * 1000), y=str(pct * 1000))

    def par(self, delay, preset, cls, sub=0):
        """One effect node; returns its childTnLst."""
        p_ = etree.Element(qn('p:par'))
        c = etree.SubElement(p_, qn('p:cTn'), id='0', presetID=str(preset), presetClass=cls, presetSubtype=str(sub),
                             fill='hold', grpId='0', nodeType='withEffect')
        sc = etree.SubElement(c, qn('p:stCondLst')); etree.SubElement(sc, qn('p:cond'), delay=str(int(delay)))
        self.effects.append((delay, p_))
        return etree.SubElement(c, qn('p:childTnLst'))

    # effects ------------------------------------------------------------
    def rise(self, spid, delay, dur=600):            # HTML 'rise': fade + 18 px up  (PowerPoint 'Float In')
        k = self.par(delay, 42, 'entr')
        self.set_vis(k, spid, 'visible')
        self.effect(k, spid, dur, 'fade', 'in')
        self.anim(k, spid, 'ppt_x', dur, [(0, '#ppt_x'), (100, '#ppt_x')])
        self.anim(k, spid, 'ppt_y', dur, [(0, '#ppt_y+%.4f' % (18 / 1080)), (100, '#ppt_y')])

    def slide_in_x(self, spid, delay, dur, dx):      # HTML 'an-skew': from the left + fade
        k = self.par(delay, 42, 'entr')
        self.set_vis(k, spid, 'visible')
        self.effect(k, spid, dur, 'fade', 'in')
        self.anim(k, spid, 'ppt_x', dur, [(0, '#ppt_x-%.4f' % dx), (100, '#ppt_x')])
        self.anim(k, spid, 'ppt_y', dur, [(0, '#ppt_y'), (100, '#ppt_y')])

    def ignite(self, spid, delay, dur=900):          # HTML 'an-ignite': 0.65 -> 1.7 -> 0.9 -> 1
        k = self.par(delay, 53, 'entr', 16)
        self.set_vis(k, spid, 'visible')
        for a in ('ppt_w', 'ppt_h'):
            self.anim(k, spid, a, dur, [(0, '#%s*0.65' % a), (45, '#%s*1.7' % a), (70, '#%s*0.9' % a), (100, '#%s' % a)])
        self.effect(k, spid, int(dur * 0.45), 'fade', 'in')

    def wave(self, spid, delay, dur=1600, pct=900):  # HTML 'an-wave': ring grows 9x and fades
        k = self.par(delay, 1, 'entr')
        self.set_vis(k, spid, 'visible')
        k = self.par(delay, 10, 'exit')
        self.scale(k, spid, dur, pct)
        self.effect(k, spid, dur, 'fade', 'out')
        self.set_vis(k, spid, 'hidden', dur - 1)

    def push_x(self, spid, delay, dur, dx):          # visible from the start, moved from dx (slide widths) to place
        k = self.par(0, 42, 'entr')
        self.set_vis(k, spid, 'visible')
        tot = delay + dur
        self.anim(k, spid, 'ppt_x', tot, [(0, '#ppt_x%+.4f' % dx), (100 * delay / tot, '#ppt_x%+.4f' % dx), (100, '#ppt_x')])
        self.anim(k, spid, 'ppt_y', tot, [(0, '#ppt_y'), (100, '#ppt_y')])

    def peek_in(self, spid, delay, dur):              # 'Peek In' from the bottom (clipped to the shape)
        k = self.par(delay, 12, 'entr', 4)
        self.set_vis(k, spid, 'visible')
        self.anim(k, spid, 'ppt_y', dur, [(0, '#ppt_y+#ppt_h'), (100, '#ppt_y')])
        self.effect(k, spid, dur, 'wipe(down)', 'in')

    def peek_out(self, spid, delay, dur):             # 'Peek Out' to the top
        k = self.par(delay, 12, 'exit', 1)
        self.anim(k, spid, 'ppt_y', dur, [(0, '#ppt_y'), (100, '#ppt_y-#ppt_h')])
        self.effect(k, spid, dur, 'wipe(up)', 'out')
        self.set_vis(k, spid, 'hidden', dur - 1)

    def shrink_out(self, spid, delay, dur):           # HTML 'ex-suck': drawn into the dot
        k = self.par(delay, 53, 'exit', 32)
        self.anim(k, spid, 'ppt_w', dur, [(0, '#ppt_w'), (100, '0')])
        self.anim(k, spid, 'ppt_h', dur, [(0, '#ppt_h'), (100, '0')])
        self.effect(k, spid, dur, 'fade', 'out')
        self.set_vis(k, spid, 'hidden', dur - 1)

    def fade_out(self, spid, delay, dur):
        k = self.par(delay, 10, 'exit')
        self.effect(k, spid, dur, 'fade', 'out')
        self.set_vis(k, spid, 'hidden', dur - 1)

    def write(self, slide):
        el = slide._element
        for old in el.findall(qn('p:timing')) + el.findall(qn('p:transition')):
            el.remove(old)
        idx = list(el).index(el.find(qn('p:clrMapOvr'))) + 1 if el.find(qn('p:clrMapOvr')) is not None else 1
        tr = etree.Element(qn('p:transition'), spd='fast'); etree.SubElement(tr, qn('p:fade'))
        el.insert(idx, tr)
        if not self.effects:
            return
        tm = etree.Element(qn('p:timing'))
        tn = etree.SubElement(tm, qn('p:tnLst')); root = etree.SubElement(tn, qn('p:par'))
        c1 = etree.SubElement(root, qn('p:cTn'), id='1', dur='indefinite', restart='never', nodeType='tmRoot')
        k1 = etree.SubElement(c1, qn('p:childTnLst'))
        seq = etree.SubElement(k1, qn('p:seq'), concurrent='1', nextAc='seek')
        c2 = etree.SubElement(seq, qn('p:cTn'), id='2', dur='indefinite', nodeType='mainSeq')
        k2 = etree.SubElement(c2, qn('p:childTnLst'))
        p3 = etree.SubElement(k2, qn('p:par')); c3 = etree.SubElement(p3, qn('p:cTn'), id='0', fill='hold')
        sc = etree.SubElement(c3, qn('p:stCondLst'))
        etree.SubElement(sc, qn('p:cond'), delay='indefinite')
        cd = etree.SubElement(sc, qn('p:cond'), evt='onBegin', delay='0'); etree.SubElement(cd, qn('p:tn'), val='2')
        k3 = etree.SubElement(c3, qn('p:childTnLst'))
        p4 = etree.SubElement(k3, qn('p:par')); c4 = etree.SubElement(p4, qn('p:cTn'), id='0', fill='hold')
        sc4 = etree.SubElement(c4, qn('p:stCondLst')); etree.SubElement(sc4, qn('p:cond'), delay='0')
        k4 = etree.SubElement(c4, qn('p:childTnLst'))
        for i, (_, p_) in enumerate(sorted(self.effects, key=lambda e: e[0])):
            if i == 0:
                p_.find(qn('p:cTn')).set('nodeType', 'afterEffect')
            k4.append(p_)
        for a, b in ((qn('p:prevCondLst'), 'onPrev'), (qn('p:nextCondLst'), 'onNext')):
            lst = etree.SubElement(seq, a); cd = etree.SubElement(lst, qn('p:cond'), evt=b, delay='0')
            t = etree.SubElement(cd, qn('p:tgtEl')); etree.SubElement(t, qn('p:sldTgt'))
        n = 0
        for c in tm.iter(qn('p:cTn')):              # ids in document order, unique
            n += 1; c.set('id', str(n))
        el.insert(idx + 1, tm)


# ---------------------------------------------------------------- pages
def rebuild_divider(s, kind, num, title, cur):
    for sh in list(s.shapes):
        if sh.name in ('Rectangle 2005562350', 'Rectangle 2005562351', 'Rectangle 2005562352'):
            sh._element.getparent().remove(sh._element)
    col = rgb(SECS[cur][2]) if cur is not None else INK
    made = []
    cx = SW / 2
    if kind == 'sec':
        made.append(label(s, 0, 330 * PX, SW, 220 * PX, num, 82.5, col, '!!tpl:sd_num', align=PP_ALIGN.CENTER,
                          anchor=MSO_ANCHOR.BOTTOM))
        y = 560
    else:
        y = 420
    made.append(label(s, 0, y * PX, SW, 140 * PX, title, 45, INK, '!!tpl:sd_title', align=PP_ALIGN.CENTER,
                      anchor=MSO_ANCHOR.TOP))
    made.append(box(s, cx - 90 * PX, (y + 175) * PX, 180 * PX, 12 * PX, '!!tpl:sd_bar', col if cur is not None else BLUE,
                    MSO_SHAPE.ROUNDED_RECTANGLE))
    for sh in s.shapes:                            # 'Questions?' of the last page: centred under the bar
        if sh.name.startswith('!!q'):
            sh.left = int((SW - sh.width) / 2); sh.top = int((y + 230) * PX)
            made.append(sh)
    return made


def clean_frame(s):
    for sh in list(s.shapes):
        if is_frame(sh) or sh.name.startswith('!!tpl') or sh.name.startswith('!!anim'):
            sh._element.getparent().remove(sh._element)


def recolor_02(s):
    for c in s._element.iter(qn('a:srgbClr')):
        if c.get('val', '').upper() == OLD02:
            c.set('val', SECS[1][2])


def set_bg(prs):
    for s in prs.slides:
        bg = s._element.find(qn('p:cSld')).find(qn('p:bg'))
        if bg is not None:
            bg.getparent().remove(bg)
    m = prs.slide_masters[0]
    csld = m._element.find(qn('p:cSld'))
    old = csld.find(qn('p:bg'))
    if old is not None:
        csld.remove(old)
    bg = etree.Element(qn('p:bg')); pr = etree.SubElement(bg, qn('p:bgPr'))
    sf = etree.SubElement(pr, qn('a:solidFill')); etree.SubElement(sf, qn('a:srgbClr'), val='F7F9FC')
    etree.SubElement(pr, qn('a:effectLst'))
    csld.insert(0, bg)
    for sh in list(m.shapes):                      # the old logos of the master
        if sh.shape_type == 13:
            sh._element.getparent().remove(sh._element)


def main(src, dst, dst_pdf=None):
    prs = Presentation(src)
    if any(sh.name.startswith('!!tpl') for s in prs.slides for sh in s.shapes):
        sys.exit('STOP: %s already has the template' % src)
    logos = {k: os.path.join(HERE, '..', 'master', 'owner_1206', 'tpl_logo_%s.png' % k) for k in ('fac', 'ug')}
    for f in logos.values():
        assert os.path.exists(f), f
    slides = list(prs.slides)
    info = []
    cur = None
    for s in slides:                               # section, number, divider of every page (before any change)
        d = divider(s)
        if d and d[0] == 'sec':
            cur = int(d[1]) - 1
        elif d and d[0] == 'end':
            cur = None
        info.append({'sec': cur, 'num': page_num(s), 'div': d})
    info[0]['sec'] = info[1]['sec'] = None        # cover and contents
    groups = {}
    for i, s in enumerate(slides):
        if info[i]['div'] is None and i > 0:
            groups.setdefault(info[i]['num'], []).append(i)
    fits = {k: fit_group([slides[i] for i in v]) for k, v in groups.items()}
    set_bg(prs)
    report = []
    for i, s in enumerate(slides):
        inf = info[i]; n, tot = inf['num']
        prev = info[i - 1] if i else None
        tm = Timing()
        if i > 0 and inf['div'] is None:
            tf = fits[inf['num']]
            if tf:
                apply_fit(s, tf)
                report.append((i + 1, round(tf[0], 3)))
        clean_frame(s)
        if i == 1:
            recolor_02(s)
        if i == 0:                                   # cover: the date box sits in the bottom band -> just above it
            for sh in s.shapes:
                if sh.top > 4.6 * EMU and not sh.name.startswith('!!'):
                    sh.top = int(BOT_Y - sh.height - 0.08 * EMU)
        bands(s, logos)
        first_of_slide = prev is None or prev['num'] != inf['num']
        first_of_sec = inf['sec'] is not None and inf['div'] is None and prev is not None and prev['div'] is not None
        had_label = prev is not None and prev['sec'] is not None and prev['div'] is None
        div_made = []
        if inf['div']:
            kind, num, title = inf['div']
            if kind == 'end':
                title = num; num = ''
            div_made = rebuild_divider(s, kind, num, title, inf['sec'])
        # content rise: first page of each numbered slide (and the divider texts)
        if inf['div']:
            base = 1300 if had_label else 0
            for k, sh in enumerate(div_made):
                tm.rise(sh.shape_id, base + 150 * k, 700)
        elif first_of_slide and i > 0:
            el = [sh for sh in s.shapes if not sh.name.startswith(('!!tpl', '!!anim')) and 'veil' not in sh.name
                  and not full_page(sh)]
            rows = sorted({round(sh.top / (0.35 * EMU)) for sh in el})
            for sh in el:
                tm.rise(sh.shape_id, 140 * min(rows.index(round(sh.top / (0.35 * EMU))), 5))
        # bottom band
        if i == 0:
            band = {}
        elif inf['div'] and had_label:
            # divider after a section: the old label is drawn into its dot, the dots close up (HTML exit01)
            band = section_band(s, None)
            old = section_band(s, prev['sec'], '!!anim:old')
            for k, key in enumerate(('word', 'bar', 'num')):
                tm.shrink_out(old[key].shape_id, 100 + 150 * k, 450)
            for sp in old['rest']:
                sp._element.getparent().remove(sp._element)
            tm.fade_out(old['lit'].shape_id, 600, 600)
            pos = old['pos']
            for k, sp in enumerate(band['rest']):
                if k > prev['sec']:
                    dx = (pos[k] - (148 + 62 * k)) / 1920
                    tm.push_x(sp.shape_id, 900, 900, dx)
        else:
            band = section_band(s, inf['sec'])
            if first_of_sec:
                cur_ = inf['sec']; light = SECS[cur_][3]
                tm.ignite(band['lit'].shape_id, 300)
                for k, dl in enumerate((400, 800)):
                    ring = box(s, (band['pos']['lit'] - 20) * PX, (DOT_CY - 20) * PX, 40 * PX, 40 * PX,
                               '!!anim:wave%d' % k, None, MSO_SHAPE.OVAL, rgb(light), Pt(1.2))
                    tm.wave(ring.shape_id, dl)
                for k, key in enumerate(('num', 'bar', 'word')):
                    tm.slide_in_x(band[key].shape_id, 780 + 120 * k, 700, 80 / 1920)
                pos = band['pos']
                for k, sp in zip(range(cur_ + 1, 4), band['rest']):
                    tm.push_x(sp.shape_id, 760, 900, -(pos[k] - (pos['lit'] + 62 * (k - cur_))) / 1920)
        # page number
        if i > 0 and n is not None:
            pn = prev['num'][0] if prev else None
            roll = page_number(s, n, tot, pn if isinstance(n, int) else None)
            for new, old in roll:
                tm.peek_in(new.shape_id, 300, 550)
                if old is not None:
                    tm.peek_out(old.shape_id, 300, 550)
        tm.write(s)
    prs.save(dst)
    print('pages', len(slides), '; scaled pages:', [r for r in report if r[1] < 1])
    if dst_pdf:
        p2 = Presentation(dst)
        for s in p2.slides:
            for sh in list(s.shapes):
                if sh.name.startswith('!!anim'):
                    sh._element.getparent().remove(sh._element)
        p2.save(dst_pdf)


if __name__ == '__main__':
    main(*sys.argv[1:])
