# Sustainability: normalised carbon footprint (NCF) of CPU + FPGA

Latest update 2026-12-08: 344 designs with power, 295 faster than the CPU. Every earlier update, with what changed
and by how much: [CHANGES.md](CHANGES.md).

Content, all for the FPGA **xc7k70tfbg676-1** (AMD Kintex-7, 28 nm) at 100 MHz, in the memory case "everything
in DRAM":

| file | one row per | content |
|---|---|---|
| `data/single_design_ncf_detail.csv` | design × α | normalised carbon footprint (NCF) of CPU + FPGA against the CPU alone when ONE design is on the FPGA |
| `../3_fpga/implementation/data/implementation_results_detail.csv` | design | every design that reached the FPGA flow: status of each step, timing, resources of the routed design, power and energy of every part |
| `data/multi_design_ncf_A_detail.csv`, `data/multi_design_ncf_B_detail.csv` | set × scenario × α × policy | NCF when SEVERAL benchmarks use the FPGA (all resident and one used at a time, or one loaded at a time), exact search over every design; one file per SoC accounting mode (A, B) |
| short `<name>.csv` next to every `<name>_detail.csv` | same rows | only the columns behind the paper and slide numbers, copied from the `_detail.csv` (`tools/short_csv.py`; `--check` confirms they match); the `_detail.csv` has every column and is what the scripts read |
| `multi_workload/` | scenario | three multi-workload scenarios built from scratch on the designs here (all designs resident, one at a time with reprogramming, FPGA used part of the time): formulas with a numeric example under each, an exact search over all 511 benchmark sets (04_full_search.md: all accelerators resident but one used at a time, since only one AXI interface is built, which is shared and counted once; per-benchmark test, one rule for all), figures. Built from the current tables |
| `figures/s_max_limit_embodied.png` | benchmark | largest s_max with the embodied part alone: α (A_cpu + s_max · A_die) / A_cpu < 1 ⇔ s_max < (1 − α)/α · A_cpu / A_die, α 0.1–0.9 (black curve, the same for every design); dashed = s_max of each selected design, dot = the largest α at which it stays below the limit |

The column guide is `csv_columns.md`.

## The model

NCF compares the carbon footprint of the SoC (CPU + FPGA) with that of the CPU alone. It has an embodied part (chip
area) and an operational part (energy or power), weighted by α (FOCAL-style first-order model [1]).
Every SoC number is given in two accounting modes, and only in these two:

- **SoC A**: DRAM dynamic and static counted on both sides; while the FPGA runs, the static power of the DRAM AND of the
  CPU (without DRAM, the CPU on and idle) is counted on the SoC side. Columns `E_soc_e2e_A_uJ`, `NCF_fw_A`, ...
- **SoC B**: the same, but the CPU is power-gated while the FPGA runs: only the DRAM's static power is counted then.
  Columns `E_soc_e2e_B_uJ`, `NCF_fw_B`, ...
- Powers: DRAM static 0.5 W (the DRAM model of the CPU-side Sniper run); CPU static without DRAM from the same cold -O3
  run (McPAT). What each mode adds per benchmark: columns `E_dram_static_fpga_run_uJ` and `E_cpu_static_fpga_run_uJ` of
  `data/single_design_ncf_detail.csv`; the slides show it as backup B28, and the sustainable sets of each mode as backup B27.
- Co-resident sets: worked example aes + nw (the single bests against the best pair) in backup B29; the size ceiling
  with the energy term and the assumptions of the co-resident model (idle designs only leak, the shared interface's
  multiplexer is not counted) in backup B30.
- Reprogrammed sets: worked example aes + gemm + spmv_ellpack in backup B31; all 9 benchmarks, one by one against
  chosen together, in backup B32; the gap over all 511 sets and the assumptions (reprogramming free, one run of each
  benchmark with equal weight) in backup B33.
- Intermittent use (the FPGA does only a share f of the runs): ideal and leaky f_c with the worked example aes V3301 in
  backup B34; the smallest and largest f_c of every benchmark, the designs that can pay off at each α and where the
  smallest-f_c design differs from the smallest-NCF design in backup B35 (`multi_workload/data/intermittent_fc_A/B.csv`).

