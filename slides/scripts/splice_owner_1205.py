"""The owner's improved slides of 2026-12-05 into the deck (run after rework_1202.py):
  python3 slides/scripts/make_slides_1205.py      (the two new slides: FPGA power, reading the CSV files)
  python3 slides/scripts/splice_owner_1205.py     all_slides.pptx (from rework_1202.py) -> all_slides.pptx

The owner's files (master/owner_1205/, 13.33 x 7.5 in) hold the current version and the improved one(s) side by side;
the improved ones replace the deck pages (10 x 5.625 in, every shape scaled by 0.75):
  SoC model (8 build pages)         -> soc_model.pptx slide 2
  Latency model                     -> latency_model.pptx slides 2, 3 (two numbered slides)
  Output check (11 build pages)     -> output_check.pptx slide 2 (owner: strong colours)
  SoC A and SoC B                   -> soc_a_b.pptx slides 2, 3, 4 (table; chart; chart + messages = build of the chart)
  Benchmarks (table)                -> benchmarks.pptx slide 2 (owner: chart only); knn row = the fixed-point kernel
  Reprogramming / Co-resident formulas (5 build pages each) -> formulas_reprogram_coresident.pptx slides 2..10 even /
                                       12..20 even; the Morph transition of each replaced page is kept
  Co-resident chart + table (last build page) -> coresident_table.pptx slide 2; chart picture and numbers from the data
Also (owner 22:09 / 22:11): new slides 'FPGA power' (after FPGA Area) and 'Reading the CSV files' (after GIT
Repository); slide 4 says sustainability has two parts; slide 5: the A / alpha legend also on the large scenario pages;
every citation is [n] of the References slide ([9] = the CPU configuration file, added). Page numbers NN/TT recomputed.
"""
import copy
import csv
import io
import os
import re
import sys

from lxml import etree
from pptx import Presentation
from pptx.oxml.ns import qn
from pptx.util import Emu

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import ab_data as AB  # noqa: E402

SL = os.path.join(AB.SUS, 'slides')
OWN = os.path.join(SL, 'master', 'owner_1205')
DECK = os.path.join(SL, 'all_slides.pptx')
deck = Presentation(DECK)
assert len(deck.slides) == 101, len(deck.slides)
F = 0.75                                   # 13.33 in -> 10 in
R_EMBED = qn('r:embed'), qn('r:link'), qn('r:id')
P14 = 'http://schemas.microsoft.com/office/powerpoint/2010/main'


def txt(s):
    return ' | '.join(sh.text_frame.text for sh in s.shapes if sh.has_text_frame)


def expect(i, words):
    t = txt(deck.slides[i - 1])
    assert all(w in t for w in words), (i, words, t[:200])


# the pages that are replaced (fresh deck of rework_1202.py)
for i in range(23, 31):
    expect(i, ['SoC model'])
expect(32, ['Latency of one 64-byte transaction'])
for i in range(49, 60):
    expect(i, ['Output check'])
expect(62, ['Two ways to count the SoC'])
expect(65, ['MachSuite benchmarks we tried'])
for i in range(74, 79):
    expect(i, ['Reprogramming Scenario'])
for i in range(85, 90):
    expect(i, ['Co-Resident Scenario'])
expect(94, ['Several benchmarks stay on the FPGA together'])
expect(96, ['GIT Repository'])
expect(97, ['References'])


def scale_el(el):
    """scale positions, sizes, fonts, line widths and table geometry of a copied shape by F"""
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


def copy_slide(src):
    """append a copy of the owner's slide 'src' (scaled) to the deck; returns the new slide"""
    layout = deck.slides[22].slide_layout
    new = deck.slides.add_slide(layout)
    for sh in list(new.shapes):
        sh._element.getparent().remove(sh._element)
    bg = src._element.cSld.find(qn('p:bg'))
    if bg is not None:
        new._element.cSld.insert(0, copy.deepcopy(bg))
    for sh in src.shapes:
        el = copy.deepcopy(sh._element)
        scale_el(el)
        for node in el.iter():
            for a in R_EMBED:
                rid = node.get(a)
                if rid and rid in src.part.rels:
                    rel = src.part.rels[rid]
                    if 'image' in rel.reltype:
                        _, nr = new.part.get_or_add_image_part(io.BytesIO(rel.target_part.blob))
                        node.set(a, nr)
                    elif rel.is_external:
                        node.set(a, new.part.relate_to(rel.target_ref, rel.reltype, is_external=True))
        new.shapes._spTree.append(el)
    return new


def transition_of(slide):
    """the transition element (Morph sits inside mc:AlternateContent) of a deck page, or None"""
    for child in slide._element:
        if etree.QName(child).localname in ('transition', 'AlternateContent') and 'transition' in etree.tostring(child).decode():
            return child
    return None


