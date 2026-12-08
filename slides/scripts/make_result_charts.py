"""Charts of the result slides that come straight from the Sus tables (2026-12-08): ncf_one_benchmark.png (deck slides p46,
p47), coresident_new.png (p71-p74) and energy_ratio_limit.png (p50, slide 33). Same drawing as the deck's earlier make_ab_slides.py (slide06, slide_sets).
    python3 slides/scripts/make_result_charts.py <Sus root> <out dir>
Then upload the png to the Claude Slides deck, point the slides to it, and copy it to slides/html/img/<asset id>.png.
slides/scripts/check_slide_numbers.py says when they must be redrawn."""
import csv, os, sys
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt, numpy as np
SUS, OUT = sys.argv[1], sys.argv[2]
D5 = os.path.join(SUS, 'simulation/5_sustainability')
plt.rcParams['savefig.dpi'] = 200
MODES = ('A', 'B'); ALPHAS = (0.2, 0.5, 0.8)
MODE_SHORT = {'A': 'A: CPU on while the FPGA runs', 'B': 'B: CPU power-gated while the FPGA runs'}
LONG = {'gemm': 'gemm_ncubed', 'knn': 'md_knn'}
def short(n): return n.replace('_', '_\n') if len(n) > 9 else n
R = [r for r in csv.DictReader(open(os.path.join(D5, 'data/single_design_ncf_detail.csv'))) if r['faster_than_cpu_e2e'] == 'yes']
ncf = {}
for r in R:
    ncf.setdefault((r['benchmark'], r['variant']), {'s': float(r['s']), 'v': {}})['v'].update(
        {(m, round(float(r['alpha']), 1)): float(r['NCF_fw_' + m]) for m in MODES})
def best(m):
    out = {}
    for (b, v), d in ncf.items():
        if (m, 0.5) in d['v'] and (b not in out or d['v'][(m, 0.5)] < out[b][2]['v'][(m, 0.5)]):
            out[b] = (b, v, d)
    return out
fig, axs = plt.subplots(1, 2, figsize=(10, 3.9), sharey=True)
cols = {0.2: '#9cc3f5', 0.5: '#4a86e8', 0.8: '#1c4e9c'}; top = 0
for ax, m in zip(axs, MODES):
    bb = sorted(best(m).values(), key=lambda t: t[2]['v'][(m, 0.5)])
    print(m, [(b, v, round(d['v'][(m, 0.5)], 4)) for b, v, d in bb])
    x = np.arange(len(bb)); w = 0.26
    for k, a in enumerate(ALPHAS):
        vals = [d['v'][(m, a)] for _, _, d in bb]; top = max(top, max(vals))
        ax.bar(x + (k - 1) * w, vals, w, color=cols[a], label='α = %.1f' % a)
        for xi, vi in zip(x + (k - 1) * w, vals):
            ax.text(xi, vi + 0.03, '%.2f' % vi, ha='center', va='bottom', fontsize=4.6)
    ax.axhline(1, color='#b43030', lw=1.6, ls='--', label='NCF = 1')
    ax.set_xticks(x)
    ax.set_xticklabels(['%s\n%s\ns %.1f %%' % (short(LONG.get(b, b)), v, d['s'] * 100) for b, v, d in bb], fontsize=8.6)
    ax.set_title(MODE_SHORT[m], fontsize=13, weight='bold'); ax.grid(axis='y', alpha=0.3)
for ax in axs:
    ax.set_ylim(0, top * 1.18); ax.axhspan(0, 1, color='#eaf6ec', zorder=0); ax.axhspan(1, top * 1.18, color='#fbedec', zorder=0)
