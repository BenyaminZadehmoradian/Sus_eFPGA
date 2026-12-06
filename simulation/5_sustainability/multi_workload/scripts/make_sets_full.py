#!/usr/bin/env python3
"""Sets of benchmarks on one FPGA, EXACT search over ALL designs (every subset of the 9 benchmarks, k = 1..9).

  ACCT=A python3 scripts/make_sets_full.py   (from the multi_workload folder; then the same with ACCT=B; reads
      ../data/single_design_ncf.csv, ../../3_fpga/implementation/data/implementation_results.csv,
      ../../3_fpga/design_space/data/selected_variants.csv; writes data/sets_full_<ACCT>.csv and ../data/multi_design_ncf_<ACCT>.csv)

Scenarios (formulas in 01_coresident.md and 02_reprogram.md):
  coresident          all resident, ONE active at a time (one data interface to the processor), one run each:
                      T = sum T_b; the m_axi + control interface is built once and shared:
                      s_set = max_r ( sum_b (u_b(r) - i_b(r)) + max_b i_b(r) )
  reprogram           one loaded at a time, reprogramming cost 0 (owner 2026-11-29: no board, T_cfg = 0)
  (all resident AND running together is not possible with one interface: owner 2026-11-29)
Interface resources i_b: Vivado utilization_hier of the routed design, instances read_port_m_axi_U, write_port_m_axi_U,
control_s_axi_U (data/interface_measured.csv); a design without a measurement gets the median of the measured ones.
Policies per subset x alpha (fixed work, fw):
  own            each benchmark its own lowest single-design NCF (judged alone)
  min_fabric     the smallest shared fabric (ties: lowest NCF)
  min_ncf        the lowest NCF of the set = the optimum (exact: branch and bound, or a threshold sweep for reprogram);
                 co-resident: only among assignments that fit on the chip (s_set <= 1, owner 2026-12-06); a set with no
                 such assignment gets the min_fabric assignment
Column fits = yes when s_set <= 1 (the set fits on the chip). Idle co-resident designs: leakage counted (s_set x P), no
dynamic power (assumption: their clock is gated).
  best_rule      the best of the 25 uniform rules R01..R25 (one DSE rule for every benchmark; viterbi has no rule pick,
                 so sets with viterbi have no row for it)
Per-kernel test (extra columns): each member judged on the SHARED fabric, with its own energy and the whole fabric area:
  NCF_b = a (A_cpu + A_set)/A_cpu + (1-a) E_b / E_cpu,b; worst_kernel_NCF = max over the members.
ACCT=A|B (required; the two SoC accounting modes, ../accounting_modes.md; owner 2026-12-06: only these two): the energy of every
design is E_soc_e2e_A_uJ / E_soc_e2e_B_uJ of ../data/single_design_ncf.csv, i.e. with the static energy that mode counts while
the FPGA runs (B: DRAM static; A: + the CPU's static without DRAM); it does not depend on the fabric, so it joins E_work.
Column NCF_fw of the outputs is the NCF of that mode.
Deterministic.
"""
import csv, itertools, os, re, statistics, sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))   # the multi_workload folder
DATA = os.path.join(HERE, "data")
UP = os.path.dirname(HERE)
RES = ("LUT", "FF", "BRAM", "DSP")
ALPHAS = (0.2, 0.5, 0.8)
ACCT = os.environ.get("ACCT", "")
if ACCT not in ("A", "B"):
    sys.exit("set ACCT=A or ACCT=B (the two SoC accounting modes)")
