#!/usr/bin/env python3
"""Short and detailed versions of the wide tables (owner 2026-12-08 20:45).

Every wide table has two files next to each other:
  <name>_detail.csv   every column (what the scripts write and read)
  <name>.csv          the same rows, only the columns that carry the numbers of the paper and the slides
The short file is made from the detailed one and nothing else: every value is copied, none is computed.

    python3 tools/short_csv.py            (from the repository root) writes every short file from its _detail.csv
    python3 tools/short_csv.py --check    exit 1 if a short file is not exactly the columns below of its _detail.csv
A script that writes a _detail.csv calls write_short(<path of the _detail.csv>) at the end (or run this file after it).
The CPU tables (2_cpu_alone, 4_soc) are the exception: their short file renames the columns (readable names, made by
eFPGA-CPU flow/analysis/sus_cpu_tables.py together with the _detail.csv), so here they are only checked for the row count.
"""
import csv, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
I = "simulation/3_fpga/implementation/data/"
D = "simulation/3_fpga/design_space/data/"
S = "simulation/5_sustainability/data/"
M = "simulation/5_sustainability/multi_workload/data/"
SETS = ["scenario", "k", "subset", "alpha", "policy", "variants", "s_set", "fits", "T_soc_e2e_us", "E_soc_e2e_total_uJ",
        "E_cpu_e2e_total_uJ", "embodied", "operational", "NCF_fw", "gap_pct"]
SHORT = {
    I + "implementation_results": [
        "benchmark", "variant", "selected_O3", "status_power", "WNS_100MHz_ns", "LUT_pct", "FF_pct", "BRAM_pct", "DSP_pct",
        "u_max_pct", "u_max_resource", "P_fpga_dyn_W", "P_fpga_static_W", "T_soc_e2e_us", "E_soc_e2e_total_uJ",
        "T_cpu_e2e_us", "E_cpu_e2e_total_uJ", "faster_than_cpu_e2e"],
    D + "selected_variants": [
        "benchmark", "variant", "n_rules", "T_compute_cycles", "io_cycles", "soc_end_to_end_us_predicted",
        "cpu_alone_end_to_end_us", "speedup_vs_cpu_predicted", "WNS_100MHz_ns", "timing_and_power_on_this_part",
        "LUT_pct", "FF_pct", "BRAM_pct", "DSP_pct", "pragma_summary"],
    S + "single_design_ncf": [
        "benchmark", "variant", "alpha", "faster_than_cpu_e2e", "s", "A_fpga_mm2", "A_cpu_mm2", "A_die_mm2",
        "T_soc_e2e_us", "T_cpu_e2e_us", "E_dram_static_fpga_run_uJ", "E_cpu_static_fpga_run_uJ", "E_soc_e2e_B_uJ",
        "E_soc_e2e_A_uJ", "E_cpu_e2e_total_uJ", "NCF_fw_B", "NCF_fw_A", "fc_ideal_B", "fc_ideal_A"],
    S + "multi_design_ncf_A": SETS, S + "multi_design_ncf_B": SETS,
    M + "sets_full_A": SETS, M + "sets_full_B": SETS,
    M + "coresident_k1to3_all_designs_A": ["k", "subset", "alpha", "policy", "variants", "s_set", "NCF", "gap_pct", "same_as_optimum"],
    M + "coresident_k1to3_all_designs_B": ["k", "subset", "alpha", "policy", "variants", "s_set", "NCF", "gap_pct", "same_as_optimum"],
}
RENAMED = ["simulation/2_cpu_alone/data/cpu_dram_case", "simulation/4_soc/data/cpu_reads_result"]


def rows(p):
    with open(p, newline="") as f:
        r = csv.DictReader(f)
        return r.fieldnames, list(r)


def stem_of(detail):
    rel = os.path.relpath(os.path.abspath(detail), ROOT).replace(os.sep, "/")
    assert rel.endswith("_detail.csv"), detail
    return rel[:-len("_detail.csv")]


def write_short(detail):
    stem = stem_of(detail); cols = SHORT[stem]
    head, rr = rows(detail)
    miss = [c for c in cols if c not in head]
    if miss:
        sys.exit("STOP: %s has no column %s" % (detail, ", ".join(miss)))
    with open(os.path.join(ROOT, stem + ".csv"), "w", newline="") as f:
        w = csv.DictWriter(f, cols, lineterminator="\n", extrasaction="ignore"); w.writeheader(); w.writerows(rr)
    return len(rr), len(head), len(cols)


def check():
    bad = []
    for stem, cols in SHORT.items():
        dh, dr = rows(os.path.join(ROOT, stem + "_detail.csv")); sh, sr = rows(os.path.join(ROOT, stem + ".csv"))
        if sh != cols or len(sr) != len(dr) or any(s[c] != d[c] for s, d in zip(sr, dr) for c in cols):
            bad.append(stem)
    for stem in RENAMED:
        if len(rows(os.path.join(ROOT, stem + "_detail.csv"))[1]) != len(rows(os.path.join(ROOT, stem + ".csv"))[1]):
            bad.append(stem)
    print("short files: %d checked, %d differ %s" % (len(SHORT) + len(RENAMED), len(bad), " ".join(bad)))
    return not bad


if __name__ == "__main__":
    if "--check" in sys.argv:
        sys.exit(0 if check() else 1)
    for stem in SHORT:
        n, a, b = write_short(os.path.join(ROOT, stem + "_detail.csv"))
        print("%-75s %6d rows, %3d -> %2d columns" % (stem + ".csv", n, a, b))
