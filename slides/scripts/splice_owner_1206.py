"""The owner's improved slides of 2026-12-06 into the deck (run after splice_owner_1205.py, in place on all_slides.pptx):
  python3 slides/scripts/splice_owner_1206.py

The owner's files (master/owner_1206/, 13.33 x 7.5 in) replace these deck pages (10 x 5.625 in, every shape scaled by 0.75):
  Benchmarks (2 pages)      -> benchmarks_changed.pptx slides 1, 2   (knn panel = the fixed-point kernel of the tables)
  Top code (1 page)         -> top_code.pptx slides 1, 2, 3
  Pragmas (1 page)          -> pragmas.pptx slides 1..6
  FPGA Area (2 pages)       -> fpga_area.pptx slide 1
  GIT Repository (1 page)   -> git_repository.pptx slides 1..4 (tree = the real layout: simulation/1..5, paper/, slides/)
  References (1 page)       -> references.pptx slides 1, 2 (+ [9] CPU configuration file, [10] AMBA AXI specification)
Every citation is [n] of the References slides; page numbers NN/TT recomputed over the whole deck.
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
OWN = os.path.join(SL, 'master', 'owner_1206')
DECK = os.path.join(SL, 'all_slides.pptx')
deck = Presentation(DECK)
assert len(deck.slides) == 89, len(deck.slides)
F = 0.75
R_EMBED = qn('r:embed'), qn('r:link'), qn('r:id')


def txt(s):
    return ' | '.join(sh.text_frame.text for sh in s.shapes if sh.has_text_frame)


def expect(i, words):
    t = txt(deck.slides[i - 1])
    assert all(w in t for w in words), (i, words, t[:200])


expect(27, ['What we changed in the MachSuite']); expect(28, ['Benchmark changes'])
expect(30, ['Top code']); expect(31, ['Pragmas'])
expect(44, ['FPGA Area']); expect(45, ['FPGA Area'])
expect(83, ['GIT Repository']); expect(85, ['References'])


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


own = {n: Presentation(os.path.join(OWN, n + '.pptx')).slides for n in
       ('benchmarks_changed', 'top_code', 'pragmas', 'fpga_area', 'git_repository', 'references')}
NUMRE = re.compile(r'^\d+\s*/\s*\d+$')
num_tpl = [sh for sh in own['top_code'][0].shapes if sh.has_text_frame and NUMRE.match(sh.text_frame.text.strip())][0]

plan = []
old = list(deck.slides)
for i in range(1, 90):
    if i == 27:
        plan += [('new', own['benchmarks_changed'][0], 'BC1'), ('new', own['benchmarks_changed'][1], 'BC2')]
    elif i in (28, 45):
        pass
    elif i == 30:
        plan += [('new', own['top_code'][k], 'TC%d' % k) for k in range(3)]
    elif i == 31:
        plan += [('new', own['pragmas'][k], 'PR%d' % k) for k in range(6)]
    elif i == 44:
        plan.append(('new', own['fpga_area'][0], 'FA'))
    elif i == 83:
        plan += [('new', own['git_repository'][k], 'GIT%d' % k) for k in range(4)]
    elif i == 85:
        plan += [('new', own['references'][k], 'REF%d' % k) for k in range(2)]
    else:
        plan.append(('deck', old[i - 1]))

for k, p in enumerate(plan):
    if p[0] == 'new':
        src = p[1]
        has_num = any(sh.has_text_frame and NUMRE.match(sh.text_frame.text.strip()) for sh in src.shapes)
        extra = [] if has_num else [(own['top_code'][0], num_tpl._element)]
        plan[k] = ('made', copy_slide(src, extra), p[2])

# ---------- content: the facts of the current tables and repository ----------
for p in plan:
    if p[0] != 'made':
        continue
    s, key = p[1], p[2]
    if key == 'BC1':
        replace(s, 'Number type + 4 lines', 'Fixed point')
    if key == 'BC2':
        replace(s, 'Number type + 4 lines', 'Fixed point')
        replace(s, '+ #define lj1 1', '+ #define lj1 (3<<25)')
        replace(s, '+ #define lj2 2', '+ #define lj2 (2<<26)')
        replace(s, '- r2inv = 1.0/r2;', '- r2inv = 1.0/(...);')
        replace(s, '+ if (r2 == 0) continue;', '+ if (den == 0) continue;')
        replace(s, '+ r2inv = 1/r2;', '+ r2inv = (1<<62)/den;')
        replace(s, 'Integer type', 'Fixed point: int32_t, 64-bit inside, Q18 / Q26.', False)
        replace(s, 'Constants rounded', 'Constants exact: lj1 = 1.5 and lj2 = 2.0 as fixed-point integers.', False)
        replace(s, 'Zero distance skipped', 'Zero distance skipped: it would divide by zero (in MachSuite too).', False)
        replace(s, 'Integer division', '1.0/x becomes (1<<62)/x; products shifted back: >> Q.', False)
    if key in ('TC1', 'TC2'):
        for sh in s.shapes:
            if not sh.has_text_frame:
                continue
            t0 = sh.text_frame.text.strip()
            t1 = (t0.replace('Arm DSU-110 TRM,', 'Arm DSU-110 TRM [8],').replace('Vitis HLS, UG1399', 'Vitis HLS UG1399 [5]')
                    .replace('AMBA AXI spec, A2.6', 'AMBA AXI spec [10], A2.6'))
            if t1 != t0:
                set_text(sh, t1)
    if key == 'FA':
        replace(s, 'AMD UG475 v1.20', 'AMD UG475 [7], v1.20 (March 13, 2024)', False)
    if key == 'GIT1':
        rows = ['├─ README.md ← start', '├─ simulation/', '│  ├─ 1_benchmarks/', '│  ├─ 2_cpu_alone/', '│  ├─ 3_fpga/',
                '│  ├─ 4_soc/', '│  └─ 5_sustainability/', '└─ paper/  ·  slides/']
        olds = ['├─ README.md ← start', '├─ 1_benchmarks/', '├─ 2_cpu_alone/', '├─ 3_fpga/', '├─ 4_soc/',
                '├─ 5_sustainability/', '├─ 6_paper/', '└─ 7_slides/']
        for o, n in zip(olds, rows):
            replace(s, o, n)
        replace(s, '6_paper/ 7_slides/', 'paper/  slides/')
        replace(s, 'The paper and this deck', 'The paper and this deck, made from the folders in simulation/', False)
    if key == 'GIT3':
        replace(s, 'Every folder has the same four parts', 'What a folder holds')
        for o, n in (('4_soc/', '5_sustainability/'), ('├─ README.md', '├─ README.md'), ('├─ data/', '├─ data/'),
                     ('├─ scripts/', '├─ figures/'), ('└─ figures/', '└─ multi_workload/')):
            replace(s, o, n)
    if key == 'REF1':
        # six entries: [5]..[8] of the owner + [9] CPU configuration file, [10] AMBA AXI; rows 0.8 x closer so all fit
        def entry(nm):
            n = by_text(s, nm)
            lo, hi = n.top - Emu(int(140000 * F)), n.top + Emu(int(600000 * F))
            return n, [x for x in s.shapes if lo <= x.top < hi and x.shape_type != 13
                       and not (x.has_text_frame and NUMRE.match(x.text_frame.text.strip()))]
        ents = [entry(nm) for nm in ('[5]', '[6]', '[7]', '[8]')]
        top5 = ents[0][0].top
        step = int((ents[1][0].top - top5) * 0.80)
        for k, (n, members) in enumerate(ents):
            dy = top5 + k * step - n.top
            for x in members:
                x.top = x.top + dy
        n8, members8 = entry('[8]')
        refs = [('[9]', 'Sniper configuration file of the CPU, cortex-a510-FSC.cfg',
                 'Cortex-A510 at 2 GHz, 28 nm · Sus_eFPGA repository, simulation/2_cpu_alone/scripts/config/'),
                ('[10]', 'AMBA AXI Protocol Specification', 'Arm Ltd. · IHI 0022, Issue L')]
        for k, (nm, title, det) in enumerate(refs, 1):
            for x in members8:
                el = copy.deepcopy(x._element); s.shapes._spTree.append(el)
                y = s.shapes[-1]; y.top = x.top + k * step
                if y.has_text_frame:
                    t = y.text_frame.text.strip()
                    if t == '[8]':
                        set_text(y, nm)
                    elif t.startswith('Arm DynamIQ'):
                        set_text(y, title)
                    elif t.startswith('Arm Ltd.'):
                        set_text(y, det)

# ---------- order, delete, page numbers ----------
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

NUM = re.compile(r'^\d\d/\d\d$')
keys = []
for p in plan:
    if p[0] == 'made':
        keys.append(p[2])
    else:
        nums = [sh.text_frame.text for sh in p[1].shapes if sh.has_text_frame and NUM.match(sh.text_frame.text.strip())]
        keys.append('k' + nums[0][:2] if nums else None)
order = []
for k in keys:
    if k and k not in order:
        order.append(k)
TT = len(order)
for p, k in zip(plan, keys):
    if not k:
        continue
    for sh in p[1].shapes:
        if sh.has_text_frame and NUMRE.match(sh.text_frame.text.strip()):
            set_text(sh, '%02d/%02d' % (order.index(k) + 1, TT))
deck.save(DECK)
print('pages %d, numbered slides %d -> %s' % (len(deck.slides), TT, DECK))