SFX = "_" + ACCT
single = list(csv.DictReader(open(os.path.join(UP, "data", "single_design_ncf.csv"))))
impl = {(r["benchmark"], r["variant"]): r for r in csv.DictReader(open(os.path.join(UP, "..", "3_fpga", "implementation", "data", "implementation_results.csv")))}
A_CPU = float(single[0]["A_cpu_mm2"]); A_DIE = float(single[0]["A_die_mm2"]); C = A_DIE / A_CPU
cands = {}
for r in single:
    if r["alpha"] != "0.200000" or r["faster_than_cpu_e2e"] != "yes":
        continue
    i = impl[(r["benchmark"], r["variant"])]
    # end to end (owner 2026-11-30): see make_multi_workload.py
    s = float(i["u_max_pct"]) / 100; P = float(i["P_fpga_static_W"])
    T, E = float(r["T_soc_e2e_us"]), float(r["E_soc_e2e_%s_uJ" % ACCT])
    cands.setdefault(r["benchmark"], []).append(dict(
        b=r["benchmark"], v=r["variant"], u=tuple(float(i[k + "_pct"]) / 100 for k in RES), s=s, T=T, Ed=E - s * P * T,
        P=P, E=E, Ec=float(r["E_cpu_e2e_total_uJ"]), Tc=float(r["T_cpu_e2e_us"])))
IFC = {(r["benchmark"], r["variant"]): r for r in csv.DictReader(open(os.path.join(DATA, "interface_measured.csv")))}
_med = {k: statistics.median(float(r[k]) for r in IFC.values()) for k in ("LUT", "FF", "BRAM18", "DSP")}
for b in cands:
    for c in cands[b]:
        i = impl[(c["b"], c["v"])]; m = IFC.get((c["b"], c["v"]))
        src = {k: float(m[k]) if m else _med[k] for k in _med}
        # interface share of the device, per resource (BRAM column of the table = RAMB36 = 2 x BRAM18)
        c["i"] = (src["LUT"] / float(i["LUT_available"]), src["FF"] / float(i["FF_available"]),
                  src["BRAM18"] / 2 / float(i["BRAM_available"]), src["DSP"] / float(i["DSP_available"]))
        c["i_measured"] = bool(m)
        c["x"] = tuple(c["u"][k] - c["i"][k] for k in range(4))
B = sorted(cands)
for b in B:
    cands[b].sort(key=lambda c: (c["s"], c["v"]))
rules = {}
for r in csv.DictReader(open(os.path.join(UP, "..", "3_fpga", "design_space", "data", "selected_variants.csv"))):
    for m in re.finditer(r"\b(R\d+)\b", r["rules"]):
        if int(m.group(1)[1:]) <= 25:
            rules.setdefault(m.group(1), {})[r["benchmark"]] = r["variant"]
byv = {(c["b"], c["v"]): c for b in B for c in cands[b]}


def vec(sc, c):
    """The resource vector of one design that is summed over the set (the interface is added once, see ifc)."""
    return c["x"] if sc == "coresident" else c["u"]


def ifc(sc, mem):
    return [max(c["i"][k] for c in mem) if sc == "coresident" else 0.0 for k in range(4)]


def fabric(sc, mem):
    if sc == "reprogram":
        return max(c["s"] for c in mem)
    J = ifc(sc, mem)
    return max(sum(vec(sc, c)[k] for c in mem) + J[k] for k in range(4))


def ev(sc, mem):
    """s, E (uJ), E_cpu (uJ), T (us), T_cpu (us) of one assignment; one run of each benchmark, one after another."""
    s = fabric(sc, mem)
    T = sum(c["T"] for c in mem)
    if sc == "reprogram":
        E = sum(c["Ed"] + s * c["P"] * c["T"] for c in mem)
    else:
        E = sum(c["Ed"] for c in mem) + s * max(c["P"] for c in mem) * T   # owner 2026-12-01: largest P of the members (was the mean)
    return s, E, sum(c["Ec"] for c in mem), T, sum(c["Tc"] for c in mem)


def ncf(a, s, E, Ec):
    return a * (1 + s * C) + (1 - a) * E / Ec


def per_kernel(sc, a, mem, s):
    out = []
    P = max(c["P"] for c in mem)   # owner 2026-12-01: largest P (was the mean)
    for c in mem:
        Eb = c["Ed"] + s * (c["P"] if sc == "reprogram" else P) * c["T"]
        out.append(ncf(a, s, Eb, c["Ec"]))
    return max(out)


