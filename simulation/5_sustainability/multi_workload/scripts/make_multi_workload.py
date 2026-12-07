#!/usr/bin/env python3
"""Review of the three multi-workload scenarios (co-resident, reprogrammed, intermittent) on the designs of this repository.

  ACCT=A python3 scripts/make_multi_workload.py     (from the multi_workload folder; then the same with ACCT=B; reads
      ../data/single_design_ncf.csv, ../../3_fpga/implementation/data/implementation_results.csv)

ACCT = the SoC accounting mode (required; owner 2026-12-06: only the two modes A and B, ../accounting_modes.md): the energy
of a design is E_soc_e2e_A_uJ or E_soc_e2e_B_uJ (DRAM static while the FPGA runs, A also the CPU's static without DRAM).
Writes data/*_<ACCT>.csv and figures/ (mode figures end in _<ACCT>). Every number comes from the two csv files above.
Deterministic: the same inputs give the same files.
"""
import csv, itertools, math, os, statistics, sys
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
ACCT = os.environ.get("ACCT", "")
if ACCT not in ("A", "B"):
    sys.exit("set ACCT=A or ACCT=B (the two SoC accounting modes)")
plt.rcParams.update({"font.size": 10, "svg.hashsalt": "sus", "figure.dpi": 150})


def num(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


# ---------------------------------------------------------------- designs
single = list(csv.DictReader(open(os.path.join(UP, "data", "single_design_ncf.csv"))))
impl = {(r["benchmark"], r["variant"]): r for r in csv.DictReader(open(os.path.join(UP, "..", "3_fpga", "implementation", "data", "implementation_results.csv")))}
A_CPU = float(single[0]["A_cpu_mm2"]); A_DIE = float(single[0]["A_die_mm2"])
cands = {}
for r in single:
    if r["alpha"] != "0.200000" or r["faster_than_cpu_e2e"] != "yes":
        continue
    i = impl[(r["benchmark"], r["variant"])]
    # end to end (owner 2026-11-30): energy and time of a run include the CPU reading the result (from DRAM on the SoC,
    # from its cache on the CPU alone) and the eFPGA leaking during that read; read from ../data/single_design_ncf.csv
    s = float(i["u_max_pct"]) / 100; P = float(i["P_fpga_static_W"])
    T, E = float(r["T_soc_e2e_us"]), float(r["E_soc_e2e_%s_uJ" % ACCT])
    cands.setdefault(r["benchmark"], []).append(dict(
        b=r["benchmark"], v=r["variant"], u={k: float(i[k + "_pct"]) / 100 for k in RES}, s=s, T=T, E=E,
        E_dyn=E - s * P * T,
        P_st=P, E_cpu=float(r["E_cpu_e2e_total_uJ"]), T_cpu=float(r["T_cpu_e2e_us"])))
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


# check: the single-design NCF of this script = the one in ../data/single_design_ncf.csv
worst = 0.0
for r in single:
    if r["faster_than_cpu_e2e"] != "yes":
        continue
    c = next(x for x in cands[r["benchmark"]] if x["v"] == r["variant"])
    worst = max(worst, abs(ncf(float(r["alpha"]), c["s"] * A_DIE, c["E"], c["E_cpu"])[0] - float(r["NCF_fw_" + ACCT])))
assert worst < 1e-4, worst   # the table keeps 4 decimals
own = {(b, a): min(cands[b], key=lambda c: (ncf(a, c["s"] * A_DIE, c["E"], c["E_cpu"])[0], c["v"])) for b in B for a in ALPHAS}
own_area = {b: min(cands[b], key=lambda c: (c["s"], c["v"])) for b in B}


def write(name, rows):
    with open(os.path.join(DATA, name.replace(".csv", "_%s.csv" % ACCT)), "w", newline="") as f:
        w = csv.DictWriter(f, list(rows[0]), lineterminator="\n")
        w.writeheader()
        for r in rows:
            w.writerow({k: ("%.6g" % v if isinstance(v, float) else v) for k, v in r.items()})


# ---------------------------------------------------------------- 1. co-resident
def co(members):
    """All accelerators resident, ONE used at a time, one run of each. The project builds ONE interface (m_axi read +
    write + AXI-Lite) for all of them: s = max_r ( sum_b (u_b - i_b) + max_b i_b )."""
    s = max(sum(c["u"][k] - c["i"][k] for c in members) + max(c["i"][k] for c in members) for k in RES)
    T = sum(c["T"] for c in members)
    P = max(c["P_st"] for c in members)   # owner 2026-12-01: largest P (was the mean)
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
                                    s_set=m["s"], A_fpga_mm2=m["s"] * A_DIE, T_set_us=m["T"], E_soc_e2e_total_uJ=m["E"],
                                    static_share_of_E_soc=m["E_static"] / m["E"], E_cpu_e2e_total_uJ=m["E_cpu"], embodied=emb,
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

# figure 1 (policy gap, k = 2 and 3) removed (owner 2026-11-29 19:30): no data beyond the table above it

# figure 2b: the worked example aes + nw: each accelerator without its interface, plus the one shared interface
fig, axs = plt.subplots(1, 2, figsize=(6.2, 3.2), sharey=True)
# 2026-12-07: own choice (best of each alone at alpha 0.2, B) vs the optimum of the pair (sets_full_B.csv)
for ax, (av, nv) in zip(axs, (("V3301", "V4600"), ("V4409", "V4401"))):
    a_ = next(c for c in cands["aes"] if c["v"] == av)
    nw = next(c for c in cands["nw"] if c["v"] == nv)
    x = range(len(RES))
    b1 = [100 * (nw["u"][k] - nw["i"][k]) for k in RES]
    b2 = [100 * (a_["u"][k] - a_["i"][k]) for k in RES]
    b3 = [100 * max(nw["i"][k], a_["i"][k]) for k in RES]
    ax.bar(x, b1, color="tab:gray", label="nw %s (no interface)" % nv)
    ax.bar(x, b2, bottom=b1, color="tab:blue", label="aes %s (no interface)" % av)
    ax.bar(x, b3, bottom=[p + q for p, q in zip(b1, b2)], color="white", edgecolor="black", hatch="//",
           label="one shared interface")
    s_ = co([nw, a_])["s"]
    ax.axhline(100 * s_, color="tab:red", ls="--", lw=1)
    ax.set_xticks(list(x)); ax.set_xticklabels(RES)
    ax.set_title("aes %s + nw %s: s_set = %.1f %%" % (av, nv, 100 * s_), fontsize=9)
    ax.legend(fontsize=6.5, loc="upper left"); ax.grid(axis="y", alpha=.3)
axs[0].set_ylabel("share of the device [%]"); axs[0].set_ylim(0, 32)
fig.tight_layout(); fig.savefig(os.path.join(FIG, "coresident/example_aes_nw.png")); plt.close(fig)

# ---------------------------------------------------------------- 2. reprogrammed
# owner 2026-11-29: reprogramming costs nothing (time, power and energy 0: no board to measure it);
# the earlier sensitivity case with the full xc7k70t bitstream (and R*, the runs to pay it back) was removed (19:52).


def rp(members):
    s = max(c["s"] for c in members)
    e1 = sum(c["E_dyn"] + s * c["P_st"] * c["T"] for c in members)
    return dict(s=s, e1=e1, ec1=sum(c["E_cpu"] for c in members))


rows_rp = []
for k in (1, 2, 3):
    for X in itertools.combinations(B, k):
        allc = [(comb, rp(comb)) for comb in itertools.product(*[cands[b] for b in X])]
        for a in ALPHAS:
            f = lambda m: ncf(a, m["s"] * A_DIE, m["e1"], m["ec1"])[0]
            opt = min(allc, key=lambda t: (f(t[1]), [c["v"] for c in t[0]]))
            for p, comb in (("naive (own NCF)", [own[(b, a)] for b in X]),
                            ("naive (own area)", [own_area[b] for b in X]),
                            ("min_ncf", opt[0])):
                m = rp(comb)
                rows_rp.append(dict(k=k, subset=" ".join(X), alpha=a, policy=p,
                                    variants=" ".join(c["v"] for c in comb), s_set=m["s"], NCF=f(m),
                                    E_soc_e2e_per_round_uJ=m["e1"], E_cpu_e2e_per_round_uJ=m["ec1"]))
write("reprogram_k1to3_all_designs.csv", rows_rp)

# ---------------------------------------------------------------- 3. intermittent
rows_in = []
for r in single:
    if r["faster_than_cpu_e2e"] != "yes":
        continue
    A_n = float(r["A_fpga_mm2"]) / A_CPU; E_n = float(r["E_soc_e2e_%s_uJ" % ACCT]) / float(r["E_cpu_e2e_total_uJ"])
    P_n = E_n * float(r["T_cpu_e2e_us"]) / float(r["T_soc_e2e_us"])
    rows_in.append(dict(benchmark=r["benchmark"], variant=r["variant"], alpha=float(r["alpha"]), A_n=A_n, E_n=E_n,
                        P_n=P_n, fc_energy_ideal=num(r["fc_ideal_" + ACCT]), fc_energy_leaky=num(r["fc_leaky_" + ACCT]),
                        fc_power_ideal=num(r["fc_ideal_ft_" + ACCT])))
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
ax.set_title("Intermittent, SoC %s: least and most use needed (all designs)" % ACCT)
ax.grid(axis="x", alpha=.3, which="both")
fig.tight_layout(); fig.savefig(os.path.join(FIG, "intermittent/fc_range_%s.png" % ACCT)); plt.close(fig)

# figure 6: energy basis vs power basis, alpha 0.2
fig, ax = plt.subplots(figsize=(5, 4))
pts = [(100 * r["fc_energy_ideal"], 100 * r["fc_power_ideal"]) for r in rows_in
       if r["alpha"] == 0.2 and r["fc_energy_ideal"] is not None and r["fc_power_ideal"] is not None]
ax.scatter(*zip(*pts), s=10)
lim = [min(min(p) for p in pts) * 0.8, 100]
ax.plot(lim, lim, "k--", lw=.8)
ax.set_xscale("log"); ax.set_yscale("log")
ax.set_xlabel("f_c, energy basis [%]"); ax.set_ylabel("f_c, power basis [%]")
ax.set_title("SoC %s: same designs, two bases (alpha 0.2)" % ACCT)
ax.grid(alpha=.3, which="both")
fig.tight_layout(); fig.savefig(os.path.join(FIG, "intermittent/energy_vs_power_basis_%s.png" % ACCT)); plt.close(fig)
print("SoC %s: designs %d, benchmarks %d" % (ACCT, sum(len(v) for v in cands.values()), len(B)))
