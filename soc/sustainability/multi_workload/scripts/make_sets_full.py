#!/usr/bin/env python3
"""Sets of benchmarks on one FPGA, EXACT search over ALL designs (every subset of the 9 benchmarks, k = 1..9).

  python3 scripts/make_sets_full.py          (from the multi_workload folder; reads ../single_design_ncf.csv, ../implementation_results.csv,
                                      ../../fpga_designs/selected_variants.csv)

Scenarios (formulas in 01_coresident.md and 02_reprogram.md):
  co_concurrent  all resident, all start together, one run each         T = max T_b
  co_serial      all resident, one active at a time, one run each       T = sum T_b
  co_busy        all resident, all busy all the time (steady rates)     per second of the window
  reprogram      one loaded at a time, reprogramming cost 0 (owner 2026-11-29: no board, T_cfg = 0)
Policies per subset x alpha (fixed work, fw):
  own            each benchmark its own lowest single-design NCF (judged alone)
  min_fabric     the smallest shared fabric (ties: lowest NCF)
  min_ncf        the lowest NCF of the set = the optimum (exact: branch and bound, or a threshold sweep for reprogram)
  best_rule      the best of the 25 uniform rules R01..R25 (one DSE rule for every benchmark; viterbi has no rule pick,
                 so sets with viterbi have no row for it)
Per-kernel test (extra columns): each member judged on the SHARED fabric, with its own energy and the whole fabric area:
  NCF_b = a (A_cpu + A_set)/A_cpu + (1-a) E_b / E_cpu,b; worst_kernel_NCF = max over the members.
Deterministic.
"""
import csv, itertools, os, re, statistics, sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))   # the multi_workload folder
DATA = os.path.join(HERE, "data")
UP = os.path.dirname(HERE)
RES = ("LUT", "FF", "BRAM", "DSP")
ALPHAS = (0.2, 0.5, 0.8)
single = list(csv.DictReader(open(os.path.join(UP, "single_design_ncf.csv"))))
impl = {(r["benchmark"], r["variant"]): r for r in csv.DictReader(open(os.path.join(UP, "implementation_results.csv")))}
A_CPU = float(single[0]["A_cpu_mm2"]); A_DIE = float(single[0]["A_die_mm2"]); C = A_DIE / A_CPU
cands = {}
for r in single:
    if r["alpha"] != "0.200000" or r["faster_than_cpu_e2e"] != "yes":
        continue
    i = impl[(r["benchmark"], r["variant"])]
    s = float(i["u_max_pct"]) / 100; T = float(i["T_soc_us"]); E = float(i["E_soc_low_uJ"])
    cands.setdefault(r["benchmark"], []).append(dict(
        b=r["benchmark"], v=r["variant"], u=tuple(float(i[k + "_pct"]) / 100 for k in RES), s=s, T=T, Ed=float(i["E_fpga_dyn_uJ"]) + float(i["E_mem_sniper_fork_uJ"]),
        P=float(i["P_PL_static_device_W"]), E=E, Ec=float(i["E_cpu_total_uJ"]), Tc=float(i["T_cpu_us"])))
B = sorted(cands)
for b in B:
    cands[b].sort(key=lambda c: (c["s"], c["v"]))
rules = {}
for r in csv.DictReader(open(os.path.join(UP, "..", "fpga_designs", "selected_variants.csv"))):
    for m in re.finditer(r"\b(R\d+)\b", r["rules"]):
        if int(m.group(1)[1:]) <= 25:
            rules.setdefault(m.group(1), {})[r["benchmark"]] = r["variant"]
byv = {(c["b"], c["v"]): c for b in B for c in cands[b]}