def _key(d):
    return (d["u"], d["i"], d["Ed"], d["T"], d["P"])


def _dominated(c, l):
    return any(d is not c and _key(d) != _key(c) and all(d["u"][k] <= c["u"][k] and d["i"][k] <= c["i"][k]
               and d["x"][k] <= c["x"][k] for k in range(4))
               and d["Ed"] <= c["Ed"] and d["T"] <= c["T"] and d["P"] <= c["P"] for d in l)


# a design that another design of the same benchmark beats (or equals) in every resource, E_dyn, T and P can never be
# needed by the optimum: dropping it keeps the search exact and makes it ~10x smaller
DC = {}
for b in B:
    DC[b] = []
    for c in cands[b]:
        if _dominated(c, cands[b]):
            continue
        if any(_key(d) == _key(c) for d in DC[b]):
            continue
        DC[b].append(c)


def val(sc, a, mem):
    s, E, Ec, _, _ = ev(sc, mem)
    return ncf(a, s, E, Ec)


def local(sc, a, X, start, smax=None):
    """Coordinate descent from a start assignment (only to get a good first bound for the exact search)."""
    cur = list(start); v = val(sc, a, cur); imp = True
    while imp:
        imp = False
        for i, b in enumerate(X):
            for c in DC[b]:
                t = cur[:i] + [c] + cur[i + 1:]
                if smax is not None and ev(sc, t)[0] > smax + 1e-12:
                    continue
                w = val(sc, a, t)
                if w < v - 1e-12:
                    cur, v, imp = t, w, True
    return v, cur


def bnb(sc, X, a, inc, smax=None):
    """Exact minimum of the set NCF over every assignment of designs to the benchmarks X (fixed work), optionally
    only among assignments with s <= smax. Depth-first branch and bound; the bound takes, for the benchmarks not yet
    chosen, each one's smallest summed resource of every kind, smallest E_work and T and the smallest P of all designs;
    the shared interface term is bounded by the largest interface chosen so far (it can only grow)."""
    L = [DC[b] for b in X]
    order = sorted(range(len(X)), key=lambda i: -max(max(c["u"]) for c in L[i]))
    L = [L[i] for i in order]
    n = len(L); Ec_fix = sum(l[0]["Ec"] for l in L)
    L = [sorted(l, key=lambda c: (a * C * c["s"] + (1 - a) * (c["Ed"] + c["s"] * c["P"] * c["T"]) / Ec_fix, c["v"]))
         for l in L]
    Pmin = min(c["P"] for l in L for c in l)
    minx = [[min(vec(sc, c)[k] for c in l) for k in range(4)] for l in L]
    minEd = [min(c["Ed"] for c in l) for l in L]
    minT = [min(c["T"] for c in l) for l in L]
    sufx = [[sum(minx[j][k] for j in range(i, n)) for k in range(4)] for i in range(n + 1)]
    sufEd = [sum(minEd[i:]) for i in range(n + 1)]
    sufT = [sum(minT[i:]) for i in range(n + 1)]
    best = [inc[0], inc[1]]
    shared = sc == "coresident"

    def rec(i, ch, x, im, Ed, T):
        if i == n:
            v = val(sc, a, ch)
            if v < best[0] - 1e-12:
                best[0], best[1] = v, list(ch)
            return
        for c in L[i]:
            x2 = [x[k] + vec(sc, c)[k] for k in range(4)]
            im2 = [max(im[k], c["i"][k]) for k in range(4)] if shared else im
            s = max(x2[k] + sufx[i + 1][k] + im2[k] for k in range(4))
            if smax is not None and s > smax + 1e-12:
                continue
            T2 = T + c["T"]; Ed2 = Ed + c["Ed"]
            lb = ncf(a, s, Ed2 + sufEd[i + 1] + s * Pmin * (T2 + sufT[i + 1]), Ec_fix)
            if lb > best[0] - 1e-12:
                continue
            rec(i + 1, ch + [c], x2, im2, Ed2, T2)

    rec(0, [], [0.0] * 4, [0.0] * 4, 0.0, 0.0)
    m = {c["b"]: c for c in best[1]}
    return [m[b] for b in X]


