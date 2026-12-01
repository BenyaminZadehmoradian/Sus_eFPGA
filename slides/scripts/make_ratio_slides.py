"""Slides 14 and 18: run ratio of the k = 2 pair with the smallest FPGA (policy min_fabric, sets_full_A/B.csv), modes A
and B side by side. Left: embodied part only (same for A and B). Per mode: the smallest n_aes / n_other that keeps the
pair sustainable, against alpha, and the NCF against that ratio at one alpha inside the window where the ratio matters.

Per run of benchmark b on the set's fabric s_set: e_b = E_work,b + s_set x P_static x T_b (co-resident: largest P of the pair; reprogram: P_b) (E_work = the published
E_soc_e2e_A/B_uJ without the eFPGA's own leakage), ec_b = E_cpu_e2e_total_uJ. For n_1 runs of b1 per run of b2:
NCF = alpha (1 + s_set A_die / A_cpu) + (1 - alpha) (n_1 e_1 + e_2) / (n_1 ec_1 + ec_2)."""
import math
import os
import sys

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ab_data as AB  # noqa: E402
import make_ab_slides as MS  # noqa: E402

D = {(d['benchmark'], d['variant']): d for d in AB.table()}
A_cpu, A_die = MS.A_cpu, MS.A_die
K = A_die / A_cpu


def pair(scen):
    got = []
    for m in AB.MODES:
        c = min((r for r in AB.sets(m) if r['scenario'] == scen and r['policy'] == 'min_fabric'
                 and abs(float(r['alpha']) - 0.5) < 1e-9 and r['k'] == '2'), key=lambda r: (float(r['s_set']), r['subset']))
        got.append((c['subset'], c['variants'], c['s_set']))
    assert got[0] == got[1], got          # the smallest fabric does not depend on the energy
    bs, vs, s = got[0]
    return list(zip(bs.split(), vs.split())), float(s)


