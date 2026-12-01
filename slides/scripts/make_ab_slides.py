"""Rebuild the data slides with the k103 tables and the two accounting modes A and B side by side
(ab_data.py). Slides 7, 8, 10-15, 17-20 (slide 3: make_slide_acct.py, slide 4: make_slide03.py). Run from anywhere:
    python3 slides/scripts/make_ab_slides.py
Slides 16 and 21 (run ratio): make_ratio_slides.py."""
import itertools
import os
import shutil
import sys

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Patch
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.oxml.ns import qn
from pptx.util import Inches as I, Pt
from lxml import etree

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ab_data as AB  # noqa: E402

SL = os.path.join(AB.SUS, 'slides')
FRAME = os.path.join(SL, 'scripts', 'frame.pptx')
D = AB.table()
B = sorted({d['benchmark'] for d in D})
cands = {b: [d for d in D if d['benchmark'] == b] for b in B}
A_cpu, A_die = D[0]['A_cpu'], D[0]['A_die']
plt.rcParams['savefig.dpi'] = 200
DARK = RGBColor(31, 41, 55); WHITE = RGBColor(255, 255, 255); BLUE = RGBColor(0x1C, 0x4E, 0x9C)
MODE_SHORT = {'A': 'A: CPU on while the FPGA runs', 'B': 'B: CPU power-gated while the FPGA runs'}
ACCT = "DRAM dynamic + static counted on both sides; A adds the CPU's static power while the FPGA runs, B does not"


# ------------------------------------------------------------------ pptx helpers
def fresh(folder, num, side):
    f = os.path.join(SL, folder, 'slide.pptx')
    shutil.copy(FRAME, f)
    p = Presentation(f); s = p.slides[0]
    keep = {'334', '335', '336', '337'}
    for x in list(s.shapes):
        if not (';' in x.name and x.name.split(';')[1] in keep):
            x._element.getparent().remove(x._element)
    for x in s.shapes:
        if x.name.endswith(';335;p17'):
            x.text_frame.paragraphs[0].runs[0].text = num
        if x.name.endswith(';337;p17'):
            x.text_frame.paragraphs[0].runs[0].text = side
    return f, p, s


def text(s, x, y, w, h, lines):
    b = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, I(x), I(y), I(w), I(h))
    etree.SubElement(b._element.spPr, qn('a:effectLst'))
    st = b._element.find(qn('p:style'))
    if st is not None:
        b._element.remove(st)
    b.fill.background(); b.line.fill.background()
    tf = b.text_frame; tf.word_wrap = True; tf.vertical_anchor = MSO_ANCHOR.TOP
    for m in ('margin_left', 'margin_right', 'margin_top', 'margin_bottom'):
        setattr(tf, m, I(0.02))
    for i, (t, sz, bold) in enumerate(lines):
        para = tf.paragraphs[0] if i == 0 else tf.add_paragraph(); para.alignment = PP_ALIGN.LEFT
        r = para.add_run(); r.text = t; r.font.size = Pt(sz); r.font.bold = bold; r.font.name = 'Arial'
        r.font.color.rgb = DARK


def table(s, x, y, w, h, data, title):
    tb = s.shapes.add_textbox(I(x), I(y - 0.5), I(w), I(0.45)).text_frame; tb.word_wrap = True
    r = tb.paragraphs[0].add_run(); r.text = title
    r.font.size = Pt(9); r.font.bold = True; r.font.name = 'Arial'; r.font.color.rgb = DARK
    t = s.shapes.add_table(len(data), len(data[0]), I(x), I(y), I(w), I(h)).table
    for ri, row in enumerate(data):
        for ci, v in enumerate(row):
            c = t.cell(ri, ci); c.text = v
            para = c.text_frame.paragraphs[0]; para.alignment = PP_ALIGN.CENTER
            c.vertical_anchor = MSO_ANCHOR.MIDDLE
            for m in ('margin_left', 'margin_right'):
                setattr(c, m, I(0.03))
            for k_, para in enumerate(c.text_frame.paragraphs):
                para.alignment = PP_ALIGN.CENTER
                for run in para.runs:
                    run.font.size = Pt(8 if ri == 0 else 10); run.font.bold = ri == 0 or ci == 0
                    run.font.name = 'Arial'; run.font.color.rgb = WHITE if ri == 0 else DARK
            run = para.runs[0]; run.font.size = Pt(8 if ri == 0 else 10); run.font.bold = ri == 0 or ci == 0
            run.font.name = 'Arial'; run.font.color.rgb = WHITE if ri == 0 else DARK
            if ri == 0:
                c.fill.solid(); c.fill.fore_color.rgb = BLUE
    return t


def short(n):
    return n.replace('_', '_\n', 1) if len(n) > 9 else n


def picture(s, path, x, y, w):
    s.shapes.add_picture(path, I(x), I(y), width=I(w))


def two_panels(h=3.7):
    fig, axs = plt.subplots(1, 2, figsize=(12, h), sharey=True)
    return fig, axs