def min_fabric(sc, X):
    """Smallest s of the set (exact branch and bound on s alone)."""
    if sc == "reprogram":
        return max(min(c["s"] for c in DC[b]) for b in X)
    L = sorted((DC[b] for b in X), key=lambda l: -max(max(c["u"]) for c in l))
    L = [sorted(l, key=lambda c: c["s"]) for l in L]
    n = len(L); shared = sc == "coresident"
    minx = [[min(vec(sc, c)[k] for c in l) for k in range(4)] for l in L]
    suf = [[sum(minx[j][k] for j in range(i, n)) for k in range(4)] for i in range(n + 1)]
    best = [fabric(sc, [l[0] for l in L])]

    def rec(i, x, im):
        if i == n:
            best[0] = min(best[0], max(x[k] + im[k] for k in range(4))); return
        for c in L[i]:
            x2 = [x[k] + vec(sc, c)[k] for k in range(4)]
            im2 = [max(im[k], c["i"][k]) for k in range(4)] if shared else im
            if max(x2[k] + suf[i + 1][k] + im2[k] for k in range(4)) >= best[0] - 1e-12:
                continue
            rec(i + 1, x2, im2)
    rec(0, [0.0] * 4, [0.0] * 4)
    return best[0]


def min_ncf_at_fabric(sc, X, a, smax):
    """Lowest NCF among the assignments whose s is the minimum (ties of min_fabric)."""
    if sc == "reprogram":
        mem = [min((c for c in DC[b] if c["s"] <= smax + 1e-12), key=lambda c: (c["Ed"] + smax * c["P"] * c["T"], c["v"]))
               for b in X]
        return mem
    start = [min(DC[b], key=lambda c: c["s"]) for b in X]
    inc = (float("inf"), start)
    return bnb(sc, X, a, inc, smax=smax)


def reprogram_opt(X, a):
    """Exact optimum for reprogramming: for every threshold S (a design's s), each benchmark independently takes the
    design with s <= S that minimises E_dyn + S P T (the set's CPU energy is fixed); the best threshold is the optimum."""
    Ec = sum(cands[b][0]["Ec"] for b in X)
    best = None
    for S in sorted({c["s"] for b in X for c in DC[b]}):
        mem = []
        for b in X:
            ok = [c for c in DC[b] if c["s"] <= S + 1e-12]
            if not ok:
                break
            mem.append(min(ok, key=lambda c: (c["Ed"] + S * c["P"] * c["T"], c["v"])))
        else:
            s, E, _, _, _ = ev("reprogram", mem)
            v = ncf(a, s, E, Ec)
            if best is None or v < best[0] - 1e-12:
                best = (v, mem)
    return best[1]


