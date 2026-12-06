#!/usr/bin/env python3
"""Figures of the multi-workload scenarios from this folder's tables.

  ACCT=A python3 scripts/make_figures.py   (then ACCT=B; after make_multi_workload.py and make_sets_full.py with the same
      ACCT; reads sets_full_<ACCT>.csv, intermittent_fc_<ACCT>.csv, ../../3_fpga/design_space/data/selected_variants.csv)

ACCT = the SoC accounting mode (A or B, ../accounting_modes.md); every figure that depends on it ends in _<ACCT>.png;
embodied_limit.png (area only) is the same in both modes and has no suffix.

Style: one panel per alpha, red line at NCF = 1, colours
orange = each benchmark's own best judged alone, blue = smallest shared fabric, green = lowest NCF (the optimum),
grey = one uniform rule for every benchmark; legend at the bottom; title + subtitle.
For phone screens: panels stacked vertically, few lines per panel. Deterministic.
"""
import csv, os, random, re, sys
from collections import defaultdict
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
from matplotlib.lines import Line2D

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))   # the multi_workload folder
DATA = os.path.join(HERE, "data")
FIG = os.path.join(HERE, "figures")
for _d in ("coresident", "reprogram", "intermittent"):
    os.makedirs(os.path.join(FIG, _d), exist_ok=True)
ACCT = os.environ.get("ACCT", "")
if ACCT not in ("A", "B"):
    sys.exit("set ACCT=A or ACCT=B (the two SoC accounting modes)")
plt.rcParams.update({"font.size": 10, "svg.hashsalt": "sus", "figure.dpi": 150})
COL = {"own": "#d95f0e", "min_fabric": "#2c6fbb", "min_ncf": "#2e7d4f", "best_rule": "#6b7b8c"}
LAB = {"own": "each benchmark's own best, judged alone", "min_fabric": "smallest shared fabric",
       "min_ncf": "lowest NCF (the optimum)", "best_rule": "best single rule for every benchmark"}
POL = ("own", "min_fabric", "min_ncf", "best_rule")
ALPHAS = (0.2, 0.5, 0.8)
SCN = {"coresident": "all resident, one used at a time, one shared interface",
       "reprogram": "one loaded at a time (T_cfg = 0)"}

rows = list(csv.DictReader(open(os.path.join(DATA, "sets_full_%s.csv" % ACCT))))
for r in rows:
    for k in ("k", ):
        r[k] = int(r[k])
    for k in ("alpha", "s_set", "A_fpga_mm2", "NCF_fw", "gap_pct", "worst_kernel_NCF"):
        r[k] = float(r[k])
cell = defaultdict(dict)          # (scenario, subset, alpha) -> policy -> row
for r in rows:
    cell[(r["scenario"], r["subset"], r["alpha"])][r["policy"]] = r
KMAX = max(r["k"] for r in rows)


def finish(fig, title, sub, handles, ncol=1, legend_y=0.0):
    H = fig.get_figheight()
    fig.text(0.5, 1 - 0.08 / H, title, ha="center", va="top", fontsize=13)
    if title != "Largest FPGA area, embodied part only":
        sub = "SoC %s · %s" % (ACCT, sub)
    fig.text(0.5, 1 - 0.36 / H, sub, ha="center", va="top", fontsize=8.5, color="#555")
    fig.legend(handles=handles, loc="lower center", ncol=ncol, fontsize=8.5, frameon=False,
               bbox_to_anchor=(0.5, legend_y))


def save(fig, name):
    if "embodied_limit" not in name:
        name = name.replace(".png", "_%s.png" % ACCT)
    fig.savefig(os.path.join(FIG, name), bbox_inches="tight", metadata={"Software": None})
    plt.close(fig)


def pol_handles(pols):
    return [Line2D([], [], color=COL[p], marker="o", lw=2, label=LAB[p]) for p in pols]