def braced_png(pieces, path, fontsize=14, label_size=10):
    """mathtext has no underbrace: draw the pieces one after the other and a curly brace with a label under the
    pieces that have one. pieces = [(tex, label or None)]. Returns where the main line sits (fraction of the image
    height from its top) so the row prefix can be centred on it."""
    from matplotlib.path import Path
    from matplotlib.patches import PathPatch
    DPI = 300
    fig = plt.figure(figsize=(16, 2.0), dpi=DPI)
    r = fig.canvas.get_renderer()
    W, H = fig.bbox.width, fig.bbox.height
    x, y0, gap = 0.0, 0.70 * H, 0.012 * W
    tops, bots, placed = [], [], []
    for tex, lab in pieces:
        tt = fig.text(0, y0 / H, tex, fontsize=fontsize, va='center')
        bb = tt.get_window_extent(r)
        lt = None
        if lab:
            lt = fig.text(0, 0, lab, fontsize=label_size, ha='center', va='top', color='#1f2937')
        slot = max(bb.width, lt.get_window_extent(r).width if lt else 0.0)
        tt.set_x((x + (slot - bb.width) / 2) / W); bb = tt.get_window_extent(r)
        tops.append(bb.y1); bots.append(bb.y0); placed.append((bb, lt))
        x += slot + gap
    yb = min(bb.y0 for bb, lt in placed if lt is not None) - 8       # one baseline for every brace
    h = 0.04 * H
    for bb, lt in placed:
        if lt is None:
            continue
        x0, x1, xm = bb.x0 + 4, bb.x1 - 4, (bb.x0 + bb.x1) / 2
        v = [(x0, yb), (x0, yb - h), (xm - 8, yb - h), (xm, yb - 2 * h), (xm + 8, yb - h), (x1, yb - h), (x1, yb)]
        cd = [Path.MOVETO, Path.CURVE3, Path.CURVE3, Path.CURVE3, Path.CURVE3, Path.CURVE3, Path.CURVE3]
        fig.add_artist(PathPatch(Path([(a / W, b / H) for a, b in v], cd), transform=fig.transFigure, fill=False,
                                 lw=1.1, color='#1f2937'))
        lt.set_position((xm / W, (yb - 2 * h - 6) / H))
        bots.append(lt.get_window_extent(r).y0)
    top, bot = max(tops), min(bots)
    fig.savefig(path, dpi=DPI, transparent=True, bbox_inches='tight', pad_inches=0.02); plt.close(fig)
    return (top - y0 + 0.02 * DPI) / (top - bot + 0.04 * DPI)


FA = r's\,\dfrac{A_{FPGA}}{A_{cpu}}'
ARROW = r'\quad\Longrightarrow\quad '


def derivation(s, folder, rows, y=1.5, xr=1.95, scale=0.6, gap=0.07, tag='', clear=True, label_size=10):
    """Rendered derivation (slides 8, 9, 10): rows = [(prefix, expression)], the prefixes right-aligned on one arrow
    column at xr, every piece at the same scale (same type size). Returns the bottom of the last row."""
    from PIL import Image
    d_ = os.path.join(SL, folder)
    for old_ in os.listdir(d_) if clear else []:
        if old_.startswith('formula'):
            os.remove(os.path.join(d_, old_))
    for i, (pre, ex) in enumerate(rows):
        pcs = []
        for k, tex in enumerate((pre, ex)):
            fpi = os.path.join(d_, 'formula_%s%d_%s.png' % (tag, i + 1, 'ab'[k]))
            if isinstance(tex, list):
                main_at = braced_png(tex, fpi, label_size=label_size)
            else:
                ff = plt.figure(figsize=(12, 1.0)); ff.text(0, .5, tex, fontsize=14, va='center')
                ff.savefig(fpi, dpi=300, transparent=True, bbox_inches='tight', pad_inches=0.02); plt.close(ff)
            w_, h_ = Image.open(fpi).size
            pcs.append((fpi, w_ / 300 * scale, h_ / 300 * scale))
        (fp1, w1, h1), (fp2, w2, h2) = pcs
        hr = max(h1, h2)
        # align the prefix with the main line of a braced expression (its top part), not with its labels
        ty = y + (hr - h1) / 2 if not isinstance(ex, list) else y + (hr - h2) / 2 + main_at * h2 - h1 / 2
        s.shapes.add_picture(fp1, I(xr - w1), I(ty), height=I(h1))
        s.shapes.add_picture(fp2, I(xr + gap), I(y + (hr - h2) / 2), height=I(h2))
        assert xr + gap + w2 < 9.6, ('formula row too wide', folder, i, xr + gap + w2)
        y += hr + 0.08
    return y



