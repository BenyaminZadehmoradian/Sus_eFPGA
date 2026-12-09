#!/usr/bin/env python3
"""The simulated CPU and memory as a table (like Table II of the ASI paper, ISPASS 2026), read from the Sniper
configuration every CPU run uses (scripts/config/cortex-a510-FSC.cfg, unchanged) plus the run-time overrides
(-g power/technology_node=28 -g power/vdd=1.0) and the fixed DRAM energy model of the Sniper fork's tools/mcpat.py.
  python3 simulation/2_cpu_alone/scripts/make_cpu_config_table.py        (from the repository root)
-> simulation/2_cpu_alone/data/cpu_config.csv (parameter, value) and cpu_config_detail.csv (every source).
Every value of a config key is read from the file (the script stops if a key is missing); no number is typed in
except the two -g overrides and the DRAM energy constants, which are quoted with their source."""
import csv, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
CFG = os.path.join(HERE, "config", "cortex-a510-FSC.cfg")
OUT = os.path.join(HERE, "..", "data")
CFG_REL = "simulation/2_cpu_alone/scripts/config/cortex-a510-FSC.cfg"

# read the cfg: section/key -> (value, line)
val, sec = {}, ""
for n, raw in enumerate(open(CFG), 1):
    s = raw.split("#")[0].strip()
    if not s:
        continue
    m = re.match(r"^\[(.*)\]$", s)
    if m:
        sec = m.group(1); continue
    k, v = [x.strip() for x in s.split("=", 1)]
    val[sec + "/" + k] = (v.strip('"'), n)


def c(key):
    if key not in val:
        sys.exit("STOP: %s not in %s" % (key, CFG))
    return val[key]


def cfg_row(group, name, fmt, keys, ino_paper, note=""):
    vs = [c(k) for k in keys]
    return {"group": group, "parameter": name, "value": fmt(*[v for v, _ in vs]),
            "source": "config", "config_keys": " ; ".join(keys),
            "config_lines": " ; ".join(str(l) for _, l in vs), "asi_table2_in_order": ino_paper, "note": note}


def fixed(group, name, value, source, ino_paper="", note=""):
    return {"group": group, "parameter": name, "value": value, "source": source, "config_keys": "",
            "config_lines": "", "asi_table2_in_order": ino_paper, "note": note}


R = [
    fixed("Simulator", "Simulator", "Sniper (fork of the official Sniper, commit 68feb6c11), one core (-n 1)",
          "run command (cpu_model_and_technology.md)", "Sniper v8.1"),
    cfg_row("Core", "Core model", lambda v: v, ["perf_model/core/core_model"], "",
            "x86 instruction classes with Nehalem latencies (fork), see cpu_model_and_technology.md"),
    cfg_row("Core", "Issue", lambda v: "in-order" if v == "true" else "out-of-order", ["perf_model/core/rob_timer/in_order"],
            "in-order"),
    cfg_row("Core", "Frequency", lambda v: "%s GHz" % float(v), ["perf_model/core/frequency"], "2.0 GHz"),
    cfg_row("Core", "Dispatch / commit width", lambda a, b: "%s / %s instr/cycle" % (a, b),
            ["perf_model/core/interval_timer/dispatch_width", "perf_model/core/rob_timer/commit_width"], "3 instr/cycle"),
    cfg_row("Core", "ROB / scoreboard", lambda v: v, ["perf_model/core/interval_timer/window_size"], "32"),
    cfg_row("Core", "Outstanding loads / stores", lambda a, b: "%s / %s" % (a, b),
            ["perf_model/core/rob_timer/outstanding_loads", "perf_model/core/rob_timer/outstanding_stores"], "-"),
    cfg_row("Core", "Branch predictor", lambda t, s, p: "%s, %s entries, %s-cycle misprediction penalty" % (t, s, p),
            ["perf_model/branch_predictor/type", "perf_model/branch_predictor/size",
             "perf_model/branch_predictor/mispredict_penalty"], "hybrid local/global, 10-cycle penalty"),
    cfg_row("Address translation", "Page table walkers", lambda v: v, ["perf_model/page_walker/num"], "4"),
    cfg_row("Address translation", "D-TLB", lambda s, a: "%s entries, %s-way (fully assoc.)" % (s, a),
            ["perf_model/dtlb/size", "perf_model/dtlb/associativity"], "16-entry fully assoc."),
    cfg_row("Address translation", "I-TLB", lambda s, a: "%s entries, %s-way (fully assoc.)" % (s, a),
            ["perf_model/itlb/size", "perf_model/itlb/associativity"], "16-entry fully assoc."),
    cfg_row("Address translation", "S-TLB", lambda s, a: "%s entries, %s-way" % (s, a),
            ["perf_model/stlb/size", "perf_model/stlb/associativity"], "2048-entry 8-way"),
    cfg_row("Address translation", "TLB miss penalty", lambda v: "%s cycles" % v, ["perf_model/tlb/penalty"], ""),
]
for lvl, nm, ino in (("l1_icache", "L1-I cache", "64 KiB, 64 B line, 4-way"),
                     ("l1_dcache", "L1-D cache", "64 KiB, 64 B line, 4-way, 16 MSHRs, stride prefetcher"),
                     ("l2_cache", "L2 cache (last level)", "512 KiB, 64 B line, 8-way")):
    p = "perf_model/%s/" % lvl
    R.append(cfg_row("Caches", nm, lambda s, b, a, t, d, pf: "%s KiB, %s B line, %s-way, tags %s + data %s cycles, prefetcher %s"
                     % (s, b, a, t, d, pf),
                     [p + "cache_size", p + "cache_block_size", p + "associativity", p + "tags_access_time",
                      p + "data_access_time", p + "prefetcher"], ino))
