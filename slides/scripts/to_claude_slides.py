"""Owner 2026-12-06: the deck as a Claude Slides deck, every shape a native, editable element (text, boxes, lines,
pictures), not a picture of the slide. Reads the deck made by template_1206.py WITHOUT animation shapes
(<out_for_pdf.pptx>) and writes project/slides/pNN.html (one per page) in the template of
Methodology_slides_with_animations.html (bands, section dots, rolling page number; rules in project/deck.css).
Pictures are written to <img dir> as png (cropped as in the deck) and named in <img dir>/pics.json; their asset
urls (after upload) come from <urls json> (sha -> /_blob/<id>); a picture without url stops the run.
  python3 to_claude_slides.py <deck.pptx> <project dir> <img dir> <urls json|-> <deck before template_1206.py>
(page numbers, sections and dividers are read from the deck before the template, which still has them)"""
import colorsys
import hashlib
import html
import io
import json
import math
import os
import re
import sys

from lxml import etree
from PIL import Image
from pptx import Presentation

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tpl_common import divider, page_num, text as stext  # noqa: E402

A = '{http://schemas.openxmlformats.org/drawingml/2006/main}'
P = '{http://schemas.openxmlformats.org/presentationml/2006/main}'
EMU_PX = 9144000 / 1920          # EMU per px
PT_PX = 1920 / 720               # px per pt
FONT = {'Arial': "Arial, sans-serif", 'Inter': "'Inter', Arial, sans-serif",
        'JetBrains Mono': "'JetBrains Mono', 'Courier New', monospace", 'Lato': "'Lato', Arial, sans-serif",
        'Space Grotesk': "'Inter', Arial, sans-serif", 'Georgia': "Georgia, serif",
        'Barlow Semi Condensed': "Arial, sans-serif", 'PT Sans Narrow': "Arial, sans-serif"}
LOGO_FAC = '/_blob/5ef6fc98a18a0f74b6a167e70b7614bf'
LOGO_UG = '/_blob/c9cadff534f13c3aaf5b20cc56b6807b'
SECS = [('01', 'Introduction'), ('02', 'Related Works'), ('03', 'Methodology'), ('04', 'Results')]


def px(v):
    return round(v / EMU_PX, 1)


def esc(t):
    return html.escape(t, quote=False)


# ------------------------------------------------------------------ colours
class Theme:
    def __init__(self, prs):
        th = prs.slide_masters[0].part.part_related_by(
            'http://schemas.openxmlformats.org/officeDocument/2006/relationships/theme')
        x = etree.fromstring(th.blob)
        self.c = {}
        for c in x.find('.//' + A + 'clrScheme'):
            e = c[0]
            self.c[c.tag.split('}')[1]] = e.get('val') or e.get('lastClr')
        cm = prs.slide_masters[0]._element.find(P + 'clrMap').attrib
        for k, v in cm.items():
            self.c.setdefault(k, self.c.get(v))

    def color(self, fill):
        """(hex, alpha 0..1) of an element that holds srgbClr / schemeClr, or None."""
        if fill is None:
            return None
        e = fill.find(A + 'srgbClr')
        if e is None:
            e = fill.find(A + 'schemeClr')
            if e is None:
                return None
            base = self.c.get(e.get('val'), '000000')
        else:
            base = e.get('val')
        r, g, b = (int(base[i:i + 2], 16) / 255 for i in (0, 2, 4))
        a = 1.0
        h, l, s = colorsys.rgb_to_hls(r, g, b)
        for m in e:
            t, v = m.tag.split('}')[1], int(m.get('val', '0')) / 100000
            if t == 'alpha':
                a = v
            elif t == 'lumMod':
                l *= v
            elif t == 'lumOff':
                l += v
            elif t == 'shade':
                l *= v
            elif t == 'tint':
                l = l * v + (1 - v)
        r, g, b = colorsys.hls_to_rgb(h, min(1, max(0, l)), s)
        return ('%02X%02X%02X' % (round(r * 255), round(g * 255), round(b * 255)), a)


def css_color(c):
    if c is None:
        return None
    h, a = c
    if a >= 0.999:
        return '#' + h
    return 'rgba(%d,%d,%d,%.3f)' % (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), a)