# ------------------------------------------------------------------ slide 6: NCF of each benchmark's best design
def slide06():
    folder = '22_one_benchmark'
    fig, axs = two_panels(3.9)
    cols = {0.2: '#9cc3f5', 0.5: '#4a86e8', 0.8: '#1c4e9c'}
    top = 0
    for ax, m in zip(axs, AB.MODES):
        bb = sorted(AB.best(D, m).values(), key=lambda d: d['ncf'][(m, 0.5)])
        x = np.arange(len(bb)); w = 0.26
        for k, a in enumerate(AB.ALPHAS):
            v = [d['ncf'][(m, a)] for d in bb]; top = max(top, max(v))
            ax.bar(x + (k - 1) * w, v, w, color=cols[a], label='α = %.1f' % a)
            for xi, vi in zip(x + (k - 1) * w, v):
                ax.text(xi, vi + 0.03, '%.2f' % vi, ha='center', va='bottom', fontsize=4.6)
        ax.axhline(1, color='#b43030', lw=1.6, ls='--', label='NCF = 1')
        ax.set_xticks(x)
        ax.set_xticklabels(['%s\n%s\ns %.1f %%' % (short(d['name']), d['variant'], d['s'] * 100) for d in bb], fontsize=8.6)
        ax.set_title(MODE_SHORT[m], fontsize=13, weight='bold')
        ax.grid(axis='y', alpha=0.3)
    for ax in axs:
        ax.set_ylim(0, top * 1.18)
        ax.axhspan(0, 1, color='#eaf6ec', zorder=0); ax.axhspan(1, top * 1.18, color='#fbedec', zorder=0)
    axs[0].set_ylabel('NCF (fixed work)', fontsize=11.7)
    axs[0].legend(fontsize=9.8, loc='upper left', ncol=4, framealpha=0.95)
    fig.tight_layout(); png = os.path.join(SL, folder, 'ncf_one_benchmark.png'); fig.savefig(png); plt.close(fig)
    f, p, s = fresh(folder, '7', 'One Benchmark Scenario')
    text(s, 0.8, 0.9, 8.8, 0.55, [("One benchmark on the SoC: is it more sustainable than the CPU alone?", 14, True)])
    picture(s, png, 0.75, 1.62, 8.85)
    p.save(f)
    for m in AB.MODES:
        print('slide 7', m, ['%s %s %.4f' % (d['name'], d['variant'], d['ncf'][(m, 0.5)])
                             for d in sorted(AB.best(D, m).values(), key=lambda d: d['ncf'][(m, 0.5)])])


# ------------------------------------------------------------------ slide 7: s_max of one benchmark (embodied only)
def slide07():
    folder = '23_one_benchmark_smax'
    bb = AB.best(D, 'A')
    assert {b: d['variant'] for b, d in bb.items()} == {b: d['variant'] for b, d in AB.best(D, 'B').items()}
    a = np.linspace(0.05, 0.95, 400)
    lim = (1 - a) / a * A_cpu / A_die * 100
    fig, ax = plt.subplots(figsize=(11.5, 4.3))
    ax.fill_between(a, 0, np.minimum(lim, 100), color='#eaf6ec'); ax.fill_between(a, np.minimum(lim, 100), 100, color='#fbedec')
    ax.plot(a, lim, color='black', lw=2.2, label='limit: s_max = (1 − α)/α × A_cpu / A_FPGA')
    cols = plt.get_cmap('tab10').colors
    for i, d in enumerate(sorted(bb.values(), key=lambda d: d['s'])):
        s = d['s'] * 100; am = A_cpu / (A_cpu + d['s'] * A_die)
        ax.axhline(s, color=cols[i], ls='--', lw=1.3)
        ax.plot([am], [s], 'o', color=cols[i], ms=7, zorder=5,
                label='%s %s: s = %.1f %% (%s), up to α = %.2f' % (d['name'], d['variant'], s, d['s_res'], am))
    ax.set_xlim(0.05, 0.95); ax.set_ylim(0, 60)
    ax.set_xlabel('α (weight of the embodied part)', fontsize=13); ax.set_ylabel('s_max (% of the FPGA chip)', fontsize=13)
    ax.text(0.33, 52, 'not sustainable', color='#a33', fontsize=14.3, weight='bold')
    ax.text(0.12, 3, 'sustainable', color='#1e7b34', fontsize=14.3, weight='bold')
    ax.grid(alpha=0.3); ax.legend(fontsize=9.1, loc='upper left', bbox_to_anchor=(1.01, 1.0), framealpha=0.95)
    fig.tight_layout(); png = os.path.join(SL, folder, 'alpha_smax.png'); fig.savefig(png); plt.close(fig)
    f, p, s = fresh(folder, '8', 'One Benchmark: Largest eFPGA')
    text(s, 0.8, 0.88, 8.8, 0.4, [("How big may the eFPGA be, and how high may α go?  (embodied part only)", 14, True)])
    y = derivation(s, folder, [(r'$\mathrm{NCF} < 1 \quad\Longrightarrow$',
                                r'$\alpha\left(1 + ' + FA + r'\right) < 1' + ARROW +
                                r's \;<\; \dfrac{1-\alpha}{\alpha}\cdot\dfrac{A_{cpu}}{A_{FPGA}}$')], y=1.35)
    picture(s, png, 0.8, y + 0.02, 8.8)
    p.save(f)