# ---------- 1. NCF as benchmarks are added (best subset of each size), one scenario
def ncf_vs_k(sc, name, pols=("own", "min_fabric", "min_ncf"), gap=False, title="NCF as benchmarks are added"):
    """owner 2026-11-29 18:41: the co-resident figure shows only 'own' and 'smallest shared fabric' (the optimum line
    lies on it: same NCF at every k for alpha 0.5 and 0.8, at most 1.3 % lower at alpha 0.2)"""
    fig, axs = plt.subplots(3, 1, figsize=(6.2, 10.5), sharex=True)
    for ax, a in zip(axs, ALPHAS):
        Y = {}
        for p in pols:
            ys = []
            for k in range(1, KMAX + 1):
                v = [c[p]["NCF_fw"] for (s_, X, a_), c in cell.items() if s_ == sc and a_ == a and len(X.split()) == k and p in c]
                ys.append(min(v))
            Y[p] = ys
            if p == "min_fabric" and "min_ncf" in pols:
                ax.plot(range(1, KMAX + 1), ys, "-", color=COL[p], lw=5, alpha=.45, zorder=1)
            else:
                ax.plot(range(1, KMAX + 1), ys, "-o", color=COL[p], lw=2, ms=4, zorder=3 if p == "min_ncf" else 2)
        if gap:   # owner 2026-11-29 22:48: the gap of 'own' to the optimum written at every k
            for k, (o, m) in enumerate(zip(Y["own"], Y["min_ncf"]), 1):
                g = 100 * (o / m - 1)
                ax.annotate("%.2f %%" % g if g >= 0.005 else "0", (k, max(o, m)), textcoords="offset points",
                            xytext=(0, 7), ha="center", fontsize=7.5, color="#444")
            ax.margins(y=0.12)
        ax.axhline(1, color="#c0392b", lw=1.8)
        ax.set_title("fixed work · α = %g" % a, fontsize=10)
        ax.set_ylabel("NCF of the best set")
        ax.grid(alpha=.35)
    axs[-1].set_xlabel("benchmarks on the fabric (k)")
    fig.tight_layout(rect=(0, 0.07, 1, 0.95))
    finish(fig, title, SCN[sc] + " · the BEST subset of each size · all designs", pol_handles(pols))
    save(fig, name)


# ---------- 2. fabric area as benchmarks are added
def fabric_vs_k(sc, name):
    fig, ax = plt.subplots(figsize=(6.2, 5.2))
    A_cpu = 8.51866
    # owner 2026-11-29 18:41: only 'smallest shared fabric' and 'own' (no optimum line)
    for p, a in (("min_fabric", 0.5), ("own", 0.5)):
        ys = [min(c[p]["A_fpga_mm2"] for (s_, X, a_), c in cell.items() if s_ == sc and a_ == a and len(X.split()) == k)
              for k in range(1, KMAX + 1)]
        if p == "min_fabric":
            ax.plot(range(1, KMAX + 1), ys, "-o", ms=4, color=COL[p], lw=2, label=LAB[p])
        else:
            ax.plot(range(1, KMAX + 1), ys, "-o", ms=4, color=COL[p], lw=2, label=LAB[p] + " (α = %g)" % a)
    ax.axhline(A_cpu, color="#c0392b", lw=1.5)
    ax.text(6.2, A_cpu - 5, "one CPU = 8.52 mm²", color="#c0392b", fontsize=8.5)
    ax.set_xlabel("benchmarks on the fabric (k)"); ax.set_ylabel("FPGA area  s × A_die  [mm²]")
    ax.grid(alpha=.35)
    fig.tight_layout(rect=(0, 0.17, 1, 0.9))
    finish(fig, "Fabric needed as benchmarks are added", SCN[sc] + " · smallest set of each size",
           ax.get_legend_handles_labels()[0])
    save(fig, name)


# ---------- 3. every subset under the optimum
def subset_spread(sc, name):
    fig, axs = plt.subplots(3, 1, figsize=(6.2, 10.5), sharex=True)
    rnd = random.Random(7)
    for ax, a in zip(axs, ALPHAS):
        xs, ys, cs = [], [], []
        for (s_, X, a_), c in sorted(cell.items()):
            if s_ != sc or a_ != a:
                continue
            k = len(X.split()); v = c["min_ncf"]["NCF_fw"]
            xs.append(k + rnd.uniform(-.25, .25)); ys.append(v); cs.append("#2e7d4f" if v < 1 else "#c0392b")
        ax.scatter(xs, ys, c=cs, s=9, alpha=.75, lw=0)
        ax.axhline(1, color="#c0392b", lw=1.5)
        n1 = sum(1 for y in ys if y < 1)
        ax.set_title("α = %g · %d of %d subsets below 1" % (a, n1, len(ys)), fontsize=10)
        ax.set_ylabel("NCF (optimum)"); ax.grid(alpha=.35)
    axs[-1].set_xlabel("benchmarks on the fabric (k)"); axs[-1].set_xticks(range(1, KMAX + 1))
    fig.tight_layout(rect=(0, 0.05, 1, 0.95))
    finish(fig, "Every subset, best designs for the set", SCN[sc] + " · one dot per subset (511)",
           [Line2D([], [], ls="", marker="o", color="#2e7d4f", label="NCF < 1: CPU + FPGA is greener"),
            Line2D([], [], ls="", marker="o", color="#c0392b", label="NCF ≥ 1: CPU alone is greener")], ncol=1)
    save(fig, name)


