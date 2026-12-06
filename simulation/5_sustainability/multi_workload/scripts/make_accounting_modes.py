#!/usr/bin/env python3
"""../accounting_modes.md: the two ways to count the SoC energy (A and B), the only two used in this repository.

  python3 scripts/make_accounting_modes.py   (from the multi_workload folder, after make_sets_full.py with ACCT=A and ACCT=B;
      reads ../data/single_design_ncf.csv and data/sets_full_A.csv, data/sets_full_B.csv)

Deterministic.
"""
import csv, os

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UP = os.path.dirname(HERE)
ALPHAS = ("0.2", "0.5", "0.8")
single = [r for r in csv.DictReader(open(os.path.join(UP, "data", "single_design_ncf.csv"))) if r["faster_than_cpu_e2e"] == "yes"]
sets = {m: list(csv.DictReader(open(os.path.join(HERE, "data", "sets_full_%s.csv" % m)))) for m in "AB"}
B = sorted({r["benchmark"] for r in single})
n_designs = len({(r["benchmark"], r["variant"]) for r in single})


def best(b, m, a):
    rr = [r for r in single if r["benchmark"] == b and r["alpha"].startswith(a)]
    return min(rr, key=lambda r: (float(r["NCF_fw_" + m]), r["variant"]))


L = ["# Two ways to count the SoC energy (accounting modes A and B)", "",
     "These are the only two SoC accountings of this repository (owner 2026-12-06). In both, DRAM dynamic AND static energy is "
     "counted on both sides: the CPU alone has its DRAM on for its whole run, and the SoC has the same DRAM on while the FPGA "
     "runs. The difference is the CPU while the FPGA runs:", "",
     "- **A**: the CPU stays on and idle; its static power without DRAM is counted too (`E_cpu_static_fpga_run_uJ`).",
     "- **B**: the CPU is power-gated; only the DRAM's static power is counted (`E_dram_static_fpga_run_uJ`).", "",
     "Powers: DRAM static 0.5 W (the DRAM model of the CPU-side Sniper run), CPU static without DRAM from the same cold -O3 "
     "run (McPAT). NCF_fw = α (1 + A_fpga / A_cpu) + (1 − α) E_soc / E_cpu. Data: `data/single_design_ncf.csv` (%d designs "
     "faster than the CPU, columns `E_soc_e2e_A_uJ` / `E_soc_e2e_B_uJ`, `NCF_fw_A` / `NCF_fw_B`) and the exact search over "
     "all 511 sets, `multi_workload/data/sets_full_A.csv` / `sets_full_B.csv`. Memory case R-U__W-full-U-dw (inputs in DRAM, "
     "output written straight to DRAM), the CPU's control path included." % n_designs, "",
     "## Best design of each benchmark (lowest NCF_fw)", "",
     "| benchmark | A: α=0.2 | A: α=0.5 | A: α=0.8 | B: α=0.2 | B: α=0.5 | B: α=0.8 |", "|---|---|---|---|---|---|---|"]
for b in B:
    cells = []
    for m in "AB":
        for a in ALPHAS:
            r = best(b, m, a)
            cells.append("%s (%s)" % (r["NCF_fw_" + m], r["variant"]))
    L.append("| %s | %s |" % (b, " | ".join(cells)))
L += ["", "## Sets of benchmarks (exact search, every design faster than the CPU, 511 sets)", "",
      "Sustainable = NCF_fw < 1 with the best designs for the set (policy `min_ncf`).", "",
      "| scenario | mode | sustainable sets α=0.2 / 0.5 / 0.8 | largest sustainable set α=0.2 | α=0.5 |", "|---|---|---|---|---|"]
for sc in ("coresident", "reprogram"):
    for m in "AB":
        R = [r for r in sets[m] if r["scenario"] == sc and r["policy"] == "min_ncf"]
        n = ["%d" % sum(1 for r in R if r["alpha"].startswith(a) and float(r["NCF_fw"]) < 1) for a in ALPHAS]
        big = []
        for a in ("0.2", "0.5"):
            ok = [r for r in R if r["alpha"].startswith(a) and float(r["NCF_fw"]) < 1]
            if ok:
                k = max(int(r["k"]) for r in ok)
                ex = min((r for r in ok if int(r["k"]) == k), key=lambda r: float(r["NCF_fw"]))
                big.append("%d (e.g. %s, %s)" % (k, ex["subset"], ex["NCF_fw"]))
            else:
                big.append("0")
        L.append("| %s | %s | %s | %s | %s |" % (sc, m, " / ".join(n), big[0], big[1]))
L += ["", "## What each mode adds (best design of mode B at α = 0.5)", "",
      "| benchmark | design | T_soc (µs) | SoC energy without the two static parts (µJ) | + DRAM static (µJ) | = E_soc B (µJ) "
      "| + CPU static (µJ) | = E_soc A (µJ) | E_cpu (µJ) |", "|---|---|---|---|---|---|---|---|---|"]
for b in B:
    r = best(b, "B", "0.5")
    Eb, Ea, Ed, Ec = (float(r[k]) for k in ("E_soc_e2e_B_uJ", "E_soc_e2e_A_uJ", "E_dram_static_fpga_run_uJ", "E_cpu_static_fpga_run_uJ"))
    L.append("| %s | %s | %s | %.4f | %.4f | %.4f | %.4f | %.4f | %s |" % (b, r["variant"], r["T_soc_us"], Eb - Ed, Ed, Eb, Ec, Ea,
                                                                         r["E_cpu_e2e_total_uJ"]))
open(os.path.join(UP, "accounting_modes.md"), "w").write("\n".join(L) + "\n")
print("written ../accounting_modes.md")