# ------------------------------------------------------------------ slide 9: intermittent f_c
def slide09():
    folder = '26_intermittent'
    fig, axs = two_panels(3.9)
    for ax, m in zip(axs, AB.MODES):
        FC = {}
        for b in B:
            for a in (0.2, 0.5):
                v = [(AB.fc_ideal(d, a, m), d['variant']) for d in cands[b]]
                ok = [x for x in v if x[0] is not None]
                FC[(b, a)] = min(ok) if ok else None
        order = sorted(B, key=lambda b: FC[(b, 0.2)][0] if FC[(b, 0.2)] else 9)
        x = np.arange(len(order)); w = 0.36
        for k, (a, c) in enumerate(((0.2, '#9cc3f5'), (0.5, '#1c4e9c'))):
            for xi, b in zip(x, order):
                v = FC[(b, a)]; xx = xi + (k - 0.5) * w
                if v is None:
                    ax.bar(xx, 100, w, color='none', edgecolor='#b43030', hatch='////', lw=0.8)
                    ax.text(xx, 50, 'never', rotation=90, ha='center', va='center', fontsize=8.5, color='#b43030',
                            weight='bold', bbox=dict(fc='white', ec='none', pad=1))
                else:
                    ax.bar(xx, v[0] * 100, w, color=c)
                    ax.text(xx, v[0] * 100 + 1.5, '%.0f' % (v[0] * 100), ha='center', fontsize=8.1)
        ax.set_xticks(x)
        ax.set_xticklabels(['%s\n%s' % (short(AB.NAME.get(b, b)), FC[(b, 0.2)][1] if FC[(b, 0.2)] else '') for b in order], fontsize=8.3)
        ax.set_title(MODE_SHORT[m], fontsize=13, weight='bold'); ax.set_ylim(0, 105); ax.grid(axis='y', alpha=0.3)
        print('slide 10', m, [(AB.NAME.get(b, b), FC[(b, a)] and (round(FC[(b, a)][0], 3), FC[(b, a)][1])) for a in (0.2, 0.5) for b in order])
    axs[0].set_ylabel(r'$f_c$', fontsize=15.6)
    hs = [Patch(color='#9cc3f5', label='α = 0.2'), Patch(color='#1c4e9c', label='α = 0.5'),
          Patch(facecolor='none', edgecolor='#b43030', hatch='////', label='never (no share is enough)')]
    fig.legend(handles=hs, fontsize=10.4, loc='upper center', ncol=3, frameon=False)
    fig.tight_layout(rect=(0, 0, 1, 0.94)); png = os.path.join(SL, folder, 'fc_new.png'); fig.savefig(png); plt.close(fig)
    # owner 2026-12-01: formulas on their own slide (10), the chart on the next one (11)
    E1 = r'\alpha\left(1 + ' + FA + r'\right) + (1-\alpha)\,\dfrac{f\,E_{SoC} + (1-f)\,E_{CPU}}{E_{CPU}} \;<\; 1'
    E2 = r'\alpha\,' + FA + r' + (1-\alpha)\left[f\,\dfrac{E_{SoC}}{E_{CPU}} + (1-f) - 1\right] \;<\; 0'
    E3 = r'\alpha\,' + FA + r' \;<\; (1-\alpha)\,f\left(1 - \dfrac{E_{SoC}}{E_{CPU}}\right)'
    E4 = r'f \;>\; f_c \;=\; \dfrac{\alpha\,' + FA + r'}{(1-\alpha)\left(1 - \dfrac{E_{SoC}}{E_{CPU}}\right)}'
    ff = '25_intermittent_formulas'
    f, p, s = fresh(ff, '10', 'Intermittent Scenario')
    text(s, 0.8, 0.88, 8.8, 0.4, [("The FPGA runs only part of the work: how large must that part be?", 14, True)])
    text(s, 0.9, 1.45, 8.0, 0.25, [("f = share of the runs done on the FPGA", 11, False)])
    # owner 2026-12-01: version A (labelled steps), the result on the same line as the rearranged inequality
    y0 = 2.0
    y1 = derivation(s, ff, [(r'$\mathrm{NCF} < 1:$', '$' + E1 + '$')], y=y0, xr=2.5, scale=0.72, gap=0.1)
    FCF = r'\dfrac{\alpha\,' + FA + r'}{(1-\alpha)\left(1 - \dfrac{E_{SoC}}{E_{CPU}}\right)}'
    y = derivation(s, ff, [(r'$\Longrightarrow$', [('$' + E3 + ARROW + r'f \;>$', None), ('$' + FCF + '$', '$f_c$')])],
                   y=y1 + 0.25, xr=2.5, scale=0.72, gap=0.1, tag='b', clear=False, label_size=16)
    for yy, hh, lab in ((y0, y1 - y0, 'Start'), (y1 + 0.25, y - y1 - 0.55, 'Rearrange')):
        text(s, 0.95, yy + hh / 2 - 0.16, 1.2, 0.25, [(lab, 10, True)])
        for r in s.shapes[-1].text_frame.paragraphs[0].runs:
            r.font.color.rgb = RGBColor(0x5B, 0x64, 0x72)
    print('slide 10 formula bottom', round(y, 2))
    p.save(f)
    f, p, s = fresh(folder, '11', 'Intermittent Scenario')
    text(s, 0.8, 0.88, 8.8, 0.4, [("Smallest share f_c of the runs on the FPGA (best design of each benchmark)", 14, True)])
    picture(s, png, 0.75, 1.5, 8.85)
    p.save(f)