def ev(sc, mem):
    """s, E (uJ), E_cpu (uJ), T (us), T_cpu (us) of one assignment."""
    s = max(sum(c["u"][k] for c in mem) for k in range(4))
    if sc == "reprogram":
        s = max(c["s"] for c in mem)
        return s, sum(c["Ed"] + s * c["P"] * c["T"] for c in mem), sum(c["Ec"] for c in mem), \
            sum(c["T"] for c in mem), sum(c["Tc"] for c in mem)
    P = statistics.fmean(c["P"] for c in mem)
    if sc == "co_concurrent":
        T = max(c["T"] for c in mem)
        return s, sum(c["Ed"] for c in mem) + s * P * T, sum(c["Ec"] for c in mem), T, sum(c["Tc"] for c in mem)
    if sc == "co_serial":
        T = sum(c["T"] for c in mem)
        return s, sum(c["Ed"] for c in mem) + s * P * T, sum(c["Ec"] for c in mem), T, sum(c["Tc"] for c in mem)
    # co_busy: per 1 us of the window every accelerator runs 1/T_b times; the CPU does the same work
    return s, sum(c["Ed"] / c["T"] for c in mem) + s * P, sum(c["Ec"] / c["T"] for c in mem), 1.0, \
        sum(c["Tc"] / c["T"] for c in mem)


def ncf(a, s, E, Ec):
    return a * (1 + s * C) + (1 - a) * E / Ec


def per_kernel(sc, a, mem, s):
    out = []
    P = statistics.fmean(c["P"] for c in mem)
    for c in mem:
        Eb = c["Ed"] + s * (c["P"] if sc == "reprogram" else P) * c["T"]
        out.append(ncf(a, s, Eb, c["Ec"]))
    return max(out)


def _dominated(c, l):
    key = lambda d: (d["u"], d["Ed"], d["T"], d["P"])
    return any(d is not c and key(d) != key(c) and all(d["u"][k] <= c["u"][k] for k in range(4))
               and d["Ed"] <= c["Ed"] and d["T"] <= c["T"] and d["P"] <= c["P"] for d in l)


# a design that another design of the same benchmark beats (or equals) in every resource, E_dyn, T and P can never be
# needed by the optimum: dropping it keeps the search exact and makes it ~10x smaller
DC = {}
for b in B:
    DC[b] = []
    for c in cands[b]:
        if _dominated(c, cands[b]):
            continue
        if any((d["u"], d["Ed"], d["T"], d["P"]) == (c["u"], c["Ed"], c["T"], c["P"]) for d in DC[b]):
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
    chosen, each one's smallest resource of every kind, smallest E_dyn and T and the smallest P of all designs."""
    L = [DC[b] for b in X]
    order = sorted(range(len(X)), key=lambda i: -max(max(c["u"]) for c in L[i]))
    L = [L[i] for i in order]
    n = len(L); Ec_fix = sum(l[0]["Ec"] for l in L)
    L = [sorted(l, key=lambda c: (a * C * c["s"] + (1 - a) * (c["Ed"] + c["s"] * c["P"] * c["T"]) / Ec_fix, c["v"]))
         for l in L]
    Pmin = min(c["P"] for l in L for c in l)
    minu = [[min(c["u"][k] for c in l) for k in range(4)] for l in L]
    minEd = [min(c["Ed"] for c in l) for l in L]
    minEdT = [min(c["Ed"] / c["T"] for c in l) for l in L]
    minT = [min(c["T"] for c in l) for l in L]
    maxEcT = [max(c["Ec"] / c["T"] for c in l) for l in L]
    sufu = [[sum(minu[j][k] for j in range(i, n)) for k in range(4)] for i in range(n + 1)]
    sufEd = [sum(minEd[i:]) for i in range(n + 1)]
    sufEdT = [sum(minEdT[i:]) for i in range(n + 1)]
    sufT = [sum(minT[i:]) for i in range(n + 1)]
    sufmaxT = [max(minT[i:]) if i < n else 0 for i in range(n + 1)]
    sufEcT = [sum(maxEcT[i:]) for i in range(n + 1)]
    best = [inc[0], inc[1]]

    def rec(i, ch, u, Ed, T, EdT, EcT):
        if i == n:
            v = val(sc, a, ch)
            if v < best[0] - 1e-12:
                best[0], best[1] = v, list(ch)
            return
        for c in L[i]:
            u2 = [u[k] + c["u"][k] for k in range(4)]
            s = max(u2[k] + sufu[i + 1][k] for k in range(4))
            if smax is not None and s > smax + 1e-12:
                continue
            T2 = max(T, c["T"]) if sc == "co_concurrent" else T + c["T"]
            Ed2 = Ed + c["Ed"]; EdT2 = EdT + c["Ed"] / c["T"]; EcT2 = EcT + c["Ec"] / c["T"]
            if sc == "co_concurrent":
                lb = ncf(a, s, Ed2 + sufEd[i + 1] + s * Pmin * max(T2, sufmaxT[i + 1]), Ec_fix)
            elif sc == "co_serial":
                lb = ncf(a, s, Ed2 + sufEd[i + 1] + s * Pmin * (T2 + sufT[i + 1]), Ec_fix)
            else:
                lb = ncf(a, s, EdT2 + sufEdT[i + 1] + s * Pmin, EcT2 + sufEcT[i + 1])
            if lb > best[0] - 1e-12:
                continue
            rec(i + 1, ch + [c], u2, Ed2, T2, EdT2, EcT2)

    rec(0, [], [0.0] * 4, 0.0, 0.0, 0.0, 0.0)
    # back to the order of X
    m = {c["b"]: c for c in best[1]}
    return [m[b] for b in X]


