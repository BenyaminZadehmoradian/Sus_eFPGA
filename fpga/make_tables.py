#!/usr/bin/env python3
"""Builds the FPGA tables of this folder from the results of the eFPGA-CPU project (study on xc7k70tfbg676-1).

  python3 fpga/make_tables.py <k70t results root> <eFPGA-CPU repo>
    <k70t results root>/<bench>/results/fpga/{dse/dse_all_int32.csv, flow/int32_b/{rules_faster,excluded_vivado,summary}.csv}
    <eFPGA-CPU repo>/benchmarks/<bench>/results/cpu/cpu_scenarios.csv  (CPU times, -O3)
  -> fpga/dse/<name>_dse.csv (every design of the search) and fpga/selected_variants.csv (the selected designs)

Selection = the project's rule (flow/analysis/flow_picks.py --faster): among the eligible designs that Vivado did not
reject, keep those predicted faster than the CPU alone in the everything-in-DRAM scenario, then apply the 24 rules.
Nothing is estimated here except that prediction: SoC = (T_compute + IO) x 10 ns + CPU reading the result from DRAM.
"""
import csv, itertools, os, sys

ROOT, PROJ = sys.argv[1], sys.argv[2]
OUT = os.path.dirname(os.path.abspath(__file__))
PART = "xc7k70tfbg676-1"
BENCH = [("gemm_ncubed", "gemm"), ("gemm_blocked", "gemm_blocked"), ("stencil2d", "stencil2d"),
         ("stencil3d", "stencil3d"), ("fft_strided", "fft"), ("aes", "aes")]
# viterbi and md_knn (knn) are not built yet: see README.md (status)
DSE_COLS = ["round", "variant", "pragma_summary", "pragmas", "hls_exit", "chk_F_function", "chk_I_interface",
            "chk_C_copy_loops", "chk_R_fits_part", "chk_T_axi_same", "out_axi_check", "dse_check_verdict",
            "dse_check_why", "eligible", "T_compute", "T_read", "T_write", "cosim_total", "speedup_compute_vs_V0",
            "compute_loops_II", "BRAM", "BRAM_pct", "DSP", "DSP_pct", "FF", "FF_pct", "LUT", "LUT_pct", "URAM",
            "est_slack_ns"]
OBJ = {"speed": "T_compute", "BRAM": "BRAM", "DSP": "DSP", "LUT": "LUT"}


def rules(cand):
    """the 24 priority orders (same as flow/analysis/dse_rules.apply_rules): best design of each order"""
    out = []
    for n, order in enumerate(itertools.permutations(("speed", "BRAM", "DSP", "LUT")), 1):
        best = min(cand, key=lambda r: (tuple(float(r[OBJ[o]]) for o in order), r["_i"]))
        out.append(("R%02d" % n, " > ".join(order), best["variant"]))
    return out