# ------------------------------------------------------------------ slides 10 / 13: NCF of sets vs k
def slide_sets(scen, folder, num, side, title, sub, rows=None, xlabel='k = number of benchmarks (lowest NCF of all sets with k)'):
    fig, axs = plt.subplots(1, 2, figsize=(10, 4.0), sharey=True)
    top = 0; tab = {}
    for ax, m in zip(axs, AB.MODES):
        R = [r for r in AB.sets(m) if r['scenario'] == scen]
        K = range(1, len(B) + 1)
        for a, c in ((0.2, '#7fb0f0'), (0.5, '#1c4e9c')):
            g = lambda pol, k: min(float(r['NCF_fw']) for r in R if r['policy'] == pol and float(r['alpha']) == a and int(r['k']) == k)
            yo = [g('own', k) for k in K]; yj = [g('min_ncf', k) for k in K]; top = max(top, max(yo))
            ax.plot(list(K), yo, 's--', color=c, lw=1.3, ms=4, label='α = %.1f: each benchmark its own best design' % a)
            ax.plot(list(K), yj, 'o-', color=c, lw=2.1, ms=4.5, label='α = %.1f: designs chosen together' % a)
            for kk, yy in zip(K, yj):
                ax.annotate('%.2f' % yy, (kk, yy), xytext=(0, -10), textcoords='offset points', ha='center', fontsize=8,
                            color='#1f2937', weight='bold')
        for a in AB.ALPHAS:
            for pol in ('own', 'min_ncf'):
                tab[(m, a, pol)] = max((int(r['k']) for r in R if r['policy'] == pol and float(r['alpha']) == a
                                        and float(r['NCF_fw']) < 1), default=0)
        ax.axhline(1, color='#b43030', ls='--', lw=1.4, label='NCF = 1')
        ax.set_xticks(list(K)); ax.set_xlabel(xlabel, fontsize=11.1)
        ax.set_title(MODE_SHORT[m], fontsize=13, weight='bold'); ax.grid(alpha=0.3)
    for ax in axs:
        ax.set_ylim(0, top * 1.1); ax.set_xlim(0.6, len(B) + 0.4)
        ax.axhspan(0, 1, color='#eaf6ec', zorder=0); ax.axhspan(1, top * 1.1, color='#fbedec', zorder=0)
    axs[0].set_ylabel('NCF of the set', fontsize=11.1); axs[0].legend(fontsize=8.2, loc='upper left')
    fig.tight_layout(); png = os.path.join(SL, folder, '%s_new.png' % scen); fig.savefig(png); plt.close(fig)
    if rows:     # owner 2026-12-01: formulas on their own slide before the chart slide
        ffolder, fnum = rows[2], rows[3]
        f, p, s = fresh(ffolder, fnum, side)
        text(s, 0.8, 0.88, 8.8, 0.4, [(title, 14, True)])
        # owner 2026-12-01: version A, a short label in front of every line
        yy = 1.4
        for i, (r, lab) in enumerate(zip(rows[0] + rows[1], ('FPGA share', 'One run', 'SoC energy', 'CPU energy', 'Result'))):
            y2 = derivation(s, ffolder, [r], y=yy, xr=3.15, scale=0.72, gap=0.1, tag='r%d' % i, clear=(i == 0))
            text(s, 0.95, yy + min(y2 - yy, 0.42) / 2 - 0.14, 1.6, 0.25, [(lab, 10, True)])
            for run in s.shapes[-1].text_frame.paragraphs[0].runs:
                run.font.color.rgb = RGBColor(0x5B, 0x64, 0x72)
            yy = y2 + 0.1
        p.save(f)
    f, p, s = fresh(folder, num, side)
    text(s, 0.8, 0.88, 8.8, 0.4, [(title, 14, True)])
    picture(s, png, 0.7, 1.45, 6.85)
    ty = 1.9
    data = [['α', 'A\nown', 'A\njoint', 'B\nown', 'B\njoint']]
    for a in AB.ALPHAS:
        data.append(['%.1f' % a] + [str(tab[(m, a, pol)]) for m in AB.MODES for pol in ('own', 'min_ncf')])
    t = table(s, 7.65, ty, 2.0, 1.4, data, '')
    t.columns[0].width = I(0.4)
    for j in range(1, 5):
        t.columns[j].width = I(0.4)
    text(s, 7.65, ty + 1.5, 2.0, 0.5, [("own = each benchmark its own best design;  joint = designs chosen together for the whole set", 6.5, False)])
    p.save(f)
    print('slide', num, tab)