# ------------------------------------------------------------------ geometry helpers
def xfrm(el):
    x = el.find('.//' + A + 'xfrm')
    if x is None:
        x = el.find(P + 'xfrm')
    off, ext = x.find(A + 'off'), x.find(A + 'ext')
    return (int(off.get('x')), int(off.get('y')), int(ext.get('cx')), int(ext.get('cy')),
            int(x.get('rot', '0')) / 60000, x.get('flipH') == '1', x.get('flipV') == '1')


def fill_of(spPr, th):
    if spPr is None or spPr.find(A + 'noFill') is not None:
        return None
    sf = spPr.find(A + 'solidFill')
    if sf is not None:
        return th.color(sf)
    gf = spPr.find(A + 'gradFill')
    if gf is not None:
        gs = gf.findall('.//' + A + 'gs')
        return th.color(gs[0]) if gs else None
    return None


def line_of(spPr, th):
    """(css colour, width px, dash) or None."""
    ln = spPr.find(A + 'ln') if spPr is not None else None
    if ln is None or ln.find(A + 'noFill') is not None:
        return None
    c = th.color(ln.find(A + 'solidFill'))
    if c is None:
        return None
    w = max(1.0, int(ln.get('w', '9525')) / EMU_PX)
    d = ln.find(A + 'prstDash')
    dash = d is not None and d.get('val') not in ('solid', None)
    return (css_color(c), round(w, 1), dash, ln)


# ------------------------------------------------------------------ text
def p_html(p, th, box_font, scale=1.0):
    pPr = p.find(A + 'pPr')
    algn = pPr.get('algn', 'l') if pPr is not None else 'l'
    runs = [r for r in p if r.tag in (A + 'r', A + 'br', A + 'fld')]
    first = next((r for r in runs if r.tag != A + 'br' and r.find(A + 'rPr') is not None), None)
    rp0 = first.find(A + 'rPr') if first is not None else p.find(A + 'endParaRPr')
    sz = int(rp0.get('sz', '1800')) if rp0 is not None and rp0.get('sz') else 1800
    lat = rp0.find(A + 'latin') if rp0 is not None else None
    face = lat.get('typeface') if lat is not None else box_font
    fpx = round(sz / 100 * PT_PX * scale, 1)
    st = ['font-size:%gpx' % fpx, 'font-family:%s' % FONT.get(face, "Arial, sans-serif")]
    st.append('text-align:%s' % {'l': 'left', 'ctr': 'center', 'r': 'right', 'just': 'justify'}.get(algn, 'left'))
    lh = 1.17
    if pPr is not None:
        ls = pPr.find(A + 'lnSpc')
        if ls is not None and ls.find(A + 'spcPct') is not None:
            lh = int(ls.find(A + 'spcPct').get('val')) / 100000 * 1.17
        elif ls is not None and ls.find(A + 'spcPts') is not None:
            lh = int(ls.find(A + 'spcPts').get('val')) / 100 * PT_PX / max(fpx, 1)
        for tag, prop in (('spcBef', 'margin-top'), ('spcAft', 'margin-bottom')):
            e = pPr.find(A + tag)
            if e is not None and e.find(A + 'spcPts') is not None:
                v = int(e.find(A + 'spcPts').get('val')) / 100 * PT_PX
                if v:
                    st.append('%s:%gpx' % (prop, round(v, 1)))
    st.append('line-height:%.3f' % lh)
    col = th.color(rp0.find(A + 'solidFill')) if rp0 is not None else None
    if col:
        st.append('color:%s' % css_color(col))
    if rp0 is not None and rp0.get('b') == '1':
        st.append('font-weight:700')
    if rp0 is not None and rp0.get('i') == '1':
        st.append('font-style:italic')
    body = []
    for r in runs:
        if r.tag == A + 'br':
            body.append('<br>')
            continue
        t = r.find(A + 't')
        t = esc(t.text) if t is not None and t.text else ''
        if not t:
            continue
        rp = r.find(A + 'rPr')
        c = th.color(rp.find(A + 'solidFill')) if rp is not None else None
        b = rp is not None and rp.get('b') == '1'
        i = rp is not None and rp.get('i') == '1'
        u = rp is not None and rp.get('u') not in (None, 'none')
        s = t
        if b and not (rp0 is not None and rp0.get('b') == '1'):
            s = '<b>%s</b>' % s
        if not b and rp0 is not None and rp0.get('b') == '1':
            s = '<span style="font-weight:400">%s</span>' % s
        if i and not (rp0 is not None and rp0.get('i') == '1'):
            s = '<i>%s</i>' % s
        if u:
            s = '<u>%s</u>' % s
        if c and c != col:
            s = '<span style="color:%s">%s</span>' % (css_color(c), s)
        body.append(s)
    inner = ''.join(body) or '&#160;'
    return '<p style="%s">%s</p>' % (';'.join(st), inner)