def set_transition(slide, tr):
    if tr is None:
        return
    el = slide._element
    for child in list(el):
        if etree.QName(child).localname in ('transition', 'AlternateContent'):
            el.remove(child)
    timing = el.find(qn('p:timing'))
    if timing is not None:
        timing.addprevious(copy.deepcopy(tr))
    else:
        ext = el.find(qn('p:extLst'))
        if ext is not None:
            ext.addprevious(copy.deepcopy(tr))
        else:
            el.append(copy.deepcopy(tr))


def shape(s, name):
    return [x for x in s.shapes if x.name == name][0]


def set_text(sh, t):
    runs = [r for p in sh.text_frame.paragraphs for r in p.runs]
    runs[0].text = t
    for r in runs[1:]:
        r.text = ''


own = {n: Presentation(os.path.join(OWN, n + '.pptx')).slides for n in
       ('soc_model', 'latency_model', 'output_check', 'soc_a_b', 'benchmarks', 'formulas_reprogram_coresident',
        'coresident_table', 'new_slides')}

# ---------- data for the owner's slides ----------
best = {}
for r in csv.DictReader(open(os.path.join(AB.SD, 'data', 'single_design_ncf.csv'))):
    if float(r['alpha']) == 0.5 and r['faster_than_cpu_e2e'] == 'yes' and (
            r['benchmark'] not in best or float(r['NCF_fw_A']) < float(best[r['benchmark']]['NCF_fw_A'])):
        best[r['benchmark']] = r
NAME = {'gemm': 'gemm_ncubed', 'knn': 'md_knn'}
speed = sorted(((NAME.get(b, b), float(r['T_cpu_e2e_us']) / float(r['T_soc_e2e_us'])) for b, r in best.items()),
               key=lambda x: -x[1])
co_tab = {}
for a in ('0.2', '0.5', '0.8'):
    vals = []
    for m in AB.MODES:
        R = [r for r in AB.sets(m) if r['scenario'] == 'coresident' and r['alpha'].startswith(a) and float(r['NCF_fw']) < 1]
        for pol in ('own', 'min_ncf'):
            vals.append(max([int(r['k']) for r in R if r['policy'] == pol], default=0))
    co_tab[a] = vals
print('benchmarks', [(b, round(v, 2)) for b, v in speed])
print('co-resident largest sustainable set', co_tab)

# ---------- build the list of pages: (slide object, numbering key, transition source page or None) ----------
plan = []          # in final order
old = list(deck.slides)


def keep(i):
    plan.append(('deck', old[i - 1]))


def add(src, key, tr_from=None):
    plan.append(('new', src, key, tr_from))


for i in range(1, 102):
    if i == 23:
        add(own['soc_model'][1], 'k09')
    elif 24 <= i <= 30:
        pass
    elif i == 32:
        add(own['latency_model'][1], 'L1'); add(own['latency_model'][2], 'L2')
    elif i == 49:
        add(own['output_check'][1], 'k18')
    elif 50 <= i <= 59:
        pass
    elif i == 62:
        add(own['new_slides'][0], 'PW')
        add(own['soc_a_b'][1], 'AB1'); add(own['soc_a_b'][2], 'AB2'); add(own['soc_a_b'][3], 'AB2')
    elif i == 65:
        add(own['benchmarks'][1], 'k23')
    elif 74 <= i <= 78:
        add(own['formulas_reprogram_coresident'][2 * (i - 74) + 1], 'k29', i)
    elif 85 <= i <= 89:
        add(own['formulas_reprogram_coresident'][10 + 2 * (i - 85) + 1], 'k33', i)
    elif i == 94:
        add(own['coresident_table'][1], 'k35')
    elif i == 96:
        keep(96); add(own['new_slides'][1], 'CSV')
    else:
        keep(i)

# copy the new slides (appended at the end of the deck for now)
made = []
for p in plan:
    if p[0] == 'new':
        s = copy_slide(p[1])
        if p[3]:
            set_transition(s, transition_of(old[p[3] - 1]))
        made.append(s)
        p_new = ('made', s, p[2])
        plan[plan.index(p)] = p_new

