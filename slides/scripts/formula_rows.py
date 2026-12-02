"""Pictures for the formula slides of the Reprogramming and Co-Resident scenarios (owner 2026-12-02 21:26 .. 23:20):
- master/formulas/row<scenario><i>.png (+ .json): the five formula rows rendered with LaTeX (pdflatex + sansmath), the
  symbols that come back in the NCF row in one colour each (s_set orange, E_SoC blue, E_CPU teal), max and s_set framed;
  .json = main line (math axis) from the top as a fraction of the height, used to centre the row name on it.
- master/formulas/ncf_stacked_<scenario>.png: 'NCF per set size' with each bar split into the embodied part (lower,
  patterned) and the operational part (upper), same sets as the deck (sets_full_A/B.csv, policy min_ncf); the two parts
  are checked to add up to the published NCF.
rework_1202.py only places these files (no LaTeX needed there). Run again after the Sus tables change:
    python3 slides/scripts/formula_rows.py"""
import json, os, re, subprocess, sys
import numpy as np
from PIL import Image
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ab_data as AB          # noqa: E402
import make_ab_slides as MS   # noqa: E402
D = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'master', 'formulas'))
PRE = r'''\documentclass[border=3pt]{standalone}
\usepackage{amsmath,mathtools,xcolor,sansmath}
\definecolor{cS}{HTML}{D9661F}\definecolor{cE}{HTML}{4A86E8}\definecolor{cC}{HTML}{1E8C7E}\definecolor{dk}{HTML}{1F2937}
\newcommand\sset{{\color{cS}s_{set}}}
\newcommand\fr[2]{{\setlength\fboxsep{2pt}\setlength\fboxrule{1pt}\fcolorbox{#1}{white}{$\displaystyle #2$}}}
\newcommand\lab[1]{\text{\sffamily #1}}
\newsavebox\B
\begin{document}\sansmath\color{dk}%
'''
W = r'\makebox[3.9em][r]{$%s$}\;'
SUM = r'\sum_{b\,\in\,\mathrm{Set}}'
COMMON_ROWS = {
    1: (r'E_{run,b} \;=', r'\underbrace{\qquad\quad E_b\qquad\quad}_{\lab{Energy of Benchmark b, End to End}} \quad-\quad '
                          r'\underbrace{\;s_b\,P_{FPGA,static,b}\,T_b\;}_{\lab{Own eFPGA Static (removed)}}'),
    3: (r'{\color{cC}E_{CPU}} \;=', SUM + r' E_{CPU,b}'),
    4: (r'\mathrm{NCF} \;=', r'\alpha\left(1 + \sset\,\dfrac{A_{FPGA}}{A_{cpu}}\right) + (1-\alpha)\,\dfrac{\color{cE}E_{SoC}}{\color{cC}E_{CPU}}')}
ROWS = {
    'reprogram': {0: (r'\sset \;=', r'\fr{cS}{\max_{b\,\in\,\mathrm{Set}}}\; s_b \qquad \lab{(the FPGA Must Hold the Largest Design)}'),
                  2: (r'{\color{cE}E_{SoC}} \;=', r'\underbrace{' + SUM + r' E_{run,b}}_{\lab{Energy of All Runs}} \;+\; '
                                                  r'\underbrace{' + SUM + r' \fr{cS}{\sset}\,P_{FPGA,static,b}\,T_b}_{\lab{eFPGA Static of Each Run}}')},
    'coresident': {0: (r'\sset \;=', r'\fr{cS}{\max_{\mathrm{LUT,\,FF,\,BRAM,\,DSP}}} \left[\;\lab{Resources of All Designs} \;+\; \lab{One Interface}\;\right]'),
                   2: (r'{\color{cE}E_{SoC}} \;=', r'\underbrace{' + SUM + r' E_{run,b}}_{\lab{Energy of All Runs}} \;+\; '
                                                   r'\underbrace{\fr{cS}{\sset}\,\max_{b\,\in\,\mathrm{Set}} P_{FPGA,static,b}}_{\lab{Shared eFPGA Static Power}}'
                                                   r'\,\cdot\,\underbrace{' + SUM + r' T_b}_{\lab{Total Time}}')}}


def render(i, pre, ex, prefix_box=True):
    body = r'\sbox\B{$\displaystyle %s %s$}\typeout{BOX ht=\the\ht\B;dp=\the\dp\B;}\usebox\B' % ((W % pre) if prefix_box else pre, ex)
    tex = os.path.join(D, 'row%s.tex' % i)
    open(tex, 'w').write(PRE + body + r'\end{document}')
    subprocess.run(['pdflatex', '-interaction=nonstopmode', '-halt-on-error', 'row%s.tex' % i], cwd=D, check=True,
                   stdout=subprocess.DEVNULL)
    log = open(os.path.join(D, 'row%s.log' % i)).read()
    ht, dp = (float(x) for x in re.search(r'BOX ht=([\d.]+)pt;dp=([\d.]+)pt;', log).groups())
    subprocess.run(['pdftoppm', '-r', '600', '-png', '-singlefile', 'row%s.pdf' % i, 'row%s' % i], cwd=D, check=True)
    png = os.path.join(D, 'row%s.png' % i)
    im = Image.open(png).convert('RGB')     # un-blend from white: alpha = ink coverage, colour = the ink's own colour
    import numpy as np
    a = np.asarray(im).astype(float) / 255.0
    al = 1.0 - a.min(axis=2)
    col = 1.0 - (1.0 - a) / np.maximum(al, 1e-6)[..., None]
    out = np.dstack([np.clip(col, 0, 1) * 255, np.clip(al, 0, 1) * 255]).astype('uint8')
    im = Image.fromarray(out, 'RGBA')
    im.save(png)
    tot = ht + dp + 6.0                                   # border 3pt above and below
    axis = 2.5                                            # math axis above the baseline (pt, 10pt sans)
    json.dump({'baseline': (3.0 + ht) / tot, 'axis': (3.0 + ht - axis) / tot, 'pt_h': tot}, open(os.path.join(D, 'row%s.json' % i), 'w'))