def build(scen, folder, num, side, title):
    pr, s = pair(scen)
    ds = [D[x] for x in pr]
    ks = s * K
    # benchmark 1 = the one with the lower e/ec (runs more often -> helps), benchmark 2 = the other
    fig = plt.figure(figsize=(21, 8.4))
    gs = fig.add_gridspec(2, 3, width_ratios=[1.05, 1, 1])
    f1 = fig.add_subplot(gs[:, 0])
    al = np.linspace(0.1, 0.9, 401); lim = np.minimum(100, 100 * (1 - al) / al / K)
    f1.fill_between(al, 0, lim, color='#eaf6ec', lw=0); f1.fill_between(al, lim, 100, color='#fbedec', lw=0)
    f1.plot(al, lim, 'k', lw=2, label='limit (embodied only)')
    f1.axhline(s * 100, color='C0', ls='--', lw=1.6, label='pair: s_set %.2f %%, α ≤ %.3f' % (s * 100, 1 / (1 + ks)))
    f1.plot(1 / (1 + ks), s * 100, 'o', color='C0', ms=7, zorder=6)
    for d, col, ls in zip(ds, ('C1', 'C2'), (':', '-.')):
        am = 1 / (1 + d['emb'])
        f1.axhline(d['s'] * 100, color=col, ls=ls, lw=1.6, label='%s %s alone: s %.2f %%, α ≤ %.3f' % (d['name'], d['variant'], d['s'] * 100, am))
        f1.plot(am, d['s'] * 100, 'o', color=col, ms=6, zorder=6)
    f1.set_xlim(0.1, 0.9); f1.set_ylim(0, 60); f1.set_xlabel('α'); f1.set_ylabel('s (% of the FPGA)')
    f1.set_title('embodied part only (same for A and B)', fontsize=11); f1.legend(fontsize=9, loc='upper right'); f1.grid(alpha=.3)
    out = []
    for row, m in enumerate(AB.MODES):
        Pm = max(d['P'] for d in ds)       # co-resident: one chip, largest P of the members (owner 2026-12-01)
        e = [d['E_work'][m] + s * (Pm if scen == 'coresident' else d['P']) * d['T_soc'] for d in ds]; ec = [d['E_cpu'] for d in ds]
        o = sorted(range(2), key=lambda j: e[j] / ec[j]); i1, i2 = o
        n1, n2 = ds[i1]['name'], ds[i2]['name']
        e1, c1, e2, c2 = e[i1], ec[i1], e[i2], ec[i2]
        amin = (1 - e2 / c2) / (1 - e2 / c2 + ks); amax = (1 - e1 / c1) / (1 - e1 / c1 + ks)
        Bf = lambda a: 1 - ks * a / (1 - a)                                      # noqa: E731
        ratio = lambda a: -(Bf(a) * c2 - e2) / (Bf(a) * c1 - e1)                 # noqa: E731
        a0 = round(amin + 0.5 * (amax - amin), 3)
        r0 = ratio(a0); mb = math.ceil(r0)
        NC = lambda x: a0 * (1 + ks) + (1 - a0) * (x * e1 + e2) / (x * c1 + c2)  # noqa: E731
        p = fig.add_subplot(gs[row, 1]); q = fig.add_subplot(gs[row, 2])
        w = amax - amin; lo, hi = amin - 0.4 * w, amax + 0.4 * w
        a = np.linspace(amin + 1e-9, amax - 1e-9, 600)
        p.plot(a, ratio(a), color='C0', lw=2)
        p.fill_between(a, ratio(a), 1e5, color='green', alpha=.05); p.fill_between(a, 1e-2, ratio(a), color='red', alpha=.05)
        p.axvspan(lo, amin, color='green', alpha=.15, label='any mix sustainable (α < %.3f)' % amin)
        p.axvspan(amax, hi, color='red', alpha=.15, label='never sustainable (α > %.3f)' % amax)
        p.plot(a0, r0, 'D', color='k', ms=6, zorder=8); p.axvline(a0, color='gray', ls=':', lw=1)
        p.annotate('α = %.3f: at least %d %s runs per %s run' % (a0, mb, n1, n2), (a0, r0), (lo + 0.03 * w, r0 * 8),
                   fontsize=9, arrowprops=dict(arrowstyle='->'))
        p.set_yscale('log'); p.set_xlim(lo, hi); p.set_ylim(1e-2, 1e5)
        p.set_xlabel('α'); p.set_ylabel('minimum n_%s / n_%s' % (n1, n2)); p.grid(alpha=.3, which='both')
        p.set_title('%s\nratio matters only for α in [%.3f, %.3f]' % (MS.MODE_SHORT[m], amin, amax), fontsize=10.5, weight='bold')
        p.legend(loc='lower left', fontsize=8)
        xm = max(3 * mb, 10); x = np.linspace(0, xm, 600)
        q.plot(x, NC(x), color='C0', lw=2); q.axhline(1, color='red', ls='--', label='NCF = 1')
        y0, y1 = NC(xm), NC(0); pad = (y1 - y0) * 0.08
        q.axhspan(y0 - pad, 1, color='green', alpha=.07, label='NCF < 1: sustainable')
        q.axhspan(1, y1 + pad, color='red', alpha=.07, label='NCF > 1: not sustainable')
        for mm in (mb - 1, mb):
            v = NC(mm); q.plot(mm, v, 'ko')
            q.annotate('%d %s: %.6f' % (mm, n1, v), (mm, v), (mm + 0.15 * xm, v + (0.25 if mm < mb else -0.3) * (y1 - y0)),
                       fontsize=9, arrowprops=dict(arrowstyle='->'))
        q.axvline(r0, color='gray', ls=':', label='boundary %.2f' % r0)
        q.set_ylim(y0 - pad, y1 + pad); q.set_xlabel('%s runs per one %s run' % (n1, n2)); q.set_ylabel('NCF')
        q.set_title('%s: NCF at α = %.3f' % (m, a0), fontsize=10.5, weight='bold'); q.legend(fontsize=8); q.grid(alpha=.3)
        out.append((m, amin, amax, a0, r0, mb))
        print(scen, m, '%s %s + %s %s' % (n1, ds[i1]['variant'], n2, ds[i2]['variant']),
              'e1 %.4f ec1 %.4f e2 %.4f ec2 %.4f' % (e1, c1, e2, c2), 'window [%.4f, %.4f] a0 %.3f boundary %.2f' % (amin, amax, a0, r0))
    fig.suptitle('%s pair %s (s_set %.2f %%): how many runs of one benchmark per run of the other?   '
                 'NCF = α(1 + s_set A_FPGA/A_cpu) + (1 − α)(n₁e₁ + n₂e₂)/(n₁ec₁ + n₂ec₂)'
                 % ('Co-resident' if scen == 'coresident' else 'Reprogrammed', ' + '.join('%s %s' % (d['name'], d['variant']) for d in ds), s * 100),
                 fontsize=12)
    fig.tight_layout(rect=(0, 0, 1, 0.96))
    png = os.path.join(MS.SL, folder, 'ratio_ab.png'); fig.savefig(png, dpi=150); plt.close(fig)
    for old in ('fig1_plus_ratio_co.png', 'fig1_plus_ratio_rp.png'):
        if os.path.exists(os.path.join(MS.SL, folder, old)):
            os.remove(os.path.join(MS.SL, folder, old))
    f, p_, s_ = MS.fresh(folder, num, side)
    MS.text(s_, 0.8, 0.9, 8.8, 0.55, [(title, 14, True),
                                      ('pair with the smallest FPGA of all k = 2 sets   ·   ' + MS.ACCT, 7.2, False)])
    MS.picture(s_, png, 1.05, 1.5, 8.55)
    p_.save(f)
    return out


if __name__ == '__main__':
    build('coresident', '31_coresident_ratio', '16', 'Co-Resident: Run Ratio',
          'Co-resident pair: how many runs of one benchmark per run of the other?')
    build('reprogram', '36_reprogram_ratio', '21', 'Reprogramming: Run Ratio',
          'Reprogrammed pair: how many runs of one benchmark per run of the other?')
