#!/usr/bin/env python3
"""Review of the three multi-workload scenarios (co-resident, reprogrammed, intermittent) on the designs of this repository.

  python3 scripts/make_multi_workload.py            (from the multi_workload folder; reads ../single_design_ncf.csv, ../implementation_results.csv)

Writes data/*.csv and figures/. Every number comes from the two csv files above; the only extra
constants are the configuration-time inputs of the reprogrammed scenario (02_reprogram.md, with their sources).
Deterministic: the same inputs give the same files.
"""
import csv, itertools, math, os, statistics
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))   # the multi_workload folder
DATA = os.path.join(HERE, "data")
UP = os.path.dirname(HERE)
FIG = os.path.join(HERE, "figures")
RES = ("LUT", "FF", "BRAM", "DSP")
ALPHAS = (0.2, 0.5, 0.8)
for _d in ("coresident", "reprogram", "intermittent", "formulas"):
    os.makedirs(os.path.join(HERE, "figures", _d), exist_ok=True)
os.makedirs(DATA, exist_ok=True)
plt.rcParams.update({"font.size": 10, "svg.hashsalt": "sus", "figure.dpi": 150})


def num(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


# ---------------------------------------------------------------- designs
single = list(csv.DictReader(open(os.path.join(UP, "single_design_ncf.csv"))))
impl = {(r["benchmark"], r["variant"]): r for r in csv.DictReader(open(os.path.join(UP, "implementation_results.csv")))}
A_CPU = float(single[0]["A_cpu_mm2"]); A_DIE = float(single[0]["A_die_mm2"])
cands = {}
for r in single:
    if r["alpha"] != "0.200000" or r["faster_than_cpu_e2e"] != "yes":
        continue
    i = impl[(r["benchmark"], r["variant"])]
    s = float(i["u_max_pct"]) / 100; T = float(i["T_soc_us"]); E = float(i["E_soc_low_uJ"])
    cands.setdefault(r["benchmark"], []).append(dict(
        b=r["benchmark"], v=r["variant"], u={k: float(i[k + "_pct"]) / 100 for k in RES}, s=s, T=T, E=E,
        E_dyn=float(i["E_fpga_dyn_uJ"]) + float(i["E_mem_sniper_fork_uJ"]),
        P_st=float(i["P_PL_static_device_W"]), E_cpu=float(i["E_cpu_total_uJ"]), T_cpu=float(i["T_cpu_us"])))
B = sorted(cands)

# interface (m_axi read + write + AXI-Lite control) of each design, routed Vivado utilization_hier
# (data/interface_measured.csv); a design without a measurement gets the median of the measured ones
IFC = {(r["benchmark"], r["variant"]): r for r in csv.DictReader(open(os.path.join(DATA, "interface_measured.csv")))}
IFC_MED = {k: statistics.median(float(r[k]) for r in IFC.values()) for k in ("LUT", "FF", "BRAM18", "DSP")}
for b in B:
    for c in cands[b]:
        i = impl[(c["b"], c["v"])]; m = IFC.get((c["b"], c["v"]))
        src = {k: float(m[k]) if m else IFC_MED[k] for k in IFC_MED}
        c["i"] = {"LUT": src["LUT"] / float(i["LUT_available"]), "FF": src["FF"] / float(i["FF_available"]),
                  "BRAM": src["BRAM18"] / 2 / float(i["BRAM_available"]), "DSP": src["DSP"] / float(i["DSP_available"])}
        c["i_measured"] = bool(m)


def ncf(a, A_f, E, E_cpu):
    emb = a * (A_CPU + A_f) / A_CPU
    return emb + (1 - a) * E / E_cpu, emb, (1 - a) * E / E_cpu


# check: the single-design NCF of this script = the one in ../single_design_ncf.csv
worst = 0.0
for r in single:
    if r["faster_than_cpu_e2e"] != "yes":
        continue
    c = next(x for x in cands[r["benchmark"]] if x["v"] == r["variant"])
    worst = max(worst, abs(ncf(float(r["alpha"]), c["s"] * A_DIE, c["E"], c["E_cpu"])[0] - float(r["NCF_fw"])))
assert worst < 1e-5, worst
own = {(b, a): min(cands[b], key=lambda c: (ncf(a, c["s"] * A_DIE, c["E"], c["E_cpu"])[0], c["v"])) for b in B for a in ALPHAS}
own_area = {b: min(cands[b], key=lambda c: (c["s"], c["v"])) for b in B}


def write(name, rows):
    with open(os.path.join(DATA, name), "w", newline="") as f:
        w = csv.DictWriter(f, list(rows[0]), lineterminator="\n")
        w.writeheader()
        for r in rows:
            w.writerow({k: ("%.6g" % v if isinstance(v, float) else v) for k, v in r.items()})


# ---------------------------------------------------------------- 1. co-resident
def co(members, shared=True):
    """All accelerators resident, ONE used at a time (one data interface to the processor), one run of each.
    shared: the interface is built once, s = max_r ( sum_b (u_b - i_b) + max_b i_b ); else s = max_r sum_b u_b."""
    if shared:
        s = max(sum(c["u"][k] - c["i"][k] for c in members) + max(c["i"][k] for c in members) for k in RES)
    else:
        s = max(sum(c["u"][k] for c in members) for k in RES)
    T = sum(c["T"] for c in members)
    P = statistics.fmean(c["P_st"] for c in members)
    Ed = sum(c["E_dyn"] for c in members)
    return dict(s=s, T=T, E=Ed + s * P * T, E_static=s * P * T, E_cpu=sum(c["E_cpu"] for c in members),
                T_cpu=sum(c["T_cpu"] for c in members))


rows_co = []
for k in (1, 2, 3):
    for X in itertools.combinations(B, k):
        allc = [(comb, co(comb)) for comb in itertools.product(*[cands[b] for b in X])]
        for a in ALPHAS:
            val = lambda m: ncf(a, m["s"] * A_DIE, m["E"], m["E_cpu"])[0]
            opt = min(allc, key=lambda t: (val(t[1]), [c["v"] for c in t[0]]))
            mf = min(allc, key=lambda t: (round(t[1]["s"], 12), val(t[1])))
            pol = {"optimum (min_ncf)": opt[0], "min_fabric": mf[0], "naive (own NCF)": [own[(b, a)] for b in X],
                   "naive (own area)": [own_area[b] for b in X]}
            for p, comb in pol.items():
                m = co(comb); n, emb, op = ncf(a, m["s"] * A_DIE, m["E"], m["E_cpu"])
                rows_co.append(dict(k=k, subset=" ".join(X), alpha=a, policy=p, variants=" ".join(c["v"] for c in comb),
                                    s_set=m["s"], A_fpga_mm2=m["s"] * A_DIE, T_set_us=m["T"], E_soc_uJ=m["E"],
                                    static_share=m["E_static"] / m["E"], E_cpu_uJ=m["E_cpu"], embodied=emb,
                                    operational=op, NCF=n, gap_pct=100 * (n / val(opt[1]) - 1),
                                    same_as_optimum="yes" if [c["v"] for c in comb] == [c["v"] for c in opt[0]] else "no"))
write("coresident_k1to3_all_designs.csv", rows_co)

summ = []
for a in ALPHAS:
    for p in ("naive (own NCF)", "naive (own area)", "min_fabric"):
        rr = [r for r in rows_co if r["alpha"] == a and r["policy"] == p and r["k"] > 1]
        g = [r["gap_pct"] for r in rr]
        summ.append(dict(alpha=a, policy=p, sets=len(rr), variant_differs=sum(r["same_as_optimum"] == "no" for r in rr),
                         within_1pct=sum(x < 1 for x in g), gap_max_pct=max(g), gap_median_pct=statistics.median(g),
                         sustainable=sum(r["NCF"] < 1 for r in rr),
                         sustainable_optimum=sum(r["NCF"] < 1 for r in rows_co if r["alpha"] == a and r["k"] > 1
                                                 and r["policy"] == "optimum (min_ncf)")))
write("coresident_policy_summary.csv", summ)

# figure 1: how far each policy is from the optimum, alpha = 0.5, k = 2 and 3
fig, ax = plt.subplots(figsize=(6, 3.4))
pols = ["naive (own NCF)", "naive (own area)", "min_fabric"]
data = [[r["gap_pct"] for r in rows_co if r["alpha"] == 0.5 and r["policy"] == p and r["k"] > 1] for p in pols]
ax.boxplot(data, orientation="horizontal", tick_labels=["own NCF\n(each alone)", "own area\n(each alone)", "smallest\nshared fabric"],
           showfliers=True, flierprops=dict(markersize=3))
ax.set_xlabel("NCF above the optimum of the same set [%]")
ax.set_title("Co-resident, alpha = 0.5, all 2- and 3-benchmark sets")
ax.grid(axis="x", alpha=.3)
fig.tight_layout(); fig.savefig(os.path.join(FIG, "coresident/policy_gap_k1to3.png")); plt.close(fig)

# figure 2: what sharing the interface saves (optimum of each pair, alpha 0.5): s with an interface per accelerator
# vs s with one shared interface
fig, ax = plt.subplots(figsize=(6, 3.4))
xs, ys, cs = [], [], []
for r in rows_co:
    if r["alpha"] == 0.5 and r["policy"] == "optimum (min_ncf)" and r["k"] == 2:
        comb = [next(c for c in cands[b] if c["v"] == v) for b, v in zip(r["subset"].split(), r["variants"].split())]
        s_own = co(comb, shared=False)["s"]
        lim = max(RES, key=lambda k: sum(c["u"][k] for c in comb))
        xs.append(100 * s_own); ys.append(100 * (s_own - r["s_set"])); cs.append("tab:blue" if lim in ("LUT", "FF") else "tab:gray")
ax.scatter(xs, ys, s=16, c=cs)
ax.scatter([], [], c="tab:blue", s=16, label="limit LUT or FF")
ax.scatter([], [], c="tab:gray", s=16, label="limit BRAM or DSP")
ax.set_xlabel("s_set, every accelerator with its own interface [%]")
ax.set_ylabel("saved by one shared interface [points of %]")
ax.set_title("Co-resident pairs (alpha 0.5): what the shared interface saves")
ax.legend(fontsize=8); ax.grid(alpha=.3)
fig.tight_layout(); fig.savefig(os.path.join(FIG, "coresident/interface_saving.png")); plt.close(fig)

# figure 2b: the worked example aes + nw: each accelerator without its interface, plus the one shared interface
fig, axs = plt.subplots(1, 2, figsize=(6.2, 3.2), sharey=True)
nw = next(c for c in cands["nw"] if c["v"] == "V3703")
for ax, av in zip(axs, ("V3301", "V3809")):
    a_ = next(c for c in cands["aes"] if c["v"] == av)
    x = range(len(RES))
    b1 = [100 * (nw["u"][k] - nw["i"][k]) for k in RES]
    b2 = [100 * (a_["u"][k] - a_["i"][k]) for k in RES]
    b3 = [100 * max(nw["i"][k], a_["i"][k]) for k in RES]
    ax.bar(x, b1, color="tab:gray", label="nw V3703 (no interface)")
    ax.bar(x, b2, bottom=b1, color="tab:blue", label="aes %s (no interface)" % av)
    ax.bar(x, b3, bottom=[p + q for p, q in zip(b1, b2)], color="white", edgecolor="black", hatch="//",
           label="one shared interface")
    s_ = co([nw, a_])["s"]
    ax.axhline(100 * s_, color="tab:red", ls="--", lw=1)
    ax.set_xticks(list(x)); ax.set_xticklabels(RES)
    ax.set_title("aes %s: s_set = %.1f %%" % (av, 100 * s_), fontsize=10)
    ax.legend(fontsize=6.5, loc="upper left"); ax.grid(axis="y", alpha=.3)
axs[0].set_ylabel("share of the device [%]"); axs[0].set_ylim(0, 32)
fig.tight_layout(); fig.savefig(os.path.join(FIG, "coresident/example_aes_nw.png")); plt.close(fig)

# ---------------------------------------------------------------- 2. reprogrammed
BITS = 24090592          # UG470 v1.10 Table 1-1, 7K70T
BUS, CCLK = 32, 100e6    # UG470 Table 2-1 Slave SelectMAP x32; DS182 v2.17 Table 71 FSCCK 100 MHz
T_LOAD = BITS / BUS / CCLK * 1e6        # us
CASES = {"A: T_cfg 0 (tables now)": (0.0, 0.0),
         "B: full bitstream load": (T_LOAD, 0.0),
         "C: B + 27 ms setup + 0.194 W": (T_LOAD + 27000.0, 0.194)}


def rp(members, Tc, Pov):
    s = max(c["s"] for c in members); k = len(members)
    P = statistics.fmean(c["P_st"] for c in members)
    e1 = sum(c["E_dyn"] + s * c["P_st"] * c["T"] for c in members)
    return dict(s=s, e1=e1, ec1=sum(c["E_cpu"] for c in members), E_conf=k * Tc * (s * P + Pov),
                t1=sum(c["T"] for c in members))


def r_star(m, a):
    emb = a * (A_CPU + m["s"] * A_DIE) / A_CPU
    if emb >= 1:
        return None
    Bud = (1 - emb) / (1 - a)
    den = Bud * m["ec1"] - m["e1"]
    if den <= 0:
        return None
    if m["E_conf"] == 0:
        return 1
    return max(1, math.floor(m["E_conf"] / den) + 1)


rows_rp = []
for case, (Tc, Pov) in CASES.items():
    for k in (1, 2, 3):
        for X in itertools.combinations(B, k):
            allc = [(comb, rp(comb, Tc, Pov)) for comb in itertools.product(*[cands[b] for b in X])]
            for a in ALPHAS:
                inf = lambda m: ncf(a, m["s"] * A_DIE, m["e1"], m["ec1"])[0]
                rs = lambda m: r_star(m, a)
                opt = min(allc, key=lambda t: (inf(t[1]), [c["v"] for c in t[0]]))
                okR = [t for t in allc if rs(t[1]) is not None]
                minR = min(okR, key=lambda t: (rs(t[1]), inf(t[1]))) if okR else opt
                for p, comb in (("naive (own NCF)", [own[(b, a)] for b in X]),
                                ("naive (own area)", [own_area[b] for b in X]),
                                ("min_ncf (R to infinity)", opt[0]), ("min_R", minR[0])):
                    m = rp(comb, Tc, Pov); R = rs(m)
                    rows_rp.append(dict(case=case, k=k, subset=" ".join(X), alpha=a, policy=p,
                                        variants=" ".join(c["v"] for c in comb), s_set=m["s"], NCF_inf=inf(m),
                                        E_conf_uJ=m["E_conf"], E_work_per_R_uJ=m["e1"], E_cpu_per_R_uJ=m["ec1"],
                                        R_star="never" if R is None else R))
write("reprogram_k1to3_all_designs.csv", rows_rp)

summ = []
for case in CASES:
    for a in ALPHAS:
        for k in (1, 2, 3):
            for p in ("naive (own NCF)", "naive (own area)", "min_R"):
                rr = [r for r in rows_rp if r["case"] == case and r["alpha"] == a and r["k"] == k and r["policy"] == p]
                Rs = [r["R_star"] for r in rr if r["R_star"] != "never"]
                summ.append(dict(case=case, alpha=a, k=k, policy=p, sets=len(rr), pay_back=len(Rs),
                                 R_star_min=min(Rs) if Rs else "never", R_star_median=statistics.median(Rs) if Rs else "never",
                                 R_star_max=max(Rs) if Rs else "never"))
write("reprogram_rstar_summary.csv", summ)

# figure 3: NCF as a function of R for one example set
EX = ("aes", "gemm", "spmv_ellpack")
fig, ax = plt.subplots(figsize=(6, 3.4))
Rv = [1, 2, 5, 10, 20, 50, 100, 200, 500, 1000, 2000, 5000, 10000, 100000]
comb = [own[(b, 0.5)] for b in EX]
for case, (Tc, Pov) in list(CASES.items())[1:]:
    m = rp(comb, Tc, Pov)
    ax.plot(Rv, [ncf(0.5, m["s"] * A_DIE, m["E_conf"] / R + m["e1"], m["ec1"])[0] for R in Rv], marker="o", ms=3,
            label=case.split(":")[0])
ax.axhline(1, color="k", lw=.8, ls="--")
ax.set_xscale("log"); ax.set_yscale("log")
ax.set_xlabel("R = runs of each benchmark per reconfiguration"); ax.set_ylabel("NCF_fw (alpha 0.5)")
ax.set_title("Reprogrammed: aes + gemm + spmv_ellpack")
ax.legend(title="case", fontsize=8); ax.grid(alpha=.3, which="both")
fig.tight_layout(); fig.savefig(os.path.join(FIG, "reprogram/ncf_vs_R.png")); plt.close(fig)

# figure 4: smallest R* per set size, case C, min_R vs naive
fig, ax = plt.subplots(figsize=(6, 3.4))
for p, mk in (("min_R", "o"), ("naive (own NCF)", "x")):
    for a, col in ((0.2, "tab:green"), (0.5, "tab:orange")):
        ys = []
        for k in (1, 2, 3):
            Rs = [r["R_star"] for r in rows_rp if r["case"].startswith("C") and r["alpha"] == a and r["k"] == k
                  and r["policy"] == p and r["R_star"] != "never"]
            ys.append(statistics.median(Rs) if Rs else float("nan"))
        ax.plot((1, 2, 3), ys, marker=mk, color=col, ls="-" if p == "min_R" else ":",
                label="%s, alpha %.1f" % ("min_R" if p == "min_R" else "naive", a))
ax.set_yscale("log"); ax.set_xticks((1, 2, 3))
ax.set_xlabel("benchmarks sharing the fabric (k)"); ax.set_ylabel("median R* over the sets")
ax.set_title("Reprogrammed, case C: runs needed to pay back")
ax.legend(fontsize=8); ax.grid(alpha=.3, which="both")
fig.tight_layout(); fig.savefig(os.path.join(FIG, "reprogram/rstar_by_k.png")); plt.close(fig)

# ---------------------------------------------------------------- 3. intermittent
rows_in = []
for r in single:
    if r["faster_than_cpu_e2e"] != "yes":
        continue
    A_n = float(r["A_fpga_mm2"]) / A_CPU; E_n = float(r["E_soc_uJ"]) / float(r["E_cpu_uJ"])
    P_n = E_n * float(r["T_cpu_us"]) / float(r["T_soc_us"])
    rows_in.append(dict(benchmark=r["benchmark"], variant=r["variant"], alpha=float(r["alpha"]), A_n=A_n, E_n=E_n,
                        P_n=P_n, fc_energy_ideal=num(r["fc_ideal"]), fc_energy_leaky=num(r["fc_leaky"]),
                        fc_power_ideal=num(r["fc_ideal_ft"])))
write("intermittent_fc.csv", [{k: ("never" if v is None else v) for k, v in r.items()} for r in rows_in])
summ = []
for a in ALPHAS:
    for b in B:
        rr = [r for r in rows_in if r["benchmark"] == b and r["alpha"] == a]
        fe = [r["fc_energy_ideal"] for r in rr if r["fc_energy_ideal"] is not None]
        fl = [r["fc_energy_leaky"] for r in rr if r["fc_energy_leaky"] is not None]
        fp = [r["fc_power_ideal"] for r in rr if r["fc_power_ideal"] is not None]
        summ.append(dict(alpha=a, benchmark=b, designs=len(rr), energy_ideal_min=min(fe) if fe else "never",
                         energy_ideal_max=max(fe) if fe else "never", energy_never=len(rr) - len(fe),
                         leaky_min=min(fl) if fl else "never", power_ideal_min=min(fp) if fp else "never",
                         power_never=len(rr) - len(fp)))
write("intermittent_fc_summary.csv", summ)

# figure 5: range of f_c over the designs of each benchmark, alpha 0.2 (energy basis, ideal)
fig, ax = plt.subplots(figsize=(6, 3.6))
for i, b in enumerate(B):
    fe = [100 * r["fc_energy_ideal"] for r in rows_in if r["benchmark"] == b and r["alpha"] == 0.2
          and r["fc_energy_ideal"] is not None]
    if fe:
        ax.plot([min(fe), max(fe)], [i, i], color="tab:blue", lw=4, solid_capstyle="butt")
        ax.plot(min(fe), i, "o", color="tab:blue", ms=4)
ax.set_yticks(range(len(B))); ax.set_yticklabels(B)
ax.set_xlabel("f_c [% of the runs on the FPGA], alpha 0.2"); ax.set_xscale("log")
ax.set_xticks([10, 20, 30, 50, 100]); ax.set_xticklabels(["10", "20", "30", "50", "100"]); ax.minorticks_off()
ax.set_title("Intermittent: least and most use needed (all designs)")
ax.grid(axis="x", alpha=.3, which="both")
fig.tight_layout(); fig.savefig(os.path.join(FIG, "intermittent/fc_range.png")); plt.close(fig)

# figure 6: energy basis vs power basis, alpha 0.2
fig, ax = plt.subplots(figsize=(5, 4))
pts = [(100 * r["fc_energy_ideal"], 100 * r["fc_power_ideal"]) for r in rows_in
       if r["alpha"] == 0.2 and r["fc_energy_ideal"] is not None and r["fc_power_ideal"] is not None]
ax.scatter(*zip(*pts), s=10)
lim = [min(min(p) for p in pts) * 0.8, 100]
ax.plot(lim, lim, "k--", lw=.8)
ax.set_xscale("log"); ax.set_yscale("log")
ax.set_xlabel("f_c, energy basis [%]"); ax.set_ylabel("f_c, power basis [%]")
ax.set_title("Same designs, two bases (alpha 0.2)")
ax.grid(alpha=.3, which="both")
fig.tight_layout(); fig.savefig(os.path.join(FIG, "intermittent/energy_vs_power_basis.png")); plt.close(fig)
print("designs %d, benchmarks %d, T_load %.1f us" % (sum(len(v) for v in cands.values()), len(B), T_LOAD))