def stacked(scen):
    K = MS.A_die / MS.A_cpu
    fig, axs = plt.subplots(1, 2, figsize=(12, 4.1), sharey=True)
    cols = {0.2: '#9cc3f5', 0.5: '#4a86e8', 0.8: '#1c4e9c'}
    matplotlib.rcParams['hatch.linewidth'] = 0.8
    Ks = list(range(1, len(MS.B) + 1)); top = 0; lab = {}
    for ax, m in zip(axs, AB.MODES):
        R = [r for r in AB.sets(m) if r['scenario'] == scen and r['policy'] == 'min_ncf']
        x = np.arange(len(Ks)); w = 0.26
        for j, a in enumerate(AB.ALPHAS):
            best = [min((r for r in R if abs(float(r['alpha']) - a) < 1e-9 and int(r['k']) == k), key=lambda r: float(r['NCF_fw'])) for k in Ks]
            ncf = np.array([float(r['NCF_fw']) for r in best])
            emb = np.array([a * (1 + float(r['s_set']) * K) for r in best])
            opr = np.array([(1 - a) * float(r['E_soc_e2e_total_uJ']) / float(r['E_cpu_e2e_total_uJ']) for r in best])
            assert np.allclose(emb + opr, ncf, atol=2e-5), (scen, m, a, (emb + opr - ncf).max())
            top = max(top, ncf.max())
            xs = x + (j - 1) * w
            ax.bar(xs, emb, w, color=cols[a], hatch='///', edgecolor='white', lw=0)          # embodied: patterned
            ax.bar(xs, opr, w, bottom=emb, color=cols[a], lw=0)                              # operational: plain
            ax.bar(xs, emb, w, fill=False, edgecolor='#1f2937', lw=0.6)                     # a frame round each part
            ax.bar(xs, opr, w, bottom=emb, fill=False, edgecolor='#1f2937', lw=0.6)
            for xi, vi in zip(xs, ncf):
                ax.text(xi, vi + 0.03, '%.2f' % vi, ha='center', va='bottom', fontsize=5.6)
            if a == 0.5:
                lab[m] = [[MS.ABBR.get(b, b) for b in r['subset'].split()] for r in best]
        ax.axhline(1, color='#b43030', lw=1.6, ls='--')
        ax.set_title(MS.MODE_SHORT[m], fontsize=13, weight='bold'); ax.grid(axis='y', alpha=0.3)
        ax.set_xticks(x)
        ax.set_xticklabels(['k=%d\n%s' % (k, '\n'.join(l) if k <= 4 else '') for k, l in zip(Ks, lab[m])], fontsize=8.2)
    for ax in axs:
        ax.set_ylim(0, top * 1.3)
        ax.axhspan(0, 1, color='#eaf6ec', zorder=0); ax.axhspan(1, top * 1.3, color='#fbedec', zorder=0)
    axs[0].set_ylabel('NCF of the set', fontsize=11.7)
    from matplotlib.patches import Patch
    from matplotlib.lines import Line2D
    from matplotlib.legend_handler import HandlerTuple
    hs = [Patch(color=cols[a]) for a in AB.ALPHAS] + [
        (Patch(facecolor='#6b7785', hatch='///', edgecolor='white', lw=0), Patch(fill=False, edgecolor='#1f2937', lw=0.6)),
        Patch(facecolor='#6b7785', edgecolor='#1f2937', lw=0.6), Line2D([], [], color='#b43030', ls='--', lw=1.6)]
    ls = ['α = %.1f' % a for a in AB.ALPHAS] + ['embodied', 'operational', 'NCF = 1']
    o_ = [0, 3, 1, 4, 2, 5]           # filled by column: row 1 = the three alphas, row 2 = the two parts + NCF = 1
    axs[0].legend([hs[i] for i in o_], [ls[i] for i in o_], handler_map={tuple: HandlerTuple(ndivide=1)}, fontsize=8.6,
                  loc='upper left', ncol=3, framealpha=0.95)
    fig.tight_layout(); fig.savefig(os.path.join(D, 'ncf_stacked_%s.png' % scen), metadata={'Software': None}); plt.close(fig)


if __name__ == '__main__':
    os.makedirs(D, exist_ok=True)
    for scen in ROWS:
        for i in range(5):
            pre, ex = ROWS[scen].get(i) or COMMON_ROWS[i]
            render('%s%d' % (scen, i + 1), pre, ex)
        stacked(scen)
    for f in os.listdir(D):
        if not f.endswith(('.png', '.json')):
            os.remove(os.path.join(D, f))
    print('written', sorted(os.listdir(D)))