def text_block(sp, th):
    """(list of <p>, padding css, anchor css, nowrap) for a shape's txBody, or None if no text."""
    tb = sp.find('.//' + P + 'txBody')
    if tb is None:
        tb = sp.find('.//' + A + 'txBody')
    if tb is None:
        return None
    paras = tb.findall(A + 'p')
    if not any((t.text or '').strip() for t in tb.iter(A + 't')):
        return None
    bp = tb.find(A + 'bodyPr')
    ins = [int(bp.get(k, d)) / EMU_PX for k, d in (('tIns', 45720), ('rIns', 91440), ('bIns', 45720), ('lIns', 91440))] \
        if bp is not None else [9.6, 19.2, 9.6, 19.2]
    anchor = {'t': 'flex-start', 'ctr': 'center', 'b': 'flex-end'}.get(bp.get('anchor', 't') if bp is not None else 't')
    nowrap = bp is not None and bp.get('wrap') == 'none'
    scale = 1.0
    na = bp.find(A + 'normAutofit') if bp is not None else None
    if na is not None and na.get('fontScale'):
        scale = int(na.get('fontScale')) / 100000
    ps = [p_html(p, th, 'Arial', scale) for p in paras]
    pad = 'padding:%gpx %gpx %gpx %gpx' % tuple(round(v, 1) for v in ins)
    return ps, pad, anchor, nowrap


# ------------------------------------------------------------------ svg (custom geometry and lines)
def arc_points(x, y, wR, hR, st, sw):
    """End point and svg arc of an OOXML arcTo from current point (x, y)."""
    a1, a2 = math.radians(st), math.radians(st + sw)
    cx, cy = x - wR * math.cos(a1), y - hR * math.sin(a1)
    ex, ey = cx + wR * math.cos(a2), cy + hR * math.sin(a2)
    large = 1 if abs(sw) > 180 else 0
    sweep = 1 if sw > 0 else 0
    return ex, ey, 'A%.2f %.2f 0 %d %d %.2f %.2f' % (wR, hR, large, sweep, ex, ey)


def cust_path(cg, W, H):
    out = []
    for path in cg.findall('.//' + A + 'path'):
        pw, ph = int(path.get('w', '0') or 0), int(path.get('h', '0') or 0)
        sx = W / pw if pw else 1 / EMU_PX
        sy = H / ph if ph else 1 / EMU_PX
        d = []
        cx = cy = 0.0
        for c in path:
            t = c.tag.split('}')[1]
            pts = [(int(q.get('x')) * sx, int(q.get('y')) * sy) for q in c.findall(A + 'pt')]
            if t == 'moveTo':
                cx, cy = pts[0]; d.append('M%.2f %.2f' % pts[0])
            elif t == 'lnTo':
                cx, cy = pts[0]; d.append('L%.2f %.2f' % pts[0])
            elif t == 'cubicBezTo':
                cx, cy = pts[2]; d.append('C' + ' '.join('%.2f %.2f' % q for q in pts))
            elif t == 'quadBezTo':
                cx, cy = pts[1]; d.append('Q' + ' '.join('%.2f %.2f' % q for q in pts))
            elif t == 'arcTo':
                ex, ey, s = arc_points(cx, cy, int(c.get('wR')) * sx, int(c.get('hR')) * sy,
                                       int(c.get('stAng')) / 60000, int(c.get('swAng')) / 60000)
                cx, cy = ex, ey; d.append(s)
            elif t == 'close':
                d.append('Z')
        out.append((' '.join(d), path.get('fill') != 'none', path.get('stroke') != 'false'))
    return out