def min_fabric(sc, X):
    """Smallest s of the set (exact branch and bound on s alone)."""
    if sc == "reprogram":
        return max(min(c["s"] for c in DC[b]) for b in X)
    L = sorted((DC[b] for b in X), key=lambda l: -max(max(c["u"]) for c in l))
    L = [sorted(l, key=lambda c: c["s"]) for l in L]
    n = len(L)
    minu = [[min(c["u"][k] for c in l) for k in range(4)] for l in L]
    suf = [[sum(minu[j][k] for j in range(i, n)) for k in range(4)] for i in range(n + 1)]
    best = [max(sum(l[0]["u"][k] for l in L) for k in range(4))]

    def rec(i, u):
        if i == n:
            best[0] = min(best[0], max(u)); return
        for c in L[i]:
            u2 = [u[k] + c["u"][k] for k in range(4)]
            if max(u2[k] + suf[i + 1][k] for k in range(4)) >= best[0] - 1e-12:
                continue
            rec(i + 1, u2)
    rec(0, [0.0] * 4)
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


own = {(b, a): min(cands[b], key=lambda c: (ncf(a, c["s"], c["E"], c["Ec"]), c["v"])) for b in B for a in ALPHAS}
rows = []
SC = ("co_concurrent", "co_serial", "co_busy", "reprogram")
for k in range(1, len(B) + 1):
    for X in itertools.combinations(B, k):
        for sc in SC:
            sf = min_fabric(sc, X)
            for a in ALPHAS:
                pol = {"own": [own[(b, a)] for b in X]}
                o = pol["own"]; s0, E0, Ec0, _, _ = ev(sc, o)
                if sc == "reprogram":
                    pol["min_ncf"] = reprogram_opt(X, a)
                else:
                    fab0 = [min(DC[b], key=lambda c: c["s"]) for b in X]
                    inc = min(local(sc, a, X, o), local(sc, a, X, fab0), key=lambda z: z[0])
                    pol["min_ncf"] = bnb(sc, X, a, inc)
                pol["min_fabric"] = min_ncf_at_fabric(sc, X, a, sf)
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
                                     rule=best_rule[1] if p == "best_rule" else "",
                                     variants=" ".join(c["v"] for c in mem), s_set=s, A_fpga_mm2=s * A_DIE,
                                     embodied=a * (1 + s * C), operational=(1 - a) * E / Ec, NCF_fw=v,
                                     gap_pct=100 * (v / opt - 1), NCF_ft=a * (1 + s * C) + (1 - a) * (E / T) / (Ec / Tc),
                                     worst_kernel_NCF=per_kernel(sc, a, mem, s)))
    print("k=%d done" % k, file=sys.stderr)

with open(os.path.join(DATA, "sets_full.csv"), "w", newline="") as f:
    w = csv.DictWriter(f, list(rows[0]), lineterminator="\n"); w.writeheader()
    for r in rows:
        w.writerow({k_: ("%.6g" % v if isinstance(v, float) else v) for k_, v in r.items()})