R += [
    cfg_row("Caches", "L1-D outstanding misses (MSHRs)", lambda v: v, ["perf_model/l1_dcache/outstanding_misses"], "16"),
    cfg_row("Caches", "L1-D stride prefetcher", lambda v: "%s lines per prefetch" % v,
            ["perf_model/l1_dcache/prefetcher/stride/num_prefetches"], "stride prefetcher"),
    cfg_row("Caches", "L2 write-back time", lambda v: "%s cycles" % v, ["perf_model/l2_cache/writeback_time"], ""),
    cfg_row("Caches", "Cache levels", lambda v: "%s (no L3)" % v, ["perf_model/cache/levels"], "2 (L1, L2)"),
    cfg_row("Caches", "Coherence protocol", lambda t, v: "%s (%s)" % (t, v),
            ["caching_protocol/type", "caching_protocol/variant"], ""),
    cfg_row("DRAM", "DRAM latency", lambda v: "%s ns" % v, ["perf_model/dram/latency"], "45 ns"),
    cfg_row("DRAM", "DRAM bandwidth", lambda v: "%s GB/s per controller" % v, ["perf_model/dram/per_controller_bandwidth"],
            "50 GiB/s"),
    cfg_row("DRAM", "DRAM model / queue", lambda t, q: "%s latency, %s queue" % (t, q),
            ["perf_model/dram/type", "perf_model/dram/queue_model/type"], ""),
    fixed("DRAM", "DRAM dynamic energy", "4.096 nJ per 64 B line read or written (8 pJ/bit x 512 bit)",
          "Sniper fork tools/mcpat.py compute_dram_power_svr: energy_reads = nread * 8 * 1e-12 * 512", "",
          "time_power_energy_method.md"),
    fixed("DRAM", "DRAM static power", "0.5 W", "Sniper fork tools/mcpat.py compute_dram_power_svr: static_power = 0.5", "",
          "time_power_energy_method.md"),
    fixed("Power model", "Power / area model", "McPAT 1.0 through the fork's tools/mcpat.py (-t total, marked region)",
          "run command", "McPAT v1.0",
          "dynamic = Runtime Dynamic; static = Subthreshold Leakage with power gating + Gate Leakage"),
]
tn, tl = c("power/technology_node"); vd, vl = c("power/vdd")
R += [
    {"group": "Power model", "parameter": "Technology node", "value": "28 nm (run override -g power/technology_node=28)",
     "source": "run override; config value %s nm" % tn, "config_keys": "power/technology_node", "config_lines": str(tl),
     "asi_table2_in_order": "22 nm", "note": "same technology as the FPGA (cpu_model_and_technology.md)"},
    {"group": "Power model", "parameter": "Supply voltage", "value": "1.0 V (run override -g power/vdd=1.0)",
     "source": "run override; config value %s V" % vd, "config_keys": "power/vdd", "config_lines": str(vl),
     "asi_table2_in_order": "", "note": "typical VCCINT of the FPGA (cpu_model_and_technology.md)"},
]
os.makedirs(OUT, exist_ok=True)
cols = ["group", "parameter", "value", "source", "config_keys", "config_lines", "asi_table2_in_order", "note"]
with open(os.path.join(OUT, "cpu_config_detail.csv"), "w", newline="") as f:
    w = csv.DictWriter(f, cols); w.writeheader(); w.writerows(R)
with open(os.path.join(OUT, "cpu_config.csv"), "w", newline="") as f:
    w = csv.writer(f); w.writerow(["group", "parameter", "value"])
    for r in R:
        w.writerow([r["group"], r["parameter"], r["value"]])
print("cpu_config: %d rows from %s" % (len(R), CFG_REL))