def arrow_head(x1, y1, x2, y2, w, color):
    ang = math.atan2(y2 - y1, x2 - x1)
    L, Wd = max(6, 3.5 * w), max(5, 3 * w)
    p1 = (x2 - L * math.cos(ang) + Wd * math.sin(ang), y2 - L * math.sin(ang) - Wd * math.cos(ang))
    p2 = (x2 - L * math.cos(ang) - Wd * math.sin(ang), y2 - L * math.sin(ang) + Wd * math.cos(ang))
    return '<path d="M%.2f %.2f L%.2f %.2f L%.2f %.2f Z" fill="%s"/>' % (x2, y2, p1[0], p1[1], p2[0], p2[1], color)


def svg_elem(left, top, W, H, body, rot=0, label=''):
    pad = 8
    st = 'position:absolute;left:%gpx;top:%gpx;width:%gpx;height:%gpx' % (
        round(left - pad, 1), round(top - pad, 1), round(W + 2 * pad, 1), round(H + 2 * pad, 1))
    if rot:
        st += ';transform:rotate(%gdeg)' % round(rot, 2)
    return ('<svg aria-label="%s" style="%s" width="%g" height="%g" viewBox="%g %g %g %g" '
            'xmlns="http://www.w3.org/2000/svg">%s</svg>') % (
        esc(label), st, round(W + 2 * pad, 1), round(H + 2 * pad, 1), -pad, -pad, round(W + 2 * pad, 1),
        round(H + 2 * pad, 1), body)