axs[0].set_ylabel('NCF (fixed work)', fontsize=11.7); axs[0].legend(fontsize=9.8, loc='upper left', ncol=4, framealpha=0.95)
fig.tight_layout(); fig.savefig(os.path.join(OUT, 'ncf_one_benchmark.png')); plt.close(fig)
# co-resident sets
fig, axs = plt.subplots(1, 2, figsize=(10, 4.0), sharey=True); top = 0
for ax, m in zip(axs, MODES):
    S = [r for r in csv.DictReader(open(os.path.join(D5, 'multi_workload/data/sets_full_%s_detail.csv' % m))) if r['scenario'] == 'coresident']
    K = range(1, 10)
    for a, c in ((0.2, '#7fb0f0'), (0.5, '#1c4e9c')):
        g = lambda pol, k: min(float(r['NCF_fw']) for r in S if r['policy'] == pol and abs(float(r['alpha']) - a) < 1e-9 and int(r['k']) == k)
        yo = [g('own', k) for k in K]; yj = [g('min_ncf', k) for k in K]; top = max(top, max(yo))
        ax.plot(list(K), yo, 's--', color=c, lw=1.3, ms=4, label='α = %.1f: each benchmark its own best design' % a)
        ax.plot(list(K), yj, 'o-', color=c, lw=2.1, ms=4.5, label='α = %.1f: designs chosen together' % a)
        for kk, yy in zip(K, yj):
            ax.annotate('%.2f' % yy, (kk, yy), xytext=(0, -10), textcoords='offset points', ha='center', fontsize=8, color='#1f2937', weight='bold')
    ax.axhline(1, color='#b43030', ls='--', lw=1.4, label='NCF = 1')
    ax.set_xticks(list(K)); ax.set_xlabel('number of benchmarks', fontsize=11.1)
    ax.set_title(MODE_SHORT[m], fontsize=13, weight='bold'); ax.grid(alpha=0.3)
for ax in axs:
    ax.set_ylim(0, top * 1.1); ax.set_xlim(0.6, 9.4); ax.axhspan(0, 1, color='#eaf6ec', zorder=0); ax.axhspan(1, top * 1.1, color='#fbedec', zorder=0)
axs[0].set_ylabel('NCF of the set', fontsize=11.1); axs[0].legend(fontsize=8.2, loc='upper left')
fig.tight_layout(); fig.savefig(os.path.join(OUT, 'coresident_new.png')); plt.close(fig)

# slide 33 (deck p50): the largest E_SoC / E_CPU with NCF < 1, E_n < 1 - alpha / (1 - alpha) * A_n, A_n = s A_die / A_cpu;
# band = A_n of the best design (lowest NCF_fw at alpha 0.5, the same in A and B) of every benchmark, smallest .. largest
def an(r): return float(r['s']) * float(r['A_die_mm2']) / float(r['A_cpu_mm2'])
B5 = {}
for r in R:
    if abs(float(r['alpha']) - 0.5) < 1e-9 and (r['benchmark'] not in B5 or float(r['NCF_fw_B']) < float(B5[r['benchmark']]['NCF_fw_B'])):
        B5[r['benchmark']] = r
lo = min(B5.values(), key=an); hi = max(B5.values(), key=an)
print('energy_ratio_limit band', lo['benchmark'], lo['variant'], round(an(lo), 2), hi['benchmark'], hi['variant'], round(an(hi), 2))
al = np.linspace(0.05, 0.95, 400)
lim = lambda x: 1 - al / (1 - al) * x
fig, ax = plt.subplots(figsize=(9.6, 4.3))
ax.fill_between(al, np.clip(lim(an(hi)), 0, None), np.clip(lim(an(lo)), 0, None), color='#f4e3e3', alpha=.8, lw=0,
                label='our designs:\n%.2f (%s) ... %.2f (%s)' % (an(lo), lo['benchmark'], an(hi), hi['benchmark']))
cm = plt.get_cmap('viridis')
for i, x in enumerate((0.01, 0.02, 0.05, 0.1, 0.2, 0.5, 1, 2)):
    y = lim(x); k = y >= 0
    ax.plot(al[k], y[k], color=cm(i / 7), lw=2.2, label='%g' % x)
ax.set_xlim(0.05, 0.95); ax.set_ylim(0, 1.05); ax.grid(alpha=.3)
ax.set_xlabel('α (weight of the embodied part)'); ax.set_ylabel('$E_{SoC} / E_{CPU}$', fontsize=13)
h, l = ax.get_legend_handles_labels()
ax.legend(h[1:] + h[:1], l[1:] + l[:1], title='s · A_FPGA / A_cpu', frameon=False, loc='center left', bbox_to_anchor=(1.01, 0.5))
fig.tight_layout(); fig.savefig(os.path.join(OUT, 'energy_ratio_limit.png')); plt.close(fig)
