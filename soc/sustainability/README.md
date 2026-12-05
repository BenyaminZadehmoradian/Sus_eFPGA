# Sustainability of one design on the FPGA, and the implementation results of every design

> **2026-12-05: 33 more designs (218 with power, 184 faster than the CPU).** Designs on the resource front of the
> co-resident sets and designs the rules had picked but Vivado had rejected only with the earlier interface were run with the
> same flow (fixed interface, generic names, memory case R-U__W-full-U-dw, CPU control path, default Vivado settings): 33 met
> 100 MHz and have power; 16 were rejected (11 do not fit: LUT as distributed RAM; 5 miss 100 MHz), see
> `../fpga_designs/README.md`. Rows of the earlier designs are unchanged, except that the knn rows now take `T_compute_cycles`
> from the fixed-point search table (they still had the integer version's) and knn V142 is marked selected (it is the next
> design of R07-R08 after V128 was rejected). The best single design of every benchmark is the same. In the exact set search
> the co-resident optimum of 13 to 21 of the 511 sets is slightly lower (at most 4.2 %); the number of sustainable sets and
> the largest sustainable set are unchanged for every α and every accounting; reprogrammed sets are unchanged.
>
> **2026-12-03: every design again with the generic names; knn in fixed point.** Every design with power was implemented
> and simulated again with the wrapper of `../accelerator_wrapper/` (the same names in every benchmark), the same flow
> (memory case R-U__W-full-U-dw (inputs in DRAM, output written straight to DRAM), CPU control path, default Vivado settings). Column `source` says which run each row comes
> from; the rows of designs that were rejected before (100 MHz not met, did not fit) are the earlier runs, marked
> "(earlier run, old names)". Against the tables of 2026-12-01: cycles, BRAM and DSP of every design are the same; LUT
> changes by -5.0 % to +1.6 % (161 of 179 designs, placement and routing), the accelerator's dynamic energy by -5.9 % to
> +5.6 % (median per benchmark -0.4 % to +0.3 %), NCF_fw at α = 0.5 by -3.1 % to +1.2 % (median 0.0 %). Three designs
> that met 100 MHz before miss it by a few tens of picoseconds now (gemm_blocked V275 -0.132 ns, stencil3d V291 -0.030 ns,
> nw V3703 -0.259 ns) and have no power number. knn is now the fixed-point kernel (`../../benchmarks/README.md`): its
> integer version had an all-zero output, so its numbers are not comparable with the earlier ones; 6 of its 7 designs
> run so far are implemented (V243 missed 100 MHz). 185 designs have power, 159 of them are faster than the CPU end to
> end (no design changed from faster to slower or back). Lowest NCF_fw at α = 0.5 among designs faster than the CPU:
> aes V3301 0.775, gemm_blocked V3201 0.833, gemm V3001 0.860, spmv_ellpack V3001 1.026, nw V3726 1.235 (V3703 1.235
> before), knn V231 1.350, stencil2d V295 1.450, viterbi V1018 1.500, stencil3d V3007 1.524. The figures and
> `multi_workload/` are rebuilt with it.
>
> **2026-12-01: 37 more designs (199 in all, 173 faster than the CPU).** The designs of the set-front study (chosen to lower
> the NCF of co-resident sets) were implemented with the same flow as the other 162 (memory case R-U__W-full-U-dw (inputs in DRAM, output written straight to DRAM), CPU
> control path, default Vivado settings, all 37 OK). Rows of the earlier 162 designs are unchanged. The best single design of
> every benchmark is the same; co-resident sets get better (alpha 0.2: 206 sustainable sets instead of 183); reprogrammed sets
> are unchanged. The resource-check columns of implementation_results.csv now come from the current runs of every design
> (earlier some rows had hls_BRAM18 = 0 because the older run had no csynth report).
>
> **2026-12-01: interface.** HLS writes the same m_axi + AXI-Lite interface for every design; in the routed design Vivado
> removes the parts the kernel drives with constants, so the routed interface is 1372-1602 LUT / 2252-2672 FF
> (multi_workload/data/interface_measured.csv, now measured for all 199 designs; before, 133 designs used the median). Every
> table counts the interface as Vivado built it. Locking it so that it is the same for every design (keep_hierarchy +
> dont_touch, study k98 of the eFPGA-CPU repository) raises the NCF of the best designs by 0 to 0.75 % (aes about 3 %) and
> changes no benchmark's best design.
>
> **2026-11-30, two changes.** (1) Every design was implemented again with the memory case of this repository (inputs in DRAM,
> the FPGA writes the result straight to DRAM) and with the CPU's control path: the SoC
> time now runs from the CPU's first register write to the moment the CPU knows the result is ready (aes V3301: 2.393 us,
> of which the control path is about 0.7 us). Effect (median per benchmark): aes time +19 % and energy +6 %, spmv_ellpack
> +3 % / +0.3 %, knn +2 % / +0.2 %, the others below 1 % / 0.3 %. 22 designs are no longer faster than the CPU end to end,
> all by a few percent or less, among them spmv_ellpack V3801 (36.952 vs 36.867 us) and stencil2d V3803 (93.212 vs 93.129 us);
> the lowest-NCF design faster than the CPU is now V3001 (spmv_ellpack) and V295 (stencil2d). (2) Two accounting modes,
> side by side, in new columns of single_design_ncf.csv and in [accounting_modes.md](accounting_modes.md): DRAM dynamic and
> static counted in both (DRAM static 0.5 W also while the FPGA runs); mode A also counts the CPU's static power without
> DRAM while the FPGA runs (CPU on and idle), mode B does not (CPU off). NCF_fw keeps the earlier accounting.
>
> **Status (2026-11-17):** the tables use ONLY runs with the fixed interface
> (`../method/estimation_method_dram_case.md` §4, §5: no crossbar, 16 outstanding reads and writes, 32-bit addresses, port
> buffers in LUT RAM, conservative mode off), FPGA power from ONE activity file (SAIF) for the whole run, from start to
> done, with no delay assumed anywhere (§7, §8), and the plain Vivado commands (no tool directives).
> 2026-11-17 update: 45 more designs (100 in `single_design_ncf.csv`, 169 rows in `implementation_results.csv`), every
> earlier row unchanged: the later design rounds of gemm, gemm_blocked, aes, stencil2d (one-step neighbours, smallest-s
> "floor" designs, aes with its byte copies unrolled) and three more benchmarks that beat the CPU: viterbi, nw and
> spmv_ellpack. Lowest NCF_fw at α = 0.5 among designs faster than the CPU: aes V3300 0.768, gemm_blocked V3201 0.826,
> gemm V3001 0.854, knn V266 0.889, spmv_ellpack V3001 1.004, nw V3102 1.234, stencil2d V3202 1.249, stencil3d V1120
> 1.370, viterbi V1018 1.500. The designs of the later rounds of gemm, gemm_blocked, aes and stencil2d
> are not picks of the selection rules (column `selected_O3` empty). 2026-11-23: nw and spmv_ellpack were added to
> `../fpga_designs/` (search tables + selected designs), so their selected designs that are done (nw V3102, V3113;
> spmv_ellpack V100, V3001) now have `selected_O3` = yes; no number changed. viterbi designs were chosen by hand
> (`../fpga_designs/README.md`).
> 2026-11-25 update: 11 more rows (330 in `single_design_ncf.csv` = 110 designs x 3 α, 180 rows in
> `implementation_results.csv`), every earlier number unchanged: spmv_ellpack V3000, V3002, V3005, V3040 (selected, now
> implemented), gemm_blocked V3022, V3030 and spmv_ellpack V3700, V3701, V3703, V3712 (later rounds), and stencil2d V2111
> (rejected: 100 MHz not met). New lowest NCF_fw for spmv_ellpack: V3700 0.955 (s = LUT 11.40 %, 2 % faster than the CPU
> end to end: 36.13 µs against 36.87 µs). Vivado settings are the default ones for every design; nw V3700 met 100 MHz
> only with the high-effort directives, so it is left out (`../fpga_designs/README.md`). Columns `T_compute_cycles` and
> `n_rules_O3` are now filled for nw, spmv_ellpack and viterbi too (from `../fpga_designs/`).
> 2026-11-25 (later): 42 more designs (142 in `single_design_ncf.csv` = 426 rows, 222 rows in `implementation_results.csv`),
> every earlier number unchanged: every design the selection rules pick over all rounds (`../fpga_designs/README.md`), default
> Vivado settings only. No lower NCF_fw except two ties: stencil2d V3803 1.248 (V3202 1.249) and nw V3703 1.233 (V3102 1.234).
> 2026-11-28 update: 20 more designs (162 in `single_design_ncf.csv` = 486 rows, 242 rows in `implementation_results.csv`),
> every earlier number unchanged (41 empty `T_compute_cycles` cells are now filled from `../fpga_designs/dse/`): the picks of
> the newer selection rules, default Vivado settings only. New lowest NCF_fw: aes V3301 0.764 (V3300 0.768; s = LUT 7.66 %,
> 1.825 µs against 5.150 µs for the CPU end to end) and spmv_ellpack V3801 0.942 (V3700 0.955; s = LUT 10.98 %, 36.13 µs
> against 36.87 µs). The sets in `multi_design_ncf.csv` change with them, since each benchmark brings its strongest designs.
> Data: gemm, gemm_blocked, aes, knn, stencil2d, stencil3d use the main coverage set on both sides; viterbi uses it on
> both sides too (its CPU run with the coverage set, 2041.465 µs, is the one used here); nw and spmv_ellpack have
> no coverage set: both sides use their full-range data.
> 2026-11-29 update: FPGA power of all 162 designs re-run (the same routed designs; only the power step changed): the net
> names of the activity file (SAIF) are rewritten so they match the routed design (`../method/estimation_method_dram_case.md`
> §8.2). SAIF coverage 73–100 % of the nets (100 % in 89 designs; before 55–90 %). FPGA dynamic energy moves by −2.7 % to
> +2.2 % (SoC energy, median −0.3 %), NCF by at most 0.5 %; the lowest-NCF design of every benchmark and the number of designs
> with NCF < 1 are unchanged. Timing and resources are identical. `multi_design_ncf.csv` is now an exact search over every
> design with the corrected model of sets (one interface, one design used at a time), see "Several benchmarks on one FPGA".
> **2026-11-30 update: the NCF is now END TO END.** Energy and time of a run include the CPU reading the result once:
> on the SoC from DRAM (`../cpu_reads_result/`), plus the leakage of the eFPGA (s × chip static power) during that read;
> on the CPU alone from its own cache. Before, both sides counted the kernel only. `single_design_ncf.csv` now has
> `E_soc_e2e_total_uJ` / `E_cpu_e2e_total_uJ` (the energies the NCF uses) instead of `E_soc_total_uJ` / `E_cpu_total_uJ`
> (the kernel-only energies stay in `implementation_results.csv`). viterbi's CPU read from its cache (0.12 µs) is shorter
> than the simulator's 100 ns energy step, so McPAT gives it no energy; it is estimated as the CPU's average total power
> of its kernel run × that time (column `E_cpu_e2e_note` = `M76`, < 0.01 % of its CPU energy). Effect: NCF_fw rises by
> 0–40 % (median 4.4 % at α = 0.2), most for stencil2d and stencil3d (large results, read from DRAM on the SoC but from
> the cache on the CPU); designs with NCF_fw < 1 among those faster than the CPU: 146 → 133 at α = 0.2, 41 → 38 at
> α = 0.5. The lowest-NCF design of every benchmark is unchanged. Lowest NCF_fw at α = 0.5: aes V3301 0.774,
> gemm_blocked V3201 0.833, gemm V3001 0.860, knn V266 0.910, spmv_ellpack V3801 0.964, nw V3703 1.235, stencil2d V3803
> 1.358, viterbi V1018 1.500, stencil3d V1120 1.525. The figures and `multi_workload/` are rebuilt with it.