```
NCF_fw = α · (A_cpu + A_fpga) / A_cpu  +  (1 − α) · E_soc / E_cpu          fixed work: the same job, compare energy
NCF_ft = α · (A_cpu + A_fpga) / A_cpu  +  (1 − α) · P_soc / P_cpu          fixed time: compare average power (P = E / T)
A_fpga = s · A_die
```

- **NCF < 1**: CPU + FPGA has the smaller footprint. **NCF > 1**: the CPU alone is better.
- **α** = share of the embodied (manufacturing) footprint: 0.2, 0.5, 0.8.
- **s** = the largest utilization among LUT, FF, BRAM and DSP of the routed FPGA design (the accelerator).
  The design uses only this fraction of the chip, so only this fraction of the area is charged to it.
- **A_die = 5.99 mm × 9.68 mm = 57.98 mm²**, the measured die of the XC7K70T. Source: AMD UG475 [2] *7 Series FPGAs
  Packaging and Pinout* v1.20 (March 13, 2024), page 280, "Figure 4-26: XC7K70T FB676, FBG676, and FBV676 Die
  Dimensions with Capacitor Locations"; the drawing gives the "DIE" as 5.99 × 9.68 (mm). This is the whole die
  (programmable logic, I/O, transceivers, clocking, configuration), not only the logic, so it charges the FPGA its
  full silicon.
- **A_cpu = 8.52 mm²**, the area McPAT reports [3] for the CPU system ("Processor: Area") of the CPU-alone run
  (`../2_cpu_alone/`).
  McPAT has no 28 nm data: this area is its linear interpolation between the 32 nm and 22 nm tables (weights 0.6 and
  0.4), see `../2_cpu_alone/cpu_model_and_technology.md`, section "How McPAT estimates 28 nm and 1.0 V".
- **E_soc** (`E_soc_e2e_A_uJ` / `E_soc_e2e_B_uJ` in `data/single_design_ncf_detail.csv`) = SoC energy end to end, dynamic +
  static: the static energy of the mode while the FPGA runs (`E_dram_static_fpga_run_uJ` = 0.5 W × `T_soc_us`, in A also
  `E_cpu_static_fpga_run_uJ` = `P_cpu_static_noDRAM_W` × `T_soc_us`) + the kernel
  (`E_soc_total_uJ` in `../3_fpga/implementation/data/implementation_results_detail.csv`) + the whole CPU system reading the result from DRAM
  (`../4_soc/cpu_reads_result.md`) + the eFPGA's leakage during that read (s × `P_fpga_static_W` × (`T_soc_e2e_us` − `T_soc_us`)).
  The kernel part is:
  dynamic energy of the accelerator (`E_accel_dyn_uJ`, from Vivado `report_power` with the switching activity
  of a simulation of the routed netlist) + leakage of the whole XC7K70T chip × s × time (`E_efpga_static_uJ`,
  from `P_fpga_static_W`) + dynamic energy of the L2 / DRAM accesses of the transfers (`E_L2_DRAM_dyn_uJ`).
  In the case used for every number here (inputs in DRAM, output written straight to DRAM: R-U__W-full-U-dw) all these accesses go to DRAM: inputs are read
  from DRAM and the output is written to DRAM, no L2 access, so `E_L2_DRAM_dyn_uJ` = (64-B lines read + lines written) x
  4.096 nJ (DRAM model of the CPU-side Sniper run). Checked 2026-12-01 for all 199 designs: run case R-U__W-full-U-dw with
  CPU case cold, cosim latencies read 6 / write 6 cycles at 100 MHz, the stage-2 and power runs of the same case, the memory
  energy recomputed from the transaction counts of the simulation, and every published time and energy equal to the run.
  Every column name is explained in `csv_columns.md`. The clock converter and the ACE5-Lite adapter are processor-side logic: only their
  cycles count (inside the time); their power and energy are not counted anywhere.
  The method is `../4_soc/estimation_method_dram_case.md`.