# ------------------------------------------------------------------ one shape
class Conv:
    def __init__(self, prs, imgdir, urls):
        self.th = Theme(prs)
        self.imgdir = imgdir
        self.urls = urls
        self.pics = {}
        self.missing = set()

    def picture(self, sh):
        el = sh._element
        x, y, cx, cy, rot, fh, fv = xfrm(el)
        im = Image.open(io.BytesIO(sh.image.blob))
        sr = el.find('.//' + A + 'srcRect')
        if sr is not None:
            w, h = im.size
            l, t, r, b = (int(sr.get(k, '0')) / 100000 for k in ('l', 't', 'r', 'b'))
            im = im.crop((round(w * l), round(h * t), round(w * (1 - r)), round(h * (1 - b))))
        buf = io.BytesIO(); im.save(buf, 'PNG')
        sha = hashlib.sha1(buf.getvalue()).hexdigest()[:16]
        f = os.path.join(self.imgdir, 'pic_%s.png' % sha)
        if not os.path.exists(f):
            open(f, 'wb').write(buf.getvalue())
        self.pics[sha] = f
        u = self.urls.get(sha)
        if u is None:
            self.missing.add(sha); u = '/_blob/local_' + sha
        st = 'position:absolute;left:%gpx;top:%gpx;width:%gpx;height:%gpx;object-fit:contain' % (
            px(x), px(y), px(cx), px(cy))
        if rot:
            st += ';transform:rotate(%gdeg)' % rot
        alt = el.find('.//' + P + 'cNvPr').get('descr') or ''
        return ['<img src="%s" alt="%s" style="%s">' % (u, esc(alt), st)]

    def line(self, el, x, y, cx, cy, rot, fh, fv, spPr):
        ln = line_of(spPr, self.th)
        if ln is None:
            return []
        col, w, dash, lnel = ln
        W, H = cx / EMU_PX, cy / EMU_PX
        x1, y1, x2, y2 = 0, 0, W, H
        if fh:
            x1, x2 = x2, x1
        if fv:
            y1, y2 = y2, y1
        body = '<line x1="%.2f" y1="%.2f" x2="%.2f" y2="%.2f" stroke="%s" stroke-width="%g"%s/>' % (
            x1, y1, x2, y2, col, w, ' stroke-dasharray="%g %g"' % (3 * w, 2 * w) if dash else '')
        te, he = lnel.find(A + 'tailEnd'), lnel.find(A + 'headEnd')
        if te is not None and te.get('type') not in (None, 'none'):
            body += arrow_head(x1, y1, x2, y2, w, col)
        if he is not None and he.get('type') not in (None, 'none'):
            body += arrow_head(x2, y2, x1, y1, w, col)
        return [svg_elem(x / EMU_PX, y / EMU_PX, W, H, body, rot)]

    def shape(self, sh):
        el = sh._element
        tag = el.tag.split('}')[1]
        if tag == 'pic':
            return self.picture(sh)
        if tag == 'graphicFrame':
            return self.table(sh)
        try:
            x, y, cx, cy, rot, fh, fv = xfrm(el)
        except AttributeError:
            return []
        spPr = el.find(P + 'spPr')
        pg = spPr.find(A + 'prstGeom') if spPr is not None else None
        prst = pg.get('prst') if pg is not None else None
        cg = spPr.find(A + 'custGeom') if spPr is not None else None
        if tag == 'cxnSp' or prst == 'line':
            return self.line(el, x, y, cx, cy, rot, fh, fv, spPr)
        fill = fill_of(spPr, self.th)
        ln = line_of(spPr, self.th)
        tb = text_block(el, self.th)
        out = []
        L, T, W, H = px(x), px(y), px(cx), px(cy)
        if cg is not None:
            body = ''
            for d, f, s in cust_path(cg, cx / EMU_PX, cy / EMU_PX):
                body += '<path d="%s" fill="%s" stroke="%s" stroke-width="%g"%s/>' % (
                    d, css_color(fill) if (f and fill) else 'none', ln[0] if (s and ln) else 'none',
                    ln[1] if ln else 0, ' stroke-dasharray="%g %g"' % (3 * ln[1], 2 * ln[1]) if (ln and ln[2]) else '')
            if fh or fv:
                body = '<g transform="translate(%g %g) scale(%d %d)">%s</g>' % (
                    W if fh else 0, H if fv else 0, -1 if fh else 1, -1 if fv else 1, body)
            out.append(svg_elem(L, T, W, H, body, rot))
            fill = None; ln = None
            if tb is None:
                return out
        st = ['position:absolute', 'left:%gpx' % L, 'top:%gpx' % T, 'width:%gpx' % W, 'height:%gpx' % H,
              'box-sizing:border-box']
        if fill:
            st.append('background:%s' % css_color(fill))
        if ln:
            st.append('border:%gpx %s %s' % (ln[1], 'dashed' if ln[2] else 'solid', ln[0]))
        if prst == 'roundRect' and (fill or ln):
            gd = pg.find('.//' + A + 'gd')
            adj = int(re.sub(r'\D', '', gd.get('fmla'))) / 100000 if gd is not None else 0.16667
            st.append('border-radius:%gpx' % min(256, round(adj * min(W, H), 1)))
        if prst == 'ellipse' and (fill or ln):
            if min(W, H) / 2 <= 256 and abs(W - H) < 1:
                st.append('border-radius:%gpx' % round(W / 2, 1))
            else:
                es = 'position:absolute;left:%gpx;top:%gpx;width:%gpx;height:%gpx;background:%s' % (
                    L, T, W, H, css_color(fill) if fill else 'transparent')
                if ln:
                    es += ';border:%gpx solid %s' % (ln[1], ln[0])
                out.append('<x-shape kind="ellipse" style="%s"></x-shape>' % es)
                st = [s for s in st if not s.startswith(('background', 'border'))]
                if tb is None:
                    return out
        # no shadows on any shape (owner 2026-12-06 12:33)
        if rot:
            st.append('transform:rotate(%gdeg)' % rot)
        if tb is None:
            if not (fill or ln):
                return out
            out.append('<div style="%s"></div>' % ';'.join(st))
            return out
        ps, pad, anchor, nowrap = tb
        st += [pad, 'display:flex', 'flex-direction:column', 'justify-content:%s' % anchor]
        if nowrap:
            ps = [p.replace('<p style="', '<p style="white-space:nowrap;', 1) for p in ps]
        out.append('<div style="%s">%s</div>' % (';'.join(st), ''.join(ps)))
        return out

    def table(self, sh):
        el = sh._element
        x, y, cx, cy, rot, fh, fv = xfrm(el)
        tbl = el.find('.//' + A + 'tbl')
        cols = [int(g.get('w')) for g in tbl.find(A + 'tblGrid')]
        out = []
        ty = y
        for tr in tbl.findall(A + 'tr'):
            h = int(tr.get('h'))
            tx = x
            for k, tc in enumerate(tr.findall(A + 'tc')):
                w = cols[k] if k < len(cols) else 0
                pr = tc.find(A + 'tcPr')
                f = fill_of(pr, self.th) if pr is not None else None
                st = ['position:absolute', 'left:%gpx' % px(tx), 'top:%gpx' % px(ty), 'width:%gpx' % px(w),
                      'height:%gpx' % px(h), 'box-sizing:border-box', 'border-bottom:1px solid #D5E0F2',
                      'padding:4px 10px', 'display:flex', 'flex-direction:column', 'justify-content:center']
                if f:
                    st.append('background:%s' % css_color(f))
                ps = [p_html(p, self.th, 'Arial') for p in tc.find(A + 'txBody').findall(A + 'p')]
                out.append('<div style="%s">%s</div>' % (';'.join(st), ''.join(ps)))
                tx += w
            ty += h
        return out