# ------------------------------------------------------------------ slides 11 / 14: smallest s_set per k (embodied only)
def pareto(ds):
    key = lambda d: [d['u'][k] - d['i'][k] for k in AB.RES] + [d['i'][k] for k in AB.RES]
    K_ = [key(d) for d in ds]
    return [d for d, kd in zip(ds, K_) if not any(all(x <= y for x, y in zip(ko, kd)) and ko != kd for ko in K_)]


def s_co(m):
    return max(sum(c['u'][k] - c['i'][k] for c in m) + max(c['i'][k] for c in m) for k in AB.RES)


def min_co(X, PC):
    if len(X) <= 3:
        return min(((s_co(list(c)), list(c)) for c in itertools.product(*[PC[b] for b in X])), key=lambda z: z[0])
    best = None
    for m in ([min(PC[b], key=lambda d: d['s']) for b in X], [min(PC[b], key=lambda d: sum(d['u'].values())) for b in X]):
        m = list(m); cur = s_co(m); imp = True
        while imp:
            imp = False
            for j, l in itertools.combinations_with_replacement(range(len(X)), 2):
                for d in PC[X[j]]:
                    for e in (PC[X[l]] if l != j else [None]):
                        t = list(m); t[j] = d
                        if e is not None:
                            t[l] = e
                        v = s_co(t)
                        if v < cur - 1e-12:
                            m, cur, imp = t, v, True
        if best is None or cur < best[0]:
            best = (cur, m)
    return best


def exact_co(k, PC):
    """Exact smallest co-resident s_set over all sets of k benchmarks and all design choices (branch and bound;
    the bound adds the k - c smallest (u - i) per resource of the benchmarks still free and the smallest interface)."""
    V = {b: [tuple(d['u'][r] - d['i'][r] for r in AB.RES) + tuple(d['i'][r] for r in AB.RES) for d in PC[b]] for b in B}
    mu = {b: [min(v[j] for v in V[b]) for j in range(4)] for b in B}
    mi = {b: [min(v[4 + j] for v in V[b]) for j in range(4)] for b in B}
    best = [min(min_co(X, PC)[0] for X in itertools.combinations(B, k)) + 1e-9]   # start bound: local search

    def lb(i, c, S, I):
        need, rest = k - c, B[i:]
        if need == 0:
            return max(S[j] + I[j] for j in range(4))
        if len(rest) < need:
            return 9e9
        return max(S[j] + sum(sorted(mu[b][j] for b in rest)[:need]) + max(I[j], min(mi[b][j] for b in rest)) for j in range(4))

    def dfs(i, c, S, I):
        if lb(i, c, S, I) >= best[0]:
            return
        if c == k:
            best[0] = max(S[j] + I[j] for j in range(4)); return
        for v in V[B[i]]:
            dfs(i + 1, c + 1, [S[j] + v[j] for j in range(4)], [max(I[j], v[4 + j]) for j in range(4)])
        dfs(i + 1, c, S, I)
    dfs(0, 0, [0.0] * 4, [0.0] * 4)
    return best[0]