- **E_cpu** (`E_cpu_e2e_total_uJ`) = CPU-alone energy end to end: the same kernel with cold caches, `-O3`, then reading
  the result from its own cache; dynamic + static of the whole CPU system (core, L1, L2, DRAM), from `../2_cpu_alone/`.
- **NCF_ft** uses the end-to-end times `T_soc_e2e_us` and `T_cpu_e2e_us` for P = E / T.
- **Faster than the CPU** (`faster_than_cpu_e2e`) uses the same test as the design selection
  (`../3_fpga/design_space/how_variants_are_selected.md`): end to end, SoC time + the CPU reading the result from DRAM, against
  CPU time + the CPU reading the result from its cache. A design that is slower than the CPU is not an accelerator; its
  NCF is listed for completeness only.
- **Intermittent use** (`fc_*_A`, `fc_*_B`): if the FPGA design is used for only a fraction f of the runs (the CPU runs
  the rest), NCF < 1 only when f > f_c. `fc_ideal_*` ignores the idle FPGA's leakage, `fc_leaky_*` counts it
  (f = share of the runs; the share-of-the-time version was removed on 2026-12-08). Empty = NCF > 1 even at f = 1 (column `intermittent_*` = `never`).

## Several benchmarks on one FPGA

`data/multi_design_ncf_A_detail.csv` and `data/multi_design_ncf_B_detail.csv` use the same model (mode A / B) for a SET of benchmarks that share the FPGA, with only designs that are
faster than the CPU. Every set of the 9 benchmarks (511 sets) is searched exactly over every design
(`multi_workload/scripts/make_sets_full.py`). The CPU alone runs the same benchmarks one after another (energy and time
summed), and the CPU area is counted once. Formulas with a worked example: `multi_workload/`.

- **co-resident** (`coresident`): all designs are on the FPGA, but only ONE is used at a time, because only one AXI
  interface to the processor is built. The interface (m_axi read + write + AXI-Lite, measured in the routed designs) is
  counted once: s_set = max over LUT / FF / BRAM / DSP of [ sum_b (u_b − i_b) + max_b i_b ], u_b = utilization of design b,
  i_b = its interface. Time = the sum of the designs' end-to-end times; energy = the designs' FPGA dynamic, L2 / DRAM,
  result-read energy and static energy of the mode while each FPGA run lasts + the FPGA chip static power (largest of the designs' reports, against the FPGA) × s_set × time.
- **reprogrammed** (`reprogram`): one design at a time, the FPGA is reprogrammed between them (reprogramming time,
  power and energy taken as 0: no board to measure them). s_set = the largest s of the designs; time is summed;
  energy = the sum over the designs of (FPGA dynamic + L2 / DRAM + result-read energy + static energy of the mode while
  the FPGA runs + FPGA chip static × s_set × the design's end-to-end time).
- **Policies**: `own` = each benchmark keeps its own lowest-NCF design; `min_fabric` = the combination with the
  smallest s_set; `min_ncf` = the combination with the lowest NCF (the optimum); `best_rule` = one selection rule for
  every benchmark of the set, the best of R01–R25.

## References

[1] L. Eeckhout, "FOCAL: A first-order carbon model to assess processor sustainability," in *Proc. 29th ACM Int. Conf. Architectural Support for Programming Languages and Operating Systems (ASPLOS), Vol. 2*, La Jolla, CA, USA, 2024, pp. 401–415, doi: 10.1145/3620665.3640415.

[2] Advanced Micro Devices, Inc., *7 Series FPGAs Packaging and Pinout Product Specification*, UG475 (v1.20), Mar. 2024. [Online]. Available: https://docs.amd.com/v/u/en-US/ug475_7Series_Pkg_Pinout

[3] S. Li, J. H. Ahn, R. D. Strong, J. B. Brockman, D. M. Tullsen, and N. P. Jouppi, "McPAT: An integrated power, area, and timing modeling framework for multicore and manycore architectures," in *Proc. 42nd Annu. IEEE/ACM Int. Symp. Microarchitecture (MICRO)*, New York, NY, USA, 2009, pp. 469–480.