# ---------- 4. what choosing per set is worth (gap to the optimum)
def policy_gap(sc, name, note):
    fig, ax = plt.subplots(figsize=(6.4, 7.4))
    rnd = random.Random(3)
    off = {"own": -.27, "min_fabric": -.09, "best_rule": .09, "min_ncf": .27}
    handles = []
    for p in ("own", "min_fabric", "best_rule", "min_ncf"):
        xs, ys = [], []
        for (s_, X, a_), c in sorted(cell.items()):
            if s_ == sc and p in c:
                xs.append(len(X.split()) + off[p] + rnd.uniform(-.06, .06)); ys.append(c[p]["gap_pct"])
        within = 100 * sum(1 for y in ys if y <= 1) / len(ys)
        ax.scatter(xs, ys, s=7, alpha=.55, color=COL[p], lw=0)
        handles.append(Line2D([], [], ls="", marker="o", color=COL[p],
                              label="%s — within 1 %% in %.0f %% of %d cells" % (LAB[p], within, len(ys))))
    ax.axhline(0, color="#c0392b", lw=1.5)
    ax.set_xlabel("benchmarks on the fabric (k)"); ax.set_ylabel("NCF above the optimum of that set [%]")
    ax.set_xticks(range(1, KMAX + 1)); ax.grid(alpha=.35)
    fig.tight_layout(rect=(0, 0.27, 1, 0.92))
    finish(fig, "What choosing designs for the set is worth", SCN[sc] + " · 511 subsets × 3 α", handles,
           legend_y=0.115)
    fig.text(0.5, 0.012, note, fontsize=8.3, wrap=True, va="bottom", ha="center",
             bbox=dict(boxstyle="round,pad=0.5", fc="#f6f2ea", ec="#b9ad97"))
    save(fig, name)


# ---------- 5. the four ways of sharing compared (optimum, best subset of each size, alpha 0.2)
def scenarios_compare(name):
    fig, axs = plt.subplots(2, 1, figsize=(6.2, 8), sharex=True)
    sty = {"coresident": ("#2e7d4f", "-"), "reprogram": ("#d95f0e", "-.")}
    for ax, a in zip(axs, (0.2, 0.5)):
        for sc, (c_, ls) in sty.items():
            ys = [min(c["min_ncf"]["NCF_fw"] for (s_, X, a_), c in cell.items() if s_ == sc and a_ == a and len(X.split()) == k)
                  for k in range(1, KMAX + 1)]
            ax.plot(range(1, KMAX + 1), ys, ls, marker="o", ms=4, color=c_, lw=2, label=SCN[sc])
        ax.axhline(1, color="#c0392b", lw=1.5)
        ax.set_title("fixed work · α = %g" % a, fontsize=10); ax.set_ylabel("NCF (optimum)"); ax.grid(alpha=.35)
    axs[-1].set_xlabel("benchmarks on the fabric (k)")
    fig.tight_layout(rect=(0, 0.1, 1, 0.94))
    finish(fig, "Two ways to share one FPGA", "best subset of each size · lowest-NCF designs for that way",
           axs[0].get_legend_handles_labels()[0], ncol=1)
    save(fig, name)