def slides_smax():
    PC = {b: pareto(cands[b]) for b in B}
    res = {}
    for k in range(1, len(B) + 1):
        co = (exact_co(k, PC),)
        rp = min(((max(min(d['s'] for d in cands[b]) for b in X), X) for X in itertools.combinations(B, k)), key=lambda z: z[0])
        res[k] = dict(co=co[0], rp=rp[0])
        print('s_set k=%d co %.2f %% rp %.2f %%' % (k, co[0] * 100, rp[0] * 100))
    a = np.linspace(0.05, 0.95, 400)
    lim = (1 - a) / a * A_cpu / A_die * 100
    cmap = plt.get_cmap('viridis')
    for key, folder, num, side, title in (('co', '30_coresident_smax', '15', 'Co-Resident: Largest eFPGA',
                                           'Co-resident: how many benchmarks can share the FPGA?'),
                                          ('rp', '35_reprogram_smax', '20', 'Reprogramming: Largest eFPGA',
                                           'Reprogrammed: how many benchmarks can take turns on the FPGA?')):
        fig, ax = plt.subplots(figsize=(11.5, 4.2))
        ax.fill_between(a, 0, np.minimum(lim, 200), color='#eaf6ec'); ax.fill_between(a, np.minimum(lim, 200), 200, color='#fbedec')
        ax.plot(a, lim, color='black', lw=2.2, label='limit: s_max = (1 − α)/α × A_cpu / A_FPGA')
        top = max(res[k][key] for k in res) * 100 * 1.12
        for k in res:
            s = res[k][key] * 100; am = A_cpu / (A_cpu + s / 100 * A_die); c = cmap((k - 1) / 8)
            ax.axhline(s, color=c, ls='--', lw=1.1)
            ax.plot([am], [s], 'o', color=c, ms=6.5, zorder=5, label='k = %d: s_set = %.1f %%, up to α = %.2f%s'
                    % (k, s, am, '  (does not fit: > 100 %)' if s > 100 else ''))
        if top > 100:
            ax.axhline(100, color='#555', lw=1.2, ls=':')
        ax.set_xlim(0.05, 0.95); ax.set_ylim(0, max(top, 30))
        ax.set_xlabel('α (weight of the embodied part)', fontsize=12.3); ax.set_ylabel('smallest s_set (% of the FPGA chip)', fontsize=12.3)
        ax.text(0.72, max(top, 30) * 0.4, 'not sustainable', color='#a33', fontsize=13, weight='bold')
        ax.text(0.07, max(top, 30) * 0.03, 'sustainable', color='#1e7b34', fontsize=13, weight='bold')
        ax.grid(alpha=0.3); ax.legend(fontsize=8.6, loc='upper left', bbox_to_anchor=(1.01, 1.0), framealpha=0.95)
        fig.tight_layout(); png = os.path.join(SL, folder, 'smax_%s.png' % key); fig.savefig(png); plt.close(fig)
        f, p, s = fresh(folder, num, side)
        text(s, 0.8, 0.88, 8.8, 0.4, [(title, 14, True)])
        sdef = (r'$\max_{\mathrm{LUT,\,FF,\,BRAM,\,DSP}} \left[\;\mathrm{Resources\ of\ All\ Designs} \;+\; \mathrm{One\ Interface}\;\right]$'
                if key == 'co' else r'$\max_{b\,\in\,\mathrm{Set}}\; s_b \quad \mathrm{(the\ FPGA\ Must\ Hold\ the\ Largest\ Design)}$')
        LIM = (r'\mathrm{NCF} < 1 \;\Longrightarrow\; \alpha\left(1 + s_{set}\,\dfrac{A_{FPGA}}{A_{cpu}}\right) < 1'
               r'\;\Longrightarrow\; s_{set} \;<\; \dfrac{1-\alpha}{\alpha}\cdot\dfrac{A_{cpu}}{A_{FPGA}}')
        if True:   # owner 2026-12-01: definition and limit on one line (slides 23 and 28)
            y = derivation(s, folder, [(r'$s_{set} \;=$', sdef[:-1] + r'\qquad ' + LIM + '$')], y=1.4, xr=1.25, scale=0.57, gap=0.06)
        else:
            y = derivation(s, folder, [(r'$s_{set} \;=$', sdef), (r'$\mathrm{NCF} < 1 \quad\Longrightarrow$',
                                        r'$\alpha\left(1 + s_{set}\,\dfrac{A_{FPGA}}{A_{cpu}}\right) < 1' + ARROW +
                                        r's_{set} \;<\; \dfrac{1-\alpha}{\alpha}\cdot\dfrac{A_{cpu}}{A_{FPGA}}$')], y=1.35)
        w = min(8.8, (5.15 - y - 0.02) * 11.5 / 4.2)   # chart aspect 11.5 : 4.2 (legend beside the plot), bottom at the logo line
        picture(s, png, 5.2 - w / 2, y + 0.02, w)
        p.save(f)


# ------------------------------------------------------------------ slides 11 / 15: NCF bars of the best set of each size k
ABBR = {'aes': 'aes', 'gemm': 'gemm', 'gemm_blocked': 'gemmB', 'knn': 'knn', 'nw': 'nw', 'spmv_ellpack': 'spmv',
        'stencil2d': 'st2d', 'stencil3d': 'st3d', 'viterbi': 'vit'}


def slide_set_bars(scen, folder, num, side, title, sub):
    """As slide 6, but one bar group per set size k: the lowest NCF over all sets of k benchmarks (designs chosen
    together for the set, sets_full_<mode>.csv policy min_ncf), at alpha 0.2 / 0.5 / 0.8; under each group the set that
    is lowest at alpha 0.5 (k <= 4)."""
    fig, axs = two_panels(4.1)
    cols = {0.2: '#9cc3f5', 0.5: '#4a86e8', 0.8: '#1c4e9c'}
    K = list(range(1, len(B) + 1)); top = 0; lab = {}
    for ax, m in zip(axs, AB.MODES):
        R = [r for r in AB.sets(m) if r['scenario'] == scen and r['policy'] == 'min_ncf']
        x = np.arange(len(K)); w = 0.26
        for j, a in enumerate(AB.ALPHAS):
            best = [min((r for r in R if abs(float(r['alpha']) - a) < 1e-9 and int(r['k']) == k), key=lambda r: float(r['NCF_fw']))
                    for k in K]
            v = [float(r['NCF_fw']) for r in best]; top = max(top, max(v))
            ax.bar(x + (j - 1) * w, v, w, color=cols[a], label='α = %.1f' % a)
            for xi, vi in zip(x + (j - 1) * w, v):
                ax.text(xi, vi + 0.05, '%.2f' % vi, ha='center', va='bottom', fontsize=4.6)
            if a == 0.5:
                lab[m] = [[ABBR.get(b, b) for b in r['subset'].split()] for r in best]
        ax.axhline(1, color='#b43030', lw=1.6, ls='--', label='NCF = 1')
        ax.set_title(MODE_SHORT[m], fontsize=13, weight='bold'); ax.grid(axis='y', alpha=0.3)
        ax.set_xticks(x)
        ax.set_xticklabels(['k=%d\n%s' % (k, '\n'.join(l) if k <= 4 else '') for k, l in zip(K, lab[m])], fontsize=8.2)
    for ax in axs:
        ax.set_ylim(0, top * 1.15)
        ax.axhspan(0, 1, color='#eaf6ec', zorder=0); ax.axhspan(1, top * 1.15, color='#fbedec', zorder=0)
    axs[0].set_ylabel('NCF of the set', fontsize=11.7)
    axs[0].legend(fontsize=9.8, loc='upper left', ncol=4, framealpha=0.95)
    fig.tight_layout(); png = os.path.join(SL, folder, '%s_ncf_bars.png' % scen); fig.savefig(png); plt.close(fig)
    f, p, s = fresh(folder, num, side)
    text(s, 0.8, 0.9, 8.8, 0.62, [(title, 14, True)] + [(l, 7.2, False) for l in sub])
    picture(s, png, 0.75, 1.62, 8.85)
    p.save(f)
    for m in AB.MODES:
        print('slide', num, m, lab[m][:4])

