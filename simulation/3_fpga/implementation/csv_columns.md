# Columns of `data/implementation_results_detail.csv` (one row per design)

Units: time in µs (or ns where the name says so), energy in µJ, power in W, slack in ns.
Memory case of every number: everything in DRAM (`R-U__W-full-U-dw`, with the CPU's control path, `../../4_soc/estimation_method_dram_case.md`).

**Identity and selection**

| column | meaning |
|---|---|
| `benchmark`, `part`, `variant`, `selected_O3` | benchmark, FPGA part, design name, and whether the selection rules picked it at -O3 (`../design_space/how_variants_are_selected.md`) |
| `source` | `ifc_final` = FPGA run with the fixed interface and the main coverage data set of `../../1_benchmarks/` (every row here) |
| `n_rules_O3` | how many of the selection rules (R01–R24, R25 = smallest s) pick the design (`../design_space/how_variants_are_selected.md`) |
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
| `cpu` | the whole CPU system of the CPU-alone run: core, L1, L2, on-chip network, DRAM (`../../2_cpu_alone/`) |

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
| `saif_nets_annotated_pct_min` | | | % of the design's nets that got switching activity from the simulation; the other nets get Vivado's default (vectorless) rates, see `../../4_soc/estimation_method_dram_case.md` §8.2 |
| `power_saif`, `voltages` | | | how the activity was given, supply voltages used |

**Energy of the SoC and of the CPU** (kernel, then end to end)

| column | part | dynamic / static | meaning |
|---|---|---|---|
| `T_soc_us` | SoC | | SoC kernel time, measured in the simulation from the CPU's first register write (buffer addresses, start) through the FPGA reading the inputs from DRAM, computing and writing the result to DRAM, to the CPU knowing the end (interrupt); the CPU reading the result is added in `T_soc_e2e_us` |
| `E_accel_dyn_uJ` | accelerator | dynamic | row `dut` of the Vivado power report with the simulated switching activity (there is no crossbar: the two ports are joined by wires, which have no logic) |
| `E_efpga_static_uJ` | eFPGA (share s of the chip) | static | `P_fpga_static_W × u_max × T_soc_us`: the leakage of the whole FPGA chip scaled to the share `s = u_max` the design uses (modelling assumption M43, no document) |
| `E_L2_DRAM_dyn_uJ` | L2 + DRAM of the SoC run | dynamic | energy per access × number of accesses (DRAM model of the CPU simulation); no L2 / DRAM leakage is charged to the SoC |
| `E_soc_total_uJ` | SoC | dynamic + static | `E_accel_dyn_uJ + E_efpga_static_uJ + E_L2_DRAM_dyn_uJ` = the kernel part of the NCF's `E_soc` |
| `T_cpu_us`, `E_cpu_total_uJ` | whole CPU system | dynamic + static | CPU alone, cold caches, `-O3` (dynamic and static apart: `../../2_cpu_alone/data/cpu_dram_case.csv`) |
| `T_soc_e2e_us`, `E_soc_e2e_total_uJ` | SoC + CPU | dynamic + static | `E_soc_total_uJ` + the whole CPU system reading the result from DRAM (`../../4_soc/cpu_reads_result.md`); a part only: the NCF adds the static energy of the DRAM (modes A and B) and of the CPU (mode A) while the FPGA runs (`E_soc_e2e_A_uJ` / `E_soc_e2e_B_uJ`, `../../5_sustainability/csv_columns.md`) |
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