# ---------- 6. intermittent: f_c per uniform rule (as fc_by_rule_ideal)
def fc_by_rule(name):
    fc = {(r["benchmark"], r["variant"], float(r["alpha"])): r for r in csv.DictReader(open(os.path.join(DATA, "intermittent_fc_%s.csv" % ACCT)))}
    rules = defaultdict(dict)
    for r in csv.DictReader(open(os.path.join(HERE, "..", "..", "3_fpga", "design_space", "data", "selected_variants.csv"))):
        for m in re.finditer(r"\b(R\d+)\b", r["rules"]):
            if int(m.group(1)[1:]) <= 25:
                rules[r["benchmark"]][int(m.group(1)[1:])] = r["variant"]
    bs = sorted(b for b in {k[0] for k in fc} if rules.get(b))
    fig, axs = plt.subplots(len(bs), 2, figsize=(6.4, 1.55 * len(bs) + 1.2), sharex=True, sharey=True)
    for i, b in enumerate(bs):
        for j, a in enumerate((0.2, 0.5)):
            ax = axs[i][j]
            for R in range(1, 26):
                v = rules[b].get(R)
                r = fc.get((b, v, a)) if v else None
                if r is None:
                    continue
                x = r["fc_energy_ideal"]
                if x == "never":
                    ax.bar(R, 100, color="none", edgecolor="#c0392b", hatch="///", lw=.8)
                else:
                    ax.bar(R, 100 * float(x), color="#2c6fbb")
            ax.set_ylim(0, 105); ax.grid(axis="y", alpha=.3)
            ax.set_title("%s · α = %g" % (b, a), fontsize=8.5)
            if j == 0:
                ax.set_ylabel("f_c [%]", fontsize=8)
    for ax in axs[-1]:
        ax.set_xticks([1, 5, 9, 13, 17, 21, 25]); ax.set_xticklabels(["R1", "R5", "R9", "R13", "R17", "R21", "R25"], fontsize=7.5)
    fig.tight_layout(rect=(0, 0.035, 1, 0.965))
    finish(fig, "Share of runs that must be on the FPGA",
           "design picked by each uniform rule R1..R25 · idle FPGA costs nothing · α = 0.8: never for every design",
           [Patch(color="#2c6fbb", label="share of runs needed on the FPGA (f_c)"),
            Patch(fc="none", ec="#c0392b", hatch="///", label="no share works — never sustainable")], ncol=1)
    save(fig, name)


# ---------- 7. intermittent: three models for the best design of each benchmark (as fc_models)
def fc_models(name):
    fc = list(csv.DictReader(open(os.path.join(DATA, "intermittent_fc_%s.csv" % ACCT))))
    a = 0.2
    best = {}
    for r in fc:
        if float(r["alpha"]) != a or r["fc_energy_ideal"] == "never":
            continue
        if r["benchmark"] not in best or float(r["fc_energy_ideal"]) < float(best[r["benchmark"]]["fc_energy_ideal"]):
            best[r["benchmark"]] = r
    bs = sorted(best)
    fig, ax = plt.subplots(figsize=(6.2, 5.4))
    w = .27
    for j, (key, lab, c) in enumerate((("fc_energy_ideal", "share of runs, idle FPGA free", "#2c6fbb"),
                                       ("fc_energy_leaky", "share of runs, idle FPGA leaks", "#d95f0e"),
                                       ("fc_power_ideal", "share of time, idle FPGA free", "#6b7b8c"))):
        ys = [i + (j - 1) * w for i in range(len(bs))]
        nv = [best[b][key] == "never" for b in bs]     # in mode A/B a basis can say 'never' where the ideal energy basis does not
        ax.barh([y for y, n in zip(ys, nv) if not n], [100 * float(best[b][key]) for b, n in zip(bs, nv) if not n], height=w,
                color=c, label=lab)
        ax.barh([y for y, n in zip(ys, nv) if n], [100] * sum(nv), height=w, color="none", edgecolor=c, hatch="///", lw=.8)
    ax.set_yticks(range(len(bs))); ax.set_yticklabels(["%s %s" % (b, best[b]["variant"]) for b in bs], fontsize=8.5)
    ax.invert_yaxis(); ax.set_xlabel("f_c [%]"); ax.grid(axis="x", alpha=.35)
    fig.tight_layout(rect=(0, 0.12, 1, 0.92))
    finish(fig, "Three ways to count f_c", "lowest-f_c design of each benchmark · α = 0.2 · hatched to 100 %: never",
           ax.get_legend_handles_labels()[0])
    save(fig, name)