# ---------- data and wording edits on the copied owner slides ----------
for p in plan:
    if p[0] != 'made':
        continue
    s, key = p[1], p[2]
    t = txt(s)
    if key == 'k23':                       # benchmarks chart: order and values from the data
        row_y = sorted({shape(s, n).top for n in [x.name for x in s.shapes if x.has_text_frame and x.text_frame.text in
                                                    dict(speed)]})
        x1 = [x for x in s.shapes if x.has_text_frame and x.text_frame.text == '1×'][0]
        axis = x1.left + x1.width // 2                      # x of 1x
        two = [x for x in s.shapes if x.has_text_frame and x.text_frame.text == '2×'][-1]
        octave = two.left + two.width // 2 - axis            # width of one factor of 2
        labels = {x.text_frame.text: x for x in s.shapes if x.has_text_frame and x.text_frame.text in dict(speed)}
        import math
        for k, (b, v) in enumerate(speed):
            lab = labels[b]
            bar = [x for x in s.shapes if not x.has_text_frame or not x.text_frame.text.strip()
                   if abs(x.top - lab.top - Emu(int(0.042 * 914400 * F))) < Emu(20000) and x.left >= axis - Emu(20000)
                   and x.height < Emu(int(0.2 * 914400))][0]
            val = [x for x in s.shapes if x.has_text_frame and re.fullmatch(r'\d\.\d\d×', x.text_frame.text)
                   and abs(x.top - lab.top) < Emu(60000)][0]
            dy = row_y[k] - lab.top
            for sh in (lab, bar, val):
                sh.top = sh.top + dy
            bar.width = int(octave * math.log2(v))
            val.left = bar.left + bar.width + Emu(int(0.083 * 914400 * F))
            set_text(val, '%.2f×' % v)
        vs = [v for _, v in speed]
        set_text([x for x in s.shapes if x.has_text_frame and re.fullmatch(r'1\.\d\d× to \d\.\d\d×', x.text_frame.text)][0],
                 '%.2f× to %.2f×' % (min(vs), max(vs)))
        med = sorted(vs)[len(vs) // 2]
        set_text([x for x in s.shapes if x.has_text_frame and x.text_frame.text.startswith('median 1.')][0], 'median %.2f×' % med)
    if key == 'k35':                       # co-resident: chart picture of the deck page + numbers of the data
        pic_deck = max((x for x in old[93].shapes if x.shape_type == 13), key=lambda x: x.width * x.height)
        pic = max((x for x in s.shapes if x.shape_type == 13), key=lambda x: x.width * x.height)
        _, nr = s.part.get_or_add_image_part(io.BytesIO(pic_deck.image.blob))
        pic._element.blipFill.find(qn('a:blip')).set(qn('r:embed'), nr)
        cells = {}
        for x in s.shapes:
            if x.has_text_frame and x.text_frame.text in ('0.2', '0.5', '0.8') and x.left < Emu(int(10 * 914400 * F)):
                cells[x.text_frame.text] = sorted((y for y in s.shapes if y.has_text_frame and abs(y.top - x.top) < Emu(80000)
                                                   and y.left > x.left and re.fullmatch(r'\d', y.text_frame.text)),
                                                  key=lambda y: y.left)
        for a, vals in co_tab.items():
            assert len(cells[a]) == 4, (a, [c.text_frame.text for c in cells[a]])
            for c, v in zip(cells[a], vals):
                set_text(c, str(v))
        # the 'best' mark: on the largest value of row 0.2 (the last column holding it)
        top = max(co_tab['0.2'])
        badge = [x for x in s.shapes if x.has_text_frame and x.text_frame.text == 'best'][0]
        hi = [x for x in s.shapes if x.has_text_frame and abs(x.left - badge.left) < Emu(200000)
              and re.fullmatch(r'\d', x.text_frame.text) and x.top < badge.top][0]
        if co_tab['0.2'][3] != top:
            raise SystemExit('STOP: the best value of the co-resident table moved; place the mark by hand')

# ---------- citations: one numbering, the References slide ----------
# References [1]..[8] of the deck; [9] (new) = the CPU configuration file
REF9 = ('[9]  Sniper configuration file of the CPU, cortex-a510-FSC.cfg (Cortex-A510 at 2 GHz, 28 nm), '
        'Sus_eFPGA repository, simulation/2_cpu_alone/scripts/config/.')
LOCAL = {1: 5, 2: 6, 3: 9, 4: 3, 5: 4}     # the SoC-model / one-run source list: Vitis, Vivado, config, Sniper, McPAT


def remap(t):
    def one(m):
        nums = sorted({LOCAL[int(n)] for n in re.findall(r'\d+', m.group(0))})
        return '[' + ', '.join(map(str, nums)) + ']'
    return re.sub(r'\[\d+(?:,\s*\d+)*\]', one, t)




def edit_runs(s, fn):
    for sh in s.shapes:
        if sh.has_text_frame:
            for p in sh.text_frame.paragraphs:
                for r in p.runs:
                    n = fn(r.text, sh)
                    if n != r.text:
                        r.text = n


for p in plan:
    s = p[1]
    t = txt(s)
    if p[0] == 'made' and p[2] == 'k09' or (p[0] == 'deck' and 'One run of a benchmark' in t):
        edit_runs(s, lambda x, sh: remap(x))
    if p[0] == 'made' and p[2] in ('L1', 'L2'):
        edit_runs(s, lambda x, sh: re.sub(r'cortex-a510-FSC\.cfg, line', 'cortex-a510-FSC.cfg [9], line', x))
        edit_runs(s, lambda x, sh: x.replace('(frequency = 2.00, line 105)', '(frequency = 2.00, [9] line 105)'))
    if p[0] == 'deck' and 'Top module' in t:
        edit_runs(s, lambda x, sh: x.replace('(Vitis HLS UG1399)', '[5]'))
    if p[0] == 'deck' and 'FPGA Area' in t:
        edit_runs(s, lambda x, sh: x.replace('AMD UG475 v1.20 (March 13, 2024), page 280, Figure 4-26',
                                             'AMD UG475 [7], page 280, Figure 4-26'))
    if p[0] == 'deck' and t.count('References') >= 2:
        refs = shape(s, '!!refs')
        para = refs.text_frame.paragraphs[-1]
        newp = copy.deepcopy(para._p)
        para._p.addnext(newp)
        np_ = refs.text_frame.paragraphs[-1]
        assert len(np_.runs) >= 2, [r.text for r in np_.runs]      # '[8]' (coloured) + the text
        np_.runs[0].text = REF9[:5]
        np_.runs[1].text = REF9[5:]
        for r in np_.runs[2:]:
            r._r.getparent().remove(r._r)

# ---------- slide 4: sustainability has two parts; slide 5: legend on the large pages ----------
s4 = old[3]
big = shape(s4, '!!cfp:Google Shape;26;p3#1')
twop = copy.deepcopy(big._element)
s4.shapes._spTree.append(twop)
two = s4.shapes[-1]
two.name = '!!cfp:two_parts'
two.top = big.top + big.height + Emu(60000); two.height = Emu(int(0.45 * 914400))
tf = two.text_frame
for p in list(tf.paragraphs)[1:]:
    p._p.getparent().remove(p._p)
p0 = tf.paragraphs[0]
r0 = p0.runs[0]
for r in p0.runs[1:]:
    r._r.getparent().remove(r._r)
pieces = [('It has two parts:  ', '475569'), ('Embodied', 'E8743B'), (' (building the device)  +  ', '475569'),
          ('Operational', '0F766E'), (' (using it)', '475569')]
from pptx.dml.color import RGBColor  # noqa: E402
from pptx.util import Pt  # noqa: E402
r0.text = pieces[0][0]
for txt_, col in pieces[1:]:
    nr = copy.deepcopy(r0._r); p0._p.append(nr)
for r, (txt_, col) in zip(p0.runs, pieces):
    r.text = txt_; r.font.size = Pt(16); r.font.bold = txt_ in ('Embodied', 'Operational')
    r.font.color.rgb = RGBColor.from_string(col)

legend = shape(old[11], '!!ncf:Google Shape;55;p4#1')
for i in (9, 11):
    s = old[i - 1]
    card = shape(s, '!!ncf:Google Shape;47;p4#1' if i == 9 else '!!ncf:Google Shape;51;p4#1')
    el = copy.deepcopy(legend._element)
    s.shapes._spTree.append(el)
    lg = s.shapes[-1]
    lg.left = card.left + card.width + Emu(int(0.12 * 914400)); lg.width = Emu(int(9.85 * 914400)) - lg.left
    lg.top = card.top + card.height - Emu(int(1.3 * 914400)); lg.height = Emu(int(1.1 * 914400))

# ---------- order and delete ----------
ids = deck.slides._sldIdLst
by_slide = {id(sl._element): sid for sl, sid in zip(deck.slides, list(ids))}
want = []
for p in plan:
    want.append(by_slide[id(p[1]._element)])
keepset = {id(x) for x in want}
for sid in list(ids):
    if id(sid) not in keepset:
        deck.part.drop_rel(sid.rId)
    ids.remove(sid)
for sid in want:
    ids.append(sid)

# ---------- page numbers NN/TT ----------
NUM = re.compile(r'^\d\d/\d\d$')
keys = []
for p in plan:
    if p[0] == 'made':
        k = p[2]
    else:
        nums = [sh.text_frame.text for sh in p[1].shapes if sh.has_text_frame and NUM.match(sh.text_frame.text.strip())]
        k = 'k' + nums[0][:2] if nums else None
    keys.append(k)
order = []
for k in keys:
    if k and k not in order:
        order.append(k)
TT = len(order)
for p, k in zip(plan, keys):
    if not k:
        continue
    for sh in p[1].shapes:
        if sh.has_text_frame and NUM.match(sh.text_frame.text.strip()):
            set_text(sh, '%02d/%02d' % (order.index(k) + 1, TT))
deck.save(DECK)
print('pages %d, numbered slides %d -> %s' % (len(deck.slides), TT, DECK))