Content, all for the FPGA **xc7k70tfbg676-1** (AMD Kintex-7, 28 nm) at 100 MHz, in the memory case "everything
in DRAM":

| file | one row per | content |
|---|---|---|
| `single_design_ncf.csv` | design × α | normalised carbon footprint (NCF) of CPU + FPGA against the CPU alone when ONE design is on the FPGA |
| `implementation_results.csv` | design | every design that reached the FPGA flow: status of each step, timing, resources of the routed design, power and energy of every part |
| `multi_design_ncf.csv` | set × scenario × α × policy | NCF when SEVERAL benchmarks use the FPGA (all resident and one used at a time, or one loaded at a time), exact search over every design |
| `multi_workload/` | scenario | three multi-workload scenarios built from scratch on the designs here (all designs resident, one at a time with reprogramming, FPGA used part of the time): formulas with a numeric example under each, an exact search over all 511 benchmark sets (04_full_search.md: all accelerators resident but one used at a time, since only one AXI interface is built, which is shared and counted once; per-benchmark test, one rule for all), figures; in Persian, phone-readable. Built from the current tables |
| `figures/` | benchmark | `ncf_for_<benchmark>.png`: NCF of every selected design (rules R01–R24 and R25), 6 panels = basis FW (energy) / FT (power) × α 0.2 / 0.5 / 0.8; each bar = embodied part (bottom) + operational part (top); the box under each panel names the lowest-NCF design, how much faster than the CPU it is, and its s max (largest utilization of the routed design and which resource) |
| `figures/s_max_limit_embodied.png`, `figures/s_max_limit_embodied_gemm.png` | benchmark (one figure: gemm) | largest s_max with the embodied part alone: α (A_cpu + s_max · A_die) / A_cpu < 1 ⇔ s_max < (1 − α)/α · A_cpu / A_die, α 0.1–0.9 (black curve, the same for every design); dashed = s_max of each selected design, dot = the largest α at which it stays below the limit |

