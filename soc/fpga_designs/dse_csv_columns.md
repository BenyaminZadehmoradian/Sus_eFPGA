# Columns of `dse/<benchmark>_dse.csv`

Each row of the file is one design (one set of HLS directives on the same kernel). Every design was run through
C simulation, HLS synthesis and C/RTL co-simulation, and its AXI ports were recorded in the co-simulation waveform.

The DSE co-simulation uses one outstanding read and one outstanding write and the memory delays of the project's main
scenario (inputs and the old copy of the output in the CPU's L2: 2 cycles per read, 2 cycles per write). `T_compute`
does not depend on these settings; `T_read` and `T_write` do. The SoC numbers use the fixed interface (16 outstanding
transactions, no crossbar; `../estimation_method_dram_case.md` §4) and the everything-in-DRAM delays (same file, §3),
so `T_read` / `T_write` here are NOT the SoC times.

Units: cycles of the 100 MHz accelerator clock (1 cycle = 10 ns); resources = HLS estimate after synthesis.
The column "example" is the row of gemm, design V1000.

## Identity of the design

| column | meaning | example |
|---|---|---|
| `benchmark` | benchmark name | `gemm` |
| `part` | FPGA part the design was synthesized for | `xc7k70tfbg676-1` |
| `round` | the group of designs it comes from. `space_int32` = the generated search: 200 designs + the reference V0. `extra_int32_<name>` = later rounds made from the results: `guided`, `guided2` = variants of the best designs found; `lit`, `forge` = directive sets of published designs; `own`, `sep` = directive sets of the author's earlier designs; `shrink` = designs made smaller so that they fit; `dep`, `aesdir` = rounds for one benchmark only; `k82` = one-step neighbours and hand variants of nw, spmv_ellpack, knn, viterbi, with V0 run again; `k85` = one-step neighbours of the best design of aes, gemm, gemm_blocked, stencil2d, spmv_ellpack; `nbr`, `floor`, `ncf`, `lita`, `litx`, `adse`, `copy`, `perf` = see `README.md` (2026-11-25) | `extra_int32_guided` |
| `variant` | design name. `V0` = the reference: the kernel with only the basic pipelining | `V1000` |
| `pragma_summary` | short description of the directives in words | "V37 + bram ..." |
| `pragmas` | the exact Vitis HLS directives of the design, separated by `;` | `set_directive_pipeline gemm/inner ; set_directive_unroll -factor 32 gemm/inner ; ...` |
| `hls_exit` | exit code of the HLS run: 0 = finished; 124 = stopped at the time limit | `0` |

## Correctness checks (PASS / FAIL)

| column | what is checked | example |
|---|---|---|
| `chk_F_function` | C simulation and C/RTL co-simulation pass with 0 mismatches: the hardware made by the directives computes the right result | `PASS` |
| `chk_I_interface` | the interface tables after synthesis are identical to V0: the directives did not change the AXI interface | `PASS` |
| `chk_C_copy_loops` | the loops that read the inputs from AXI and write the output to AXI still start one iteration every cycle (II = 1) | `PASS` |
| `chk_R_fits_part` | no resource estimate is above 100 % of the part | `PASS` |
| `chk_T_axi_same` | the timing of every AXI transaction is the same as in V0: the data are moved exactly as in V0 | `PASS` |
| `out_axi_check` | a second, independent check: the output is rebuilt from the AXI write signals of the waveform and compared with the expected output | `PASS` |
| `dse_check_verdict` | result of all checks: `OK` or `REJECT` | `OK` |
| `dse_check_why` | when rejected, which checks failed (e.g. `F: function`, `R: >100% LUT`); empty when OK | (empty) |
| `eligible` | `yes` = verdict OK and `out_axi_check` PASS. Only eligible designs can be selected | `yes` |

## Speed (cycles of 10 ns)

| column | meaning | example |
|---|---|---|
| `T_compute` | the computation: from the last read data beat (RLAST) to the first write address (AWVALID) on the AXI port | `8229` |
| `T_read` | reading the inputs: from the first read address (ARVALID) to the last read data beat (RLAST) | `4608` |
| `T_write` | writing the output: from the first write address (AWVALID) to the last write response (B) | `2553` |
| `cosim_total` | all cycles of the co-simulation | `15403` |
| `speedup_compute_vs_V0` | `T_compute` of V0 / `T_compute` of the design | `31.86` |
| `compute_loops_II` | initiation interval reached by the computation loops (II = 1: one new iteration every cycle) | `outer_middle_inner:II=1` |

## Resources (HLS estimate)

| column | meaning | example |
|---|---|---|
| `BRAM`, `BRAM_pct` | number of 18-Kbit block RAMs, and their share of the part in % | `74`, `27` |
| `DSP`, `DSP_pct` | DSP blocks (multipliers) | `137`, `57` |
| `FF`, `FF_pct` | flip-flops | `10642`, `12` |
| `LUT`, `LUT_pct` | look-up tables (logic and small memories) | `15846`, `38` |
| `URAM` | UltraRAM blocks; this part has none, so always 0 | `0` |
| `est_slack_ns` | HLS estimate of the timing slack at 100 MHz; 0.00 = no violation estimated. Only an estimate: Vivado decides (`vivado_rejected`) | `0.00` |

## Comparison with the CPU (columns added for this repository)

| column | meaning | example |
|---|---|---|
| `vivado_rejected` | empty, or why Vivado rejected the design when it was implemented: "100 MHz timing not met" (with the worst setup slack, after the second, high-effort try), "implementation did not finish" (does not fit, or could not be placed and routed), or "processor-side adapter implementation did not finish"; then with which interface it was implemented: "fixed interface", or "earlier interface (with crossbar)" for designs rejected before 2026-11-09 and not run again | (empty) |
| `soc_end_to_end_us_predicted` | (eligible designs only) predicted SoC time in the everything-in-DRAM scenario = (`T_compute` + IO) x 10 ns + the CPU reading the result from DRAM. IO = the cycles of moving all data through the whole path to the processor; measured once per benchmark and the same for every design of it (gemm 1597 cycles; `how_variants_are_selected.md`) | `111.25` |
| `cpu_alone_end_to_end_us` | CPU alone, -O3: the kernel with cold caches + reading the result from its own cache (`../../cpu_alone/cpu_dram_case_end_to_end.csv`) | `817.79` |
| `faster_than_cpu` | `yes` when the predicted SoC time is shorter than the CPU alone; "(Vivado rejected)" is added when the design cannot be used | `yes` |
| `selected` | `yes` = at least one of the selection rules (R01–R24, or R25 = smallest s) picks it; then it is also in `selected_variants.csv` | `yes` |

## Example calculation (gemm V1000)

[calculation] (8229 + 1597) cycles x 10 ns = 98.26 µs; + 12.99 µs for the CPU reading the result from DRAM =
111.25 µs; CPU alone 817.79 µs; 817.79 / 111.25 = 7.35 times faster (predicted).