sel_rows = []
for b, name in BENCH:
    base = os.path.join(ROOT, b, "results", "fpga")
    rows = list(csv.DictReader(open(os.path.join(base, "dse", "dse_all_int32.csv"), newline="")))
    for i, r in enumerate(rows):
        r["_i"] = i
    cpu = {(x["case"], x["opt"]): x for x in csv.DictReader(open(os.path.join(PROJ, "benchmarks", b, "results", "cpu",
                                                                              "cpu_scenarios.csv")))}
    t_cpu = float(cpu[("cold", "O3")]["core_roi_time_us"]) + float(cpu[("consume_cached", "O3")]["core_roi_time_us"])
    t_dram = float(cpu[("consume_dram", "O3")]["core_roi_time_us"])
    fl = os.path.join(base, "flow", "int32_b")
    rf = os.path.join(fl, "rules_faster.csv")
    io = int(next(csv.DictReader(open(rf)))["io_cycles"]) if os.path.exists(rf) else None
    summ = {r["variant"]: r for r in csv.DictReader(open(os.path.join(fl, "summary.csv")))} \
        if os.path.exists(os.path.join(fl, "summary.csv")) else {}
    bad = {}
    if os.path.exists(os.path.join(fl, "excluded_vivado.csv")):
        bad = {r["variant"]: r["path_timing_reason"] for r in csv.DictReader(open(os.path.join(fl, "excluded_vivado.csv")))}
    for v, r in summ.items():
        pt = r["path_timing"]
        if pt.startswith("STOPPED") and ("not met" in pt or "did not finish" in pt):
            bad[v] = pt[pt.find("STOP:"):].rstrip(")")
    picked = {}
    if io is not None:
        cand = [r for r in rows if r["eligible"] == "yes" and r["variant"] not in bad]
        for r in cand:
            r["soc"] = (int(r["T_compute"]) + io) * 0.01 + t_dram
        fast = [r for r in cand if r["soc"] < t_cpu]
        for rule, order, v in (rules(fast) if fast else []):
            picked.setdefault(v, []).append("%s (%s)" % (rule, order))
    with open(os.path.join(OUT, "dse", "%s_dse.csv" % name), "w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["benchmark", "part"] + DSE_COLS + ["vivado_rejected", "soc_end_to_end_us_predicted",
                                                         "cpu_alone_end_to_end_us", "faster_than_cpu", "selected"])
        for r in rows:
            soc = "%.2f" % ((int(r["T_compute"]) + io) * 0.01 + t_dram) if io is not None and r["eligible"] == "yes" else ""
            fast = ("yes" if float(soc) < t_cpu else "no") if soc else ""
            if r["variant"] in bad and r["eligible"] == "yes":
                fast = fast + " (Vivado rejected)" if fast else fast
            w.writerow([name, PART] + [r.get(c, "") for c in DSE_COLS] +
                       [bad.get(r["variant"], ""), soc, "%.2f" % t_cpu if soc else "", fast,
                        "yes" if r["variant"] in picked else ""])
    for v in sorted(picked, key=lambda s: int(s[1:])):
        r = next(x for x in rows if x["variant"] == v)
        s = summ.get(v)
        done = s and s["path_timing"] == "OK" and s["power"] == "OK"
        meas = s.get("T_total_xbar@R-U__W-full-EM-dw", "") if s else ""
        sel_rows.append([name, PART, v, r["round"], len(picked[v]), "; ".join(picked[v]), r["T_compute"], io,
                         "%.2f" % ((int(r["T_compute"]) + io) * 0.01), "%.2f" % t_dram, "%.2f" % r["soc"],
                         "%.2f" % t_cpu, "%.2f" % (t_cpu / r["soc"]),
                         "%.2f" % (int(meas) * 0.01) if meas else "", s["path_AP_WNS"] if done else "",
                         "done" if done else "not run yet on this part",
                         r["BRAM"], r["BRAM_pct"], r["DSP"], r["DSP_pct"], r["LUT"], r["LUT_pct"], r["FF"], r["FF_pct"],
                         r["pragma_summary"], r["pragmas"]])
with open(os.path.join(OUT, "selected_variants.csv"), "w", newline="") as f:
    w = csv.writer(f, lineterminator="\n")
    w.writerow(["benchmark", "part", "variant", "round", "n_rules", "rules", "T_compute_cycles", "io_cycles",
                "soc_compute_us_predicted", "cpu_reads_result_us", "soc_end_to_end_us_predicted",
                "cpu_alone_end_to_end_us", "speedup_vs_cpu_predicted", "soc_compute_us_simulated", "WNS_100MHz_ns",
                "timing_and_power_on_this_part", "BRAM", "BRAM_pct", "DSP", "DSP_pct", "LUT", "LUT_pct", "FF",
                "FF_pct", "pragma_summary", "pragmas"])
    w.writerows(sel_rows)
print("selected:", " ".join("%s:%s" % (r[0], r[2]) for r in sel_rows))