# ------------------------------------------------------------------ page frame (same markup as the template)
CELL = '<div class="cell"><div class="dt"></div></div>'


def nav(sec, first):
    """Dots + label of the HTML footer (.big-dots); first = the section's first page (HTML anw)."""
    if sec is None:
        return '<div class="nav">%s</div>' % (CELL * 4)
    n, w = SECS[sec - 1]
    k = 'k%d' % sec
    rings = ('<div class="rp r1 %s"></div><div class="rp r2 %s"></div><div class="rp r3"></div>' % (k, k)) if first else ''
    rest = '<div class="rest %s">%s</div>' % (k, CELL * (4 - sec)) if sec < 4 else ''
    return ('<div class="nav">%s<div class="cell lit">%s<div class="dt on %s"></div></div><div class="lab">'
            '<p class="num %s">%s</p><div class="bar"></div><p class="word">%s</p></div>%s</div>') % (
        CELL * (sec - 1), rings, k, k, n, w, rest)


def nav_exit(prev):
    """Divider after section prev (HTML exit01): its label is drawn into the dot, the later dots close up."""
    n, w = SECS[prev - 1]
    k = 'k%d' % prev
    rest = '<div class="rest xs%d">%s</div>' % (prev, CELL * (4 - prev)) if prev < 4 else ''
    return ('<div class="nav">%s<div class="cell lit"><div class="rp xr %s"></div><div class="rp xr2"></div>'
            '<div class="dt on xd %s"></div></div><div class="lab xl"><p class="num %s">%s</p><div class="bar"></div>'
            '<p class="word">%s</p></div>%s</div>') % (CELL * (prev - 1), k, k, k, n, w, rest)


def pgnum(n, prev, tot):
    """Page number as 65 px digit cells (HTML pv11); only a changed digit rolls."""
    if n is None:
        return ''
    ds, ps = str(n), str(prev) if prev is not None else ''
    cells = []
    for i, ch in enumerate(ds):
        j = i - (len(ds) - len(ps))          # aligned from the right
        old = ps[j] if 0 <= j < len(ps) else None
        if ps and old != ch:
            cells.append('<div class="dg">%s<p class="d nw">%s</p></div>' % (
                '<p class="d old">%s</p>' % old if old is not None else '', ch))
        else:
            cells.append('<div class="dg"><p class="d">%s</p></div>' % ch)
    t = '<p class="tot">/ %d</p>' % tot if tot else ''
    return '<div class="pgn">%s</div>%s' % (''.join(cells), t)


def divider_html(sid, d, cur, prev, num, pnum, tot):
    kind, nn, title = d
    had = prev is not None and prev['sec'] is not None and prev['div'] is None
    navh = nav_exit(prev['sec']) if had else nav(None, False)
    if kind == 'sec':
        body = '<p class="sdn k%d">%s</p>\n<p class="sdt">%s</p>\n<div class="sdb k%d"></div>' % (cur, nn, esc(title), cur)
    else:
        body = '<p class="sdt">%s</p>\n<div class="sdb"></div>' % esc(nn)
        if nn == 'Thank you':
            body += '\n<p class="sdq">Questions?</p>'
    return '<section id="%s" class="dv%s" data-transition="fade">\n%s\n<div class="bot">%s%s</div>\n%s\n</section>\n' % (
        sid, ' ex' if had else '', TOP, navh, pgnum(num, pnum, tot if isinstance(num, int) else 0), body)