# ---------- 8. embodied part only (as ../figures/s_max_limit_embodied.png): the largest shared fabric that the embodied part
# alone allows, alpha (A_cpu + s A_die) / A_cpu < 1  <=>  s < (1 - alpha) / alpha x A_cpu / A_die; dashed = the smallest s_set of
# each number of benchmarks k (min_fabric over every subset of that size), dot = the largest alpha it stays below the limit
def embodied_limit(sc, name):
    sd = next(csv.DictReader(open(os.path.join(HERE, "..", "data", "single_design_ncf.csv"))))
    A_cpu, A_die = float(sd["A_cpu_mm2"]), float(sd["A_die_mm2"])
    al = [0.1 + 0.8 * i / 400 for i in range(401)]
    lim = [min(100.0, 100 * (1 - a) / a * A_cpu / A_die) for a in al]
    short = {"gemm_blocked": "gemmb", "spmv_ellpack": "spmv", "stencil2d": "st2d", "stencil3d": "st3d", "viterbi": "vit"}
    cmap = plt.get_cmap("viridis")
    fig, ax = plt.subplots(figsize=(6.4, 6.2))
    if True:
        ax.fill_between(al, 0, lim, color="#d9efd9", lw=0)
        ax.fill_between(al, lim, 100, color="#f4d6d2", lw=0)
        ax.plot(al, lim, color="black", lw=2, label="limit: α (A_cpu + s A_die) / A_cpu = 1")
        for k in range(1, KMAX + 1):
            c = min((r for r in rows if r["scenario"] == sc and r["policy"] == "min_fabric" and r["k"] == k and r["alpha"] == 0.5),
                    key=lambda r: (r["s_set"], r["subset"]))
            s = 100 * c["s_set"]
            a_max = 1 / (1 + c["s_set"] * A_die / A_cpu)
            col = cmap((k - 1) / max(1, KMAX - 1))
            names = " + ".join(short.get(b, b) for b in c["subset"].split()) if k <= 3 else "%d benchmarks" % k
            if s <= 100:
                ax.axhline(s, color=col, ls="--", lw=1.4,
                           label="k=%d  %s: s %.1f %%, up to α = %.2f" % (k, names, s, a_max))
                ax.plot([a_max], [s], "o", color=col, ms=6, zorder=5)
            else:
                ax.plot([], [], color=col, ls="--", label="k=%d: s %.1f %% > 100 %% (does not fit)" % (k, s))
        ax.set_ylim(0, 100); ax.set_xlim(0.1, 0.9)
        ax.set_ylabel("s (% of the FPGA)"); ax.grid(alpha=.3)
        ax.set_title(SCN[sc], fontsize=10)
        ax.legend(fontsize=6.8, loc="upper right", framealpha=.85)
    ax.set_xlabel("α (share of the embodied footprint)")
    fig.tight_layout(rect=(0, 0, 1, 0.88))
    finish(fig, "Largest FPGA area, embodied part only",
           "black: s = (1 − α)/α × A_cpu / A_die = (1 − α)/α / 6.807\n"
           "dashed: smallest s_set of k benchmarks · dot: largest α below the limit", [])
    save(fig, name)


ncf_vs_k("coresident", "coresident/ncf_vs_k.png", pols=("own", "min_fabric", "min_ncf"))
# fabric_vs_k: removed from 01_coresident.md (owner 2026-11-29 19:10), not drawn any more
subset_spread("coresident", "coresident/subset_spread.png")
NOTE = {}
for sc in SCN:
    c = [v for (s_, X, a), v in cell.items() if s_ == sc]
    NOTE[sc] = {p: 100 * sum(1 for x in c if p in x and x[p]["gap_pct"] <= 1) / sum(1 for x in c if p in x) for p in POL}
policy_gap("coresident", "coresident/policy_gap_all_sets.png",
           "CONCLUSION. Judging each benchmark alone is within 1 %% of the set's optimum in only %.0f %% of cells; "
           "the smallest shared fabric is within 1 %% in %.0f %%. What pays is looking at the shared fabric, "
           "not the rule: the best single rule is within 1 %% in %.0f %%."
           % (NOTE["coresident"]["own"], NOTE["coresident"]["min_fabric"], NOTE["coresident"]["best_rule"]))
ncf_vs_k("reprogram", "reprogram/ncf_vs_k.png", pols=("own", "min_ncf"), gap=True,
         title="Own best vs the optimum of the set")
scenarios_compare("coresident/ways_compare.png")
fc_by_rule("intermittent/fc_by_rule.png")
fc_models("intermittent/fc_models.png")
embodied_limit("coresident", "coresident/embodied_limit.png")
embodied_limit("reprogram", "reprogram/embodied_limit.png")
for sc in SCN:
    print(sc, {p: round(v, 1) for p, v in NOTE[sc].items()})