The column guide is `csv_columns.md`.

## The model

NCF compares the carbon footprint of the SoC (CPU + FPGA) with that of the CPU alone. It has an embodied part (chip
area) and an operational part (energy or power), weighted by α (FOCAL-style first-order model [1]):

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
  (`../../cpu_alone/`).
  McPAT has no 28 nm data: this area is its linear interpolation between the 32 nm and 22 nm tables (weights 0.6 and
  0.4), see `../../cpu_alone/cpu_model_and_technology.md`, section "How McPAT estimates 28 nm and 1.0 V".
- **E_soc** (`E_soc_e2e_total_uJ` in `single_design_ncf.csv`) = SoC energy end to end, dynamic + static: the kernel
  (`E_soc_total_uJ` in `implementation_results.csv`) + the whole CPU system reading the result from DRAM
  (`../cpu_reads_result/`) + the eFPGA's leakage during that read (s × `P_fpga_static_W` × (`T_soc_e2e_us` − `T_soc_us`)).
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
  The method is `../method/estimation_method_dram_case.md`.
- **E_cpu** (`E_cpu_e2e_total_uJ`) = CPU-alone energy end to end: the same kernel with cold caches, `-O3`, then reading
  the result from its own cache; dynamic + static of the whole CPU system (core, L1, L2, DRAM), from `../../cpu_alone/`.