if __name__ == '__main__':
    slide06(); slide07(); slide09()
    slide_sets('coresident', '28_coresident', '13', 'Co-Resident Scenario',
               'Several benchmarks stay on the FPGA together (one runs at a time)',
               [], rows=([
                   (r'$s_{set} \;=$', r'$\max_{\mathrm{LUT,\,FF,\,BRAM,\,DSP}} \left[\;\mathrm{Resources\ of\ All\ Designs} \;+\; \mathrm{One\ Interface}\;\right]$'),
                   (r'$E_{run,b} \;=$', [(r'$E_b$', 'Energy of Benchmark b, End to End'), (r'$-$', None),
                                         (r'$s_b\,P_{FPGA,static,b}\,T_b$', 'Own eFPGA Static (removed)')]),
                   (r'$E_{SoC} \;=$', [(r'$\sum_{b\,\in\,\mathrm{Set}} E_{run,b}$', 'Energy of All Runs'), (r'$+$', None),
                                       (r'$s_{set}\,\max_{b\,\in\,\mathrm{Set}} P_{FPGA,static,b}$', 'Shared eFPGA Static Power'), (r'$\cdot$', None),
                                       (r'$\sum_{b\,\in\,\mathrm{Set}} T_b$', 'Total Time')]),
                   ], [
                   (r'$E_{CPU} \;=$', r'$\sum_{b\,\in\,\mathrm{Set}} E_{CPU,b}$'),
                   (r'$\mathrm{NCF} \;=$', r'$\alpha\left(1 + s_{set}\,\dfrac{A_{FPGA}}{A_{cpu}}\right) + (1-\alpha)\,'
                                        r'\dfrac{E_{SoC}}{E_{CPU}}$')], '27_coresident_formulas', '12'),
               xlabel='number of benchmarks')
    slide_sets('reprogram', '33_reprogramming', '18', 'Reprogramming Scenario',
               'One benchmark at a time, the FPGA is reprogrammed between them',
               [], rows=([
                   (r'$s_{set} \;=$', r'$\max_{b\,\in\,\mathrm{Set}}\; s_b \quad \mathrm{(the\ FPGA\ Must\ Hold\ the\ Largest\ Design)}$'),
                   (r'$E_{run,b} \;=$', [(r'$E_b$', 'Energy of Benchmark b, End to End'), (r'$-$', None),
                                         (r'$s_b\,P_{FPGA,static,b}\,T_b$', 'Own eFPGA Static (removed)')]),
                   (r'$E_{SoC} \;=$', [(r'$\sum_{b\,\in\,\mathrm{Set}} E_{run,b}$', 'Energy of All Runs'), (r'$+$', None),
                                       (r'$\sum_{b\,\in\,\mathrm{Set}} s_{set}\,P_{FPGA,static,b}\,T_b$', 'eFPGA Static of Each Run')]),
                   ], [
                   (r'$E_{CPU} \;=$', r'$\sum_{b\,\in\,\mathrm{Set}} E_{CPU,b}$'),
                   (r'$\mathrm{NCF} \;=$', r'$\alpha\left(1 + s_{set}\,\dfrac{A_{FPGA}}{A_{cpu}}\right) + (1-\alpha)\,'
                                        r'\dfrac{E_{SoC}}{E_{CPU}}$')], '32_reprogram_formulas', '17'),
               xlabel='number of benchmarks')
    slide_set_bars('coresident', '29_coresident_ncf', '14', 'Co-Resident: NCF per Set Size',
                   'Co-resident: the most sustainable set of each size', [])
    slide_set_bars('reprogram', '34_reprogram_ncf', '19', 'Reprogramming: NCF per Set Size',
                   'Reprogrammed: the most sustainable set of each size', [])
    slides_smax()
