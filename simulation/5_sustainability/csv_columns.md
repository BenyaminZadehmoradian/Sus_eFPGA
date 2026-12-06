# Columns of the sustainability tables

Units: time in µs (or ns where the name says so), energy in µJ, power in W, area in mm², slack in ns.
Memory case of every number: everything in DRAM (`R-U__W-full-U-dw`, with the CPU's control path, `../4_soc/estimation_method_dram_case.md`).

## `data/single_design_ncf.csv` (one row per design × α)

| column | meaning |
|---|---|
| `benchmark`, `part`, `variant` | benchmark, FPGA, design (same names as `../3_fpga/design_space/`) |
| `selected_O3` | `yes` = in `../3_fpga/design_space/data/selected_variants.csv` (faster than the CPU with `-O3`) |
| `alpha` | α, share of the embodied footprint (0.2, 0.5, 0.8) |
| `s`, `s_res` | largest utilization of the routed design (fraction) and which resource it is |
| `A_die_mm2` | die area of the XC7K70T, 5.99 × 9.68 (AMD UG475 Figure 4-26 [1]) |
| `A_cpu_mm2` | CPU system area from McPAT [2] |
| `A_fpga_mm2` | `s × A_die_mm2`, area charged to the design |
| `T_soc_us`, `T_cpu_us` | kernel time: SoC (FPGA run with the path to the processor) and CPU alone (cold caches) |
| `T_soc_e2e_us`, `T_cpu_e2e_us` | the same + the CPU reading the result (from DRAM on the SoC, from its cache on the CPU) |
| `faster_than_cpu_e2e` | `yes` when `T_soc_e2e_us < T_cpu_e2e_us` (the selection test) |
| `E_cpu_e2e_total_uJ` | end-to-end energy of the whole CPU system alone: kernel (cold caches) + reading the result from its cache, dynamic + static (DRAM static included) |
| `E_cpu_e2e_note` | `M76` = the cache read has no McPAT energy (shorter than Sniper's 100 ns step, viterbi): estimated as the CPU's average total power of its kernel run × the read time |
| `power_saif` | `whole` = FPGA power from one activity file of the whole run (start to done) |
| `P_dram_static_W` | DRAM static power of the CPU-side model (Sniper DRAM model: 0.5 W), from the CPU's cold -O3 run |
| `P_cpu_static_noDRAM_W` | CPU static power without DRAM (McPAT, same run): static total minus DRAM static, over the run time |
| `E_dram_static_fpga_run_uJ` | `P_dram_static_W × T_soc_us`: DRAM stays on while the FPGA runs (counted in A and B) |
| `E_cpu_static_fpga_run_uJ` | `P_cpu_static_noDRAM_W × T_soc_us`: the CPU on and idle while the FPGA runs (counted in A only) |
| `E_soc_e2e_A_uJ`, `E_soc_e2e_B_uJ` | end-to-end SoC energy, dynamic + static, of mode A / B: `E_soc_e2e_total_uJ` of `../3_fpga/implementation/data/implementation_results.csv` (kernel + the whole CPU system reading the result from DRAM) + the eFPGA leakage during that read, s × `P_fpga_static_W` × (`T_soc_e2e_us` − `T_soc_us`), + `E_dram_static_fpga_run_uJ` (A and B) + `E_cpu_static_fpga_run_uJ` (A only) |
| `NCF_fw_A`, `NCF_fw_B` | fixed work: `α·(A_cpu+A_fpga)/A_cpu + (1−α)·E_soc/E_cpu`, with the end-to-end energies of the mode |
| `NCF_ft_A`, `NCF_ft_B` | fixed time: same with average power `E/T` instead of energy (end-to-end energies and times) |
| `fc_ideal_A`, `fc_ideal_B` | smallest fraction of runs that must use the FPGA for NCF_fw < 1, idle FPGA leakage ignored; empty = never |
| `fc_leaky_A`, `fc_leaky_B` | the same, counting the static energy the idle FPGA design leaks while the CPU runs instead |
| `fc_ideal_ft_A`, `fc_ideal_ft_B` | `fc_ideal` on the fixed-time (power) basis |
| `intermittent_A`, `intermittent_B` | `never` when no fraction of use gives NCF_fw < 1 in that mode |

## `../3_fpga/implementation/data/implementation_results.csv`

Its columns are explained next to it, in `../3_fpga/implementation/csv_columns.md`.

## `data/multi_design_ncf_A.csv`, `data/multi_design_ncf_B.csv` (one row per set of benchmarks × scenario × α × policy)

Made by `multi_workload/scripts/make_sets_full.py` (`ACCT=A` / `ACCT=B`): an exact search over every design faster than the
CPU, for every set of the 9 benchmarks (511 sets), one file per SoC accounting mode. The same rows are in
`multi_workload/data/sets_full_A.csv` / `sets_full_B.csv`. Every energy and NCF of a file is in its mode.

| column | meaning |
|---|---|
| `scenario` | `coresident` (all designs on the FPGA, one used at a time: only one interface to the processor is built, shared and counted once) or `reprogram` (one design loaded at a time, reprogramming cost 0) |
| `k`, `subset` | number of benchmarks in the set, and which |
| `alpha` | α |
| `policy` | `own` = each benchmark its own lowest-NCF design (judged alone); `min_fabric` = the smallest shared fabric (ties: lowest NCF); `min_ncf` = the lowest NCF of the set (the optimum); `best_rule` = the best of the selection rules R01–R25 used for every benchmark of the set |
| `rule` | for `best_rule`: which rule |
| `variants` | the design of each benchmark, in the order of `subset` |
| `s_set` | fabric share of the set (README, "Several benchmarks on one FPGA") |
| `A_fpga_mm2`, `A_cpu_mm2`, `A_die_mm2` | `s_set × A_die`, CPU area, XC7K70T die area |
| `E_soc_e2e_total_uJ`, `T_soc_e2e_us` | energy (dynamic + static, in the file's mode) and time of the set on the SoC, one run of each benchmark, end to end (each run includes the CPU reading the result from DRAM) |
| `E_cpu_e2e_total_uJ`, `T_cpu_e2e_us` | the same benchmarks on the whole CPU system alone, one after another, each followed by reading its result from the cache (dynamic + static) |
| `embodied`, `operational` | the two parts of `NCF_fw`: α (A_cpu + A_fpga) / A_cpu and (1 − α) E_soc / E_cpu |
| `NCF_fw`, `NCF_ft` | NCF of the set, fixed work (energy) and fixed time (power), for the same designs (chosen by `NCF_fw`) |
| `gap_pct` | how far `NCF_fw` is above the optimum (`min_ncf`) of the same set and α, in % |
| `worst_kernel_NCF` | each benchmark of the set judged on the shared fabric with its own energy; the largest of these |
| `part` | FPGA |

## References

[1] Advanced Micro Devices, Inc., *7 Series FPGAs Packaging and Pinout Product Specification*, UG475 (v1.20), Mar. 2024. [Online]. Available: https://docs.amd.com/v/u/en-US/ug475_7Series_Pkg_Pinout

[2] S. Li, J. H. Ahn, R. D. Strong, J. B. Brockman, D. M. Tullsen, and N. P. Jouppi, "McPAT: An integrated power, area, and timing modeling framework for multicore and manycore architectures," in *Proc. 42nd Annu. IEEE/ACM Int. Symp. Microarchitecture (MICRO)*, New York, NY, USA, 2009, pp. 469–480.