- **NCF_ft** uses the end-to-end times `T_soc_e2e_us` and `T_cpu_e2e_us` for P = E / T.
- **Faster than the CPU** (`faster_than_cpu_e2e`) uses the same test as the design selection
  (`../fpga_designs/how_variants_are_selected.md`): end to end, SoC time + the CPU reading the result from DRAM, against
  CPU time + the CPU reading the result from its cache. A design that is slower than the CPU is not an accelerator; its
  NCF is listed for completeness only.
- **Intermittent use** (`fc_*`): if the FPGA design is used for only a fraction f of the runs (the CPU runs the rest),
  NCF < 1 only when f > f_c. `fc_ideal` ignores the idle FPGA's leakage, `fc_leaky` counts it, `fc_ideal_ft` is the
  fixed-time version. Empty = NCF > 1 even at f = 1 (column `intermittent` = `never`).

## Several benchmarks on one FPGA

`multi_design_ncf.csv` uses the same model for a SET of benchmarks that share the FPGA, with only designs that are
faster than the CPU. Every set of the 9 benchmarks (511 sets) is searched exactly over every design
(`multi_workload/scripts/make_sets_full.py`). The CPU alone runs the same benchmarks one after another (energy and time
summed), and the CPU area is counted once. Formulas with a worked example: `multi_workload/` (in Persian).

- **co-resident** (`coresident`): all designs are on the FPGA, but only ONE is used at a time, because only one AXI
  interface to the processor is built. The interface (m_axi read + write + AXI-Lite, measured in the routed designs) is
  counted once: s_set = max over LUT / FF / BRAM / DSP of [ sum_b (u_b − i_b) + max_b i_b ], u_b = utilization of design b,
  i_b = its interface. Time = the sum of the designs' end-to-end times; energy = the designs' FPGA dynamic, L2 / DRAM
  and result-read energy + the FPGA chip static power (largest of the designs' reports, against the FPGA) × s_set × time.
- **reprogrammed** (`reprogram`): one design at a time, the FPGA is reprogrammed between them (reprogramming time,
  power and energy taken as 0: no board to measure them). s_set = the largest s of the designs; time is summed;
  energy = the sum over the designs of (FPGA dynamic + L2 / DRAM + result-read energy + FPGA chip static × s_set × the
  design's end-to-end time).
- **Policies**: `own` = each benchmark keeps its own lowest-NCF design; `min_fabric` = the combination with the
  smallest s_set; `min_ncf` = the combination with the lowest NCF (the optimum); `best_rule` = one selection rule for
  every benchmark of the set, the best of R01–R25.

## References

[1] L. Eeckhout, "FOCAL: A first-order carbon model to assess processor sustainability," in *Proc. 29th ACM Int. Conf. Architectural Support for Programming Languages and Operating Systems (ASPLOS), Vol. 2*, La Jolla, CA, USA, 2024, pp. 401–415, doi: 10.1145/3620665.3640415.

[2] Advanced Micro Devices, Inc., *7 Series FPGAs Packaging and Pinout Product Specification*, UG475 (v1.20), Mar. 2024. [Online]. Available: https://docs.amd.com/v/u/en-US/ug475_7Series_Pkg_Pinout

[3] S. Li, J. H. Ahn, R. D. Strong, J. B. Brockman, D. M. Tullsen, and N. P. Jouppi, "McPAT: An integrated power, area, and timing modeling framework for multicore and manycore architectures," in *Proc. 42nd Annu. IEEE/ACM Int. Symp. Microarchitecture (MICRO)*, New York, NY, USA, 2009, pp. 469–480.
