"""The owner's improved 'Choosing a Design' slide of 2026-12-06 11:42 into the deck (run after splice_owner_1206.py):
  python3 slides/scripts/splice_owner_1206b.py
master/owner_1206/choosing_design.pptx slide 2 (hexagons + list) replaces every 'Choosing a Design' page of the deck
(the 11 build pages of the card version); scaled 13.33 -> 10 in; page numbers NN/TT recomputed.
"""
import copy
import io
import os
import re

from lxml import etree
from pptx import Presentation
from pptx.oxml.ns import qn
from pptx.util import Emu

HERE = os.path.dirname(os.path.abspath(__file__))
SL = os.path.dirname(HERE)
DECK = os.path.join(SL, 'all_slides.pptx')
deck = Presentation(DECK)
F = 0.75
R_EMBED = qn('r:embed'), qn('r:link'), qn('r:id')
NUMRE = re.compile(r'^\d+\s*/\s*\d+$')


def txt(s):
    return ' | '.join(sh.text_frame.text for sh in s.shapes if sh.has_text_frame)


def scale_el(el):
    for node in el.iter():
        tag = etree.QName(node).localname
        if tag in ('off', 'chOff'):
            for a in ('x', 'y'):
                node.set(a, str(int(int(node.get(a)) * F)))
        elif tag in ('ext', 'chExt') and node.get('cx') is not None:
            for a in ('cx', 'cy'):
                node.set(a, str(int(int(node.get(a)) * F)))
        elif tag in ('rPr', 'defRPr', 'endParaRPr') and node.get('sz'):
            node.set('sz', str(max(100, int(round(int(node.get('sz')) * F / 50.0) * 50))))
        elif tag == 'ln' and node.get('w'):
            node.set('w', str(int(int(node.get('w')) * F)))
        elif tag == 'gridCol' and node.get('w'):
            node.set('w', str(int(int(node.get('w')) * F)))
        elif tag == 'tr' and node.get('h'):
            node.set('h', str(int(int(node.get('h')) * F)))
        elif tag in ('bodyPr', 'tcPr'):
            for a in ('lIns', 'rIns', 'tIns', 'bIns', 'marL', 'marR', 'marT', 'marB'):
                if node.get(a):
                    node.set(a, str(int(int(node.get(a)) * F)))
        elif tag == 'spcPts' and node.get('val'):
            node.set('val', str(int(int(node.get('val')) * F)))


def copy_slide(src, extra=()):
    layout = deck.slides[22].slide_layout
    new = deck.slides.add_slide(layout)
    for sh in list(new.shapes):
        sh._element.getparent().remove(sh._element)
    bg = src._element.cSld.find(qn('p:bg'))
    if bg is not None:
        new._element.cSld.insert(0, copy.deepcopy(bg))
    for owner_slide, sh_el in [(src, sh._element) for sh in src.shapes] + list(extra):
        el = copy.deepcopy(sh_el)
        scale_el(el)
        for node in el.iter():
            for a in R_EMBED:
                rid = node.get(a)
                if rid and rid in owner_slide.part.rels:
                    rel = owner_slide.part.rels[rid]
                    if rel.is_external:
                        node.set(a, new.part.relate_to(rel.target_ref, rel.reltype, is_external=True))
                    elif 'image' in rel.reltype:
                        _, nr = new.part.get_or_add_image_part(io.BytesIO(rel.target_part.blob))
                        node.set(a, nr)
        new.shapes._spTree.append(el)
    return new


def set_text(sh, t):
    runs = [r for p in sh.text_frame.paragraphs for r in p.runs]
    runs[0].text = t
    for r in runs[1:]:
        r.text = ''


def by_text(s, t, exact=True):
    m = [x for x in s.shapes if x.has_text_frame and (x.text_frame.text.strip() == t if exact else t in x.text_frame.text)]
    assert len(m) >= 1, (t, txt(s)[:300])
    return m[0]


def replace(s, old, new, exact=True):
    set_text(by_text(s, old, exact), new)



src = Presentation(os.path.join(SL, 'master', 'owner_1206', 'choosing_design.pptx')).slides[1]
assert 'Our rule' in txt(src) and 'VIVADO MISSES' in txt(src)
old = list(deck.slides)
hits = [i for i, s in enumerate(old) if txt(s).lstrip(' |').startswith('Choosing a Design') or ' Choosing a Design ' in txt(s)[:40]]
hits = [i for i, s in enumerate(old) if any(sh.has_text_frame and sh.text_frame.text.strip() == 'Choosing a Design' for sh in s.shapes)]
assert hits == list(range(hits[0], hits[0] + len(hits))) and len(hits) >= 1, hits
print('replacing pages', [h + 1 for h in hits])
new = copy_slide(src)
plan = [('deck', s) for s in old[:hits[0]]] + [('made', new, 'CD')] + [('deck', s) for s in old[hits[-1] + 1:]]
ids = deck.slides._sldIdLst
by_slide = {id(sl._element): sid for sl, sid in zip(deck.slides, list(ids))}
want = [by_slide[id(p[1]._element)] for p in plan]
keepset = {id(x) for x in want}
for sid in list(ids):
    if id(sid) not in keepset:
        deck.part.drop_rel(sid.rId)
    ids.remove(sid)
for sid in want:
    ids.append(sid)
keys = []
for p in plan:
    if p[0] == 'made':
        keys.append(p[2])
    else:
        nums = [sh.text_frame.text.strip() for sh in p[1].shapes if sh.has_text_frame and NUMRE.match(sh.text_frame.text.strip())]
        keys.append('k' + nums[0].split('/')[0].strip() if nums else None)
order = []
for k in keys:
    if k and k not in order:
        order.append(k)
TT = len(order)
for p, k in zip(plan, keys):
    if k:
        for sh in p[1].shapes:
            if sh.has_text_frame and NUMRE.match(sh.text_frame.text.strip()):
                set_text(sh, '%02d/%02d' % (order.index(k) + 1, TT))
deck.save(DECK)
print('pages %d, numbered slides %d -> %s' % (len(deck.slides), TT, DECK))