TOP = ('<div class="top"><img class="lf" src="%s" alt="Faculty of Engineering and Architecture">'
       '<img class="lu" src="%s" alt="Ghent University"></div>') % (LOGO_FAC, LOGO_UG)


def main(deck, proj, imgdir, urls_json=None, info_deck=None):
    prs = Presentation(deck)
    urls = json.load(open(urls_json)) if urls_json and urls_json != '-' else {}
    os.makedirs(imgdir, exist_ok=True)
    cv = Conv(prs, imgdir, urls)
    slides = list(prs.slides)
    info = []
    cur = None
    for s in (Presentation(info_deck).slides if info_deck else slides):
        d = divider(s)
        if d and d[0] == 'sec':
            cur = int(d[1])
        elif d and d[0] == 'end':
            cur = None
        info.append({'sec': cur, 'num': page_num(s)[0], 'div': d})
    info[0]['sec'] = info[1]['sec'] = None
    tot = max(i['num'] for i in info if isinstance(i['num'], int))
    report = []
    for k, s in enumerate(slides):
        inf = info[k]; prev = info[k - 1] if k else None
        sid = 'p%02d' % (k + 1)
        if inf['div']:
            open(os.path.join(proj, 'slides', sid + '.html'), 'w').write(divider_html(
                sid, inf['div'], inf['sec'], prev, inf['num'], prev['num'] if prev else None, tot))
            continue
        first_sec = inf['sec'] is not None and prev is not None and prev['div'] is not None
        first_num = prev is None or prev['num'] != inf['num']
        elems = []
        for sh in s.shapes:
            if sh.name.startswith(('!!tpl', '!!anim')):
                continue
            if k == 0 and sh.top > 4.4 * 914400:
                continue                               # cover: the date is written in the bottom band
            elems.extend(cv.shape(sh))
        if first_num:                                  # content rises by rows (HTML 'rise')
            tops = []
            for e in elems:
                m = re.search(r'top:(-?[\d.]+)px', e)
                tops.append(float(m.group(1)) if m else 0)
            rows = sorted({round(t / 64) for t in tops})
            out = []
            for e, t in zip(elems, tops):
                if 'rotate(' in e:
                    out.append(e); continue
                r = min(5, rows.index(round(t / 64)))
                e = re.sub(r'^<(div|img|svg|x-shape)', r'<\1 class="rz rz%d"' % r, e, count=1)
                out.append(e)
            elems = out
        hosts = ''.join('<div class="host">%s</div>' % ''.join(elems[i:i + 24]) for i in range(0, len(elems), 24))
        if k == 0:
            bot = '<div class="bot"><p class="date">Dec 2026</p>%s</div>' % pgnum(1, None, tot)
        else:
            bot = '<div class="bot">%s%s</div>' % (
                nav(inf['sec'], first_sec), pgnum(inf['num'], prev['num'] if prev else None,
                                                   tot if isinstance(inf['num'], int) else 0))
        cls = ' class="first"' if first_sec else ''
        h = '<section id="%s"%s data-transition="fade">\n%s\n%s\n%s\n</section>\n' % (sid, cls, TOP, hosts, bot)
        open(os.path.join(proj, 'slides', sid + '.html'), 'w').write(h)
        n_el = len(re.findall(r'<(div|p|img|svg|x-shape|span|b|i|u|br)\b', h))
        report.append((sid, len(elems), n_el, len(h)))
    json.dump(cv.pics, open(os.path.join(imgdir, 'pics.json'), 'w'), indent=0)
    for r in report:
        if r[2] > 190 or r[3] > 60000:
            print('BIG', r)
    print('pages', len(report), 'pictures', len(cv.pics), 'missing urls', len(cv.missing))


if __name__ == '__main__':
    main(*sys.argv[1:])
