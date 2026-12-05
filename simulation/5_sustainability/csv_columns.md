# Columns of the two sustainability tables

Units: time in µs (or ns where the name says so), energy in µJ, power in W, area in mm², slack in ns.
Memory case of every number: everything in DRAM (`R-U__W-full-U-dw`, with the CPU's control path, `../method/estimation_method_dram_case.md`).

## `single_design_ncf.csv` (one row per design × α)

| column | meaning |
|---|---|
| `benchmark`, `part`, `variant` | benchmark, FPGA, design (same names as `../fpga_designs/`) |
| `selected_O3` | `yes` = in `../fpga_designs/selected_variants.csv` (faster than the CPU with `-O3`) |
| `alpha` | α, share of the embodied footprint (0.2, 0.5, 0.8) |
| `s`, `s_res` | largest utilization of the routed design (fraction) and which resource it is |
| `A_die_mm2` | die area of the XC7K70T, 5.99 × 9.68 (AMD UG475 Figure 4-26 [1]) |
| `A_cpu_mm2` | CPU system area from McPAT [2] |
| `A_fpga_mm2` | `s × A_die_mm2`, area charged to the design |
| `T_soc_us`, `T_cpu_us` | kernel time: SoC (FPGA run with the path to the processor) and CPU alone (cold caches) |
| `T_soc_e2e_us`, `T_cpu_e2e_us` | the same + the CPU reading the result (from DRAM on the SoC, from its cache on the CPU) |
| `faster_than_cpu_e2e` | `yes` when `T_soc_e2e_us < T_cpu_e2e_us` (the selection test) |
| `E_soc_e2e_total_uJ` | end-to-end SoC energy, dynamic + static, used by the NCF (2026-11-30): `E_soc_e2e_total_uJ` of `implementation_results.csv` (kernel + the whole CPU system reading the result from DRAM) + the eFPGA leakage during that read, s × `P_fpga_static_W` × (`T_soc_e2e_us` − `T_soc_us`) |
| `E_cpu_e2e_total_uJ` | end-to-end energy of the whole CPU system alone: kernel (cold caches) + reading the result from its cache, dynamic + static |
| `E_cpu_e2e_note` | `M76` = the cache read has no McPAT energy (shorter than Sniper's 100 ns step, viterbi): estimated as the CPU's average total power of its kernel run × the read time |
| `NCF_fw` | fixed work: `α·(A_cpu+A_fpga)/A_cpu + (1−α)·E_soc/E_cpu`, with the end-to-end energies |
| `NCF_ft` | fixed time: same with average power `E/T` instead of energy, end-to-end energies and times |
| `fc_ideal` | smallest fraction of runs that must use the FPGA for NCF_fw < 1, idle FPGA leakage ignored; empty = never |
| `fc_leaky` | the same, counting the static energy the idle FPGA design leaks while the CPU runs instead |
| `fc_ideal_ft` | `fc_ideal` on the fixed-time (power) basis |
| `intermittent` | `never` when no fraction of use gives NCF_fw < 1 |
| `power_saif` | `whole` = FPGA power from one activity file of the whole run (start to done) |
| `P_dram_static_W` | DRAM static power of the CPU-side model (Sniper DRAM model: 0.5 W), from the CPU's cold -O3 run |
| `P_cpu_static_noDRAM_W` | CPU static power without DRAM (McPAT, same run): static total minus DRAM static, over the run time |
| `E_dram_static_fpga_run_uJ` | `P_dram_static_W × T_soc_us`: DRAM stays on while the FPGA runs |
| `E_cpu_static_fpga_run_uJ` | `P_cpu_static_noDRAM_W × T_soc_us`: the CPU on and idle while the FPGA runs |
| `E_soc_e2e_A_uJ`, `NCF_fw_A` | mode A: `E_soc_e2e_total_uJ` + both static energies above; NCF_fw with it |
| `E_soc_e2e_B_uJ`, `NCF_fw_B` | mode B: `E_soc_e2e_total_uJ` + the DRAM static only (CPU off while the FPGA runs); NCF_fw with it |

## `implementation_results.csv` (one row per design)

**Identity and selection**

| column | meaning |
|---|---|
| `benchmark`, `part`, `variant`, `selected_O3` | as above |
| `source` | `ifc_final` = FPGA run with the fixed interface and the main coverage data set of `../../benchmarks/` (every row here) |
| `n_rules_O3` | how many of the selection rules (R01–R24, R25 = smallest s) pick the design (`../fpga_designs/how_variants_are_selected.md`) |
| `T_compute_cycles` | compute cycles of the accelerator from the design-space search |
| `soc_cycles_100MHz` | cycles of the whole SoC run at 100 MHz (start → done, with the path to the processor) |

**Status of each flow step** (`OK`, `STOPPED` = stopped by a check, empty = not reached)

| column | step |
|---|---|
| `status_cosim` | C/RTL co-simulation, output compared with the expected result |
| `status_acp` | simulation of the accelerator with the path to the processor (clock converter, adapter; no crossbar) |
| `status_path_timing` | Vivado place and route of the accelerator (FPGA part) at 100 MHz; `STOPPED` = timing not met or design did not finish |
| `status_power` | simulation of the routed netlist + Vivado `report_power` |
| `pt_effort` | Vivado directives used (`effort default` or the documented high-effort ones) |

**Timing** (routed design)

| column | meaning |
|---|---|
| `WNS_100MHz_ns`, `WHS_100MHz_ns` | worst setup / hold slack of the FPGA part at 100 MHz (≥ 0 = met) |
| `cdc_*_ns`, `adapter_*_ns` | slack of the clock converter and the adapter implemented alone on the FPGA (AP = 100 MHz side, DSU = 2 GHz processor side). Reported only: they are processor-side hard logic, 2 GHz cannot be met in FPGA fabric |

**Resources** (routed FPGA part, Vivado `report_utilization`)

| column | meaning |
|---|---|
| `LUT`, `FF`, `BRAM`, `DSP` | used (BRAM in 36 Kb tiles) |
| `*_available`, `*_pct` | available on the part and utilization in % |
| `u_max_pct`, `u_max_resource` | the largest of the four = `s` of the NCF |
| `cdc_u_max_pct`, `adapter_u_max_pct` (+ `_resource`) | the same for the clock converter and the adapter |

**Power and energy: names**

Every power (`P_..._W`) and energy (`E_..._uJ`) column says which part it belongs to and whether it is dynamic (`dyn`,
switching), static (`static`, leakage) or both (`total` = dynamic + static). The parts:

| name in the column | part |
|---|---|
| `accel` | the HLS accelerator alone (hierarchy `dut` of the routed design) |
| `fpga` | the whole XC7K70T FPGA chip with the routed design on it (accelerator + the top level around it; there is no crossbar: the read and the write port are joined by wires only). The chip is a plain FPGA (no processor inside). Dynamic = the switching of the design (the unused part of the chip does not switch); static = leakage of the whole chip, every transistor whether the design uses it or not |
| `efpga` | an eFPGA of exactly the size the design needs: the share `s = u_max` of the FPGA chip (the same share as the area `A_fpga = s × A_die`) |
| `L2_DRAM` | the L2 cache and DRAM accesses of the SoC run (the processor side reads the inputs and writes the output) |
| `soc` | everything the SoC side is charged for one run (sum below) |
| `cpu` | the whole CPU system of the CPU-alone run: core, L1, L2, on-chip network, DRAM (`../../cpu_alone/`) |

The clock converter and the adapter count only with their cycles (in `T_soc_us`); no power or energy of them is in
any column.

**Power of the FPGA part** (Vivado `report_power` of the routed design, one activity file of the whole run, typical
process, Vccint 1.0 V / Vccbram 1.0 V / Vccaux 1.8 V, 25 °C)

| column | part | dynamic / static | meaning |
|---|---|---|---|
| `power_T_ns` | | | simulated time the power covers (start → done) |
| `E_fpga_dyn_clocks/logic/signals/bram/dsp_uJ` | FPGA chip (the design on it) | dynamic | dynamic energy per Vivado category (empty where the report has no such split) |
| `P_fpga_dyn_W` | FPGA chip (the design on it) | dynamic | average power over `power_T_ns` of the whole design (accelerator and top level); `P_fpga_dyn_W × power_T_ns` is close to `E_accel_dyn_uJ` but not equal (whole-design total vs the accelerator hierarchy of the same report, within ±2 %); reference only, not used in the NCF |
| `P_fpga_static_W` | whole FPGA chip | static | leakage of the whole XC7K70T, not scaled (the eFPGA share is `E_efpga_static_uJ`); it differs a little between designs because leakage grows with the junction temperature, which follows the dynamic power |
| `Tj_max_C` | FPGA chip | | highest junction temperature Vivado computed |
| `saif_nets_annotated_pct_min` | | | % of the design's nets that got switching activity from the simulation; the other nets get Vivado's default (vectorless) rates, see `../method/estimation_method_dram_case.md` §8.2 |
| `power_saif`, `voltages` | | | how the activity was given, supply voltages used |

**Energy of the SoC and of the CPU** (kernel, then end to end)

| column | part | dynamic / static | meaning |
|---|---|---|---|
| `T_soc_us` | SoC | | SoC kernel time |
| `E_accel_dyn_uJ` | accelerator | dynamic | row `dut` of the Vivado power report with the simulated switching activity (there is no crossbar: the two ports are joined by wires, which have no logic) |
| `E_efpga_static_uJ` | eFPGA (share s of the chip) | static | `P_fpga_static_W × u_max × T_soc_us`: the leakage of the whole FPGA chip scaled to the share `s = u_max` the design uses (modelling assumption M43, no document) |
| `E_L2_DRAM_dyn_uJ` | L2 + DRAM of the SoC run | dynamic | energy per access × number of accesses (DRAM model of the CPU simulation); no L2 / DRAM leakage is charged to the SoC |
| `E_soc_total_uJ` | SoC | dynamic + static | `E_accel_dyn_uJ + E_efpga_static_uJ + E_L2_DRAM_dyn_uJ` = the kernel part of the NCF's `E_soc` |
| `T_cpu_us`, `E_cpu_total_uJ` | whole CPU system | dynamic + static | CPU alone, cold caches, `-O3` (dynamic and static apart: `../../cpu_alone/cpu_dram_case.csv`) |
| `T_soc_e2e_us`, `E_soc_e2e_total_uJ` | SoC + CPU | dynamic + static | `E_soc_total_uJ` + the whole CPU system reading the result from DRAM (`../cpu_reads_result/`) |
| `T_cpu_e2e_us`, `E_cpu_e2e_total_uJ` | whole CPU system | dynamic + static | CPU alone + reading the result from its cache |
| `faster_than_cpu_e2e` | | | `yes` when the SoC end to end is faster |

**HLS estimate vs the implemented design (BRAM / DSP check)**

Vivado may build a design with fewer Block RAMs or DSP48s than the HLS report counts. Every implemented design was checked
memory by memory and multiplier by multiplier (cell names of the routed design, or the synthesis log tables of older runs).

| column | meaning |
|---|---|
| `hls_BRAM18`, `hls_DSP` | BRAM (18 Kb units) and DSP48 of the HLS report of the accelerator |
| `routed_BRAM18`, `routed_DSP` | the same after routing (`BRAM` above is in 36 Kb units: `routed_BRAM18` = 2 × `BRAM`) |
| `BRAM_below_HLS`, `DSP_below_HLS` | `yes` when the routed design has fewer than HLS |
| `resource_change` | what changed: `fewer blocks, all bits kept` (HLS counts one block per read-port copy; Vivado packs the copies, every bit of the memory still fits), `identical BRAM copy merged` (Vivado message Synth 8-223 "decloning"), `DSP in logic` (a 32 × 32 multiplication with a 32-bit result built with 2 DSP48 instead of 3, the third partial product in LUT / carry logic; or a small address multiplier merged), `removed (dead code)` (aes only: loop `ecb2` computes the decryption key, which the encryption never reads), `merged into other logic` (no cell left under the HLS name, the instance was flattened; the function is still there) |
| `netlist_output_vs_RTL` | `PASS` = the simulation of the routed netlist gave the same AXI output as the RTL, edge by edge |
| `resource_check` | `same or more than HLS`, or `fewer than HLS, every change found (output = RTL)`; empty for designs that were not implemented |

## `multi_design_ncf.csv` (one row per set of benchmarks × scenario × α × policy)

Made by `multi_workload/scripts/make_sets_full.py`: an exact search over every design faster than the CPU, for every set
of the 9 benchmarks (511 sets). The same rows are in `multi_workload/data/sets_full.csv`.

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
| `E_soc_e2e_total_uJ`, `T_soc_e2e_us` | energy (dynamic + static) and time of the set on the SoC, one run of each benchmark, end to end (each run includes the CPU reading the result from DRAM) |
| `E_cpu_e2e_total_uJ`, `T_cpu_e2e_us` | the same benchmarks on the whole CPU system alone, one after another, each followed by reading its result from the cache (dynamic + static) |
| `embodied`, `operational` | the two parts of `NCF_fw`: α (A_cpu + A_fpga) / A_cpu and (1 − α) E_soc / E_cpu |
| `NCF_fw`, `NCF_ft` | NCF of the set, fixed work (energy) and fixed time (power), for the same designs (chosen by `NCF_fw`) |
| `gap_pct` | how far `NCF_fw` is above the optimum (`min_ncf`) of the same set and α, in % |
| `worst_kernel_NCF` | each benchmark of the set judged on the shared fabric with its own energy; the largest of these |
| `part` | FPGA |

## References

[1] Advanced Micro Devices, Inc., *7 Series FPGAs Packaging and Pinout Product Specification*, UG475 (v1.20), Mar. 2024. [Online]. Available: https://docs.amd.com/v/u/en-US/ug475_7Series_Pkg_Pinout

[2] S. Li, J. H. Ahn, R. D. Strong, J. B. Brockman, D. M. Tullsen, and N. P. Jouppi, "McPAT: An integrated power, area, and timing modeling framework for multicore and manycore architectures," in *Proc. 42nd Annu. IEEE/ACM Int. Symp. Microarchitecture (MICRO)*, New York, NY, USA, 2009, pp. 469–480.