SMAX = 1.0   # owner 2026-12-06: a co-resident set fits on the chip only if s_set <= 1 (column fits)
own = {(b, a): min(cands[b], key=lambda c: (ncf(a, c["s"], c["E"], c["Ec"]), c["v"])) for b in B for a in ALPHAS}
rows = []
SC = ("coresident", "reprogram")
for k in range(1, len(B) + 1):
    for X in itertools.combinations(B, k):
        for sc in SC:
            sf = min_fabric(sc, X)
            for a in ALPHAS:
                pol = {"own": [own[(b, a)] for b in X]}
                o = pol["own"]; s0, E0, Ec0, _, _ = ev(sc, o)
                pol["min_fabric"] = min_ncf_at_fabric(sc, X, a, sf)
                if sc == "reprogram":
                    pol["min_ncf"] = reprogram_opt(X, a)
                elif sf > SMAX + 1e-12:
                    # owner 2026-12-06: no assignment of this set fits on the chip; the optimum is reported as the
                    # smallest-fabric assignment, marked fits = no
                    pol["min_ncf"] = pol["min_fabric"]
                else:
                    # owner 2026-12-06: the optimum only among assignments that fit (s_set <= 1); start from the
                    # smallest-fabric assignment (fits) and, when it fits, the 'own' assignment
                    starts = [pol["min_fabric"]] + ([o] if s0 <= SMAX + 1e-12 else [])
                    inc = min((local(sc, a, X, st, smax=SMAX) for st in starts), key=lambda z: z[0])
                    pol["min_ncf"] = bnb(sc, X, a, inc, smax=SMAX)
                best_rule = None
                for R in sorted(rules, key=lambda x: int(x[1:])):
                    if all(b in rules[R] and (b, rules[R][b]) in byv for b in X):
                        mem = [byv[(b, rules[R][b])] for b in X]
                        s_, E_, Ec_, _, _ = ev(sc, mem); v = ncf(a, s_, E_, Ec_)
                        if best_rule is None or v < best_rule[0] - 1e-12:
                            best_rule = (v, R, mem)
                if best_rule:
                    pol["best_rule"] = best_rule[2]
                opt = ncf(a, *[ev(sc, pol["min_ncf"])[i] for i in (0, 1, 2)])
                for p, mem in pol.items():
                    s, E, Ec, T, Tc = ev(sc, mem); v = ncf(a, s, E, Ec)
                    rows.append(dict(scenario=sc, k=k, subset=" ".join(X), alpha=a, policy=p,
                                     fits="yes" if s <= SMAX + 1e-12 else "no",
                                     rule=best_rule[1] if p == "best_rule" else "",
                                     variants=" ".join(c["v"] for c in mem), s_set=s, A_fpga_mm2=s * A_DIE,
                                     embodied=a * (1 + s * C), operational=(1 - a) * E / Ec, NCF_fw=v,
                                     gap_pct=100 * (v / opt - 1), NCF_ft=a * (1 + s * C) + (1 - a) * (E / T) / (Ec / Tc),
                                     worst_kernel_NCF=per_kernel(sc, a, mem, s), E_soc_e2e_total_uJ=E, T_soc_e2e_us=T,
                                     E_cpu_e2e_total_uJ=Ec, T_cpu_e2e_us=Tc))
    print("k=%d done" % k, file=sys.stderr)

with open(os.path.join(DATA, "sets_full%s.csv" % SFX), "w", newline="") as f:
    w = csv.DictWriter(f, list(rows[0]), lineterminator="\n"); w.writeheader()
    for r in rows:
        w.writerow({k_: ("%.6g" % v if isinstance(v, float) else v) for k_, v in r.items()})

# ../data/multi_design_ncf.csv (owner 2026-11-29 19:19: the Sus table of benchmark sets = this exact search over EVERY design,
# with the current models; it replaces the earlier limited search of sus_sustain_tables.py). One row per set x scenario
# x alpha x policy, fixed-work NCF (NCF_fw) and fixed-time NCF (NCF_ft) of the same assignment.
MD = ("scenario", "k", "subset", "alpha", "policy", "rule", "variants", "s_set", "fits", "A_fpga_mm2", "A_cpu_mm2", "A_die_mm2",
      "E_soc_e2e_total_uJ", "T_soc_e2e_us", "E_cpu_e2e_total_uJ", "T_cpu_e2e_us", "embodied", "operational", "NCF_fw", "NCF_ft", "gap_pct",
      "worst_kernel_NCF", "part")
PART = single[0]["part"]
with open(os.path.join(UP, "data", "multi_design_ncf%s.csv" % SFX), "w", newline="") as f:
    w = csv.DictWriter(f, MD, lineterminator="\n"); w.writeheader()
    for r in rows:
        d = dict(r, A_cpu_mm2=A_CPU, A_die_mm2=A_DIE, part=PART)
        w.writerow({k_: ("%.6g" % d[k_] if isinstance(d[k_], float) else d[k_]) for k_ in MD})
