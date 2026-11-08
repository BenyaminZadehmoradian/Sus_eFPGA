# Columns of `dse/<benchmark>_dse.csv`

One row per design. Every design was run through C simulation, HLS synthesis and C/RTL co-simulation, and its AXI
ports were recorded in the co-simulation waveform. The DSE co-simulation uses one outstanding read and one outstanding
write and the memory delays of the project's main scenario (inputs and old output copy in the CPU's L2: 2 cycles per
read, 2 cycles per write); `T_compute` does not depend on these settings, `T_read` / `T_write` do (the SoC numbers use
32 outstanding transactions and the everything-in-DRAM delays, `../soc/estimation_method_dram_case.md`).
Units: cycles of the 100 MHz accelerator clock; resources = HLS estimate after synthesis.

## Identity

| column | meaning |
|---|---|
| `benchmark`, `part` | benchmark name and FPGA part the design was synthesized for |
| `round` | which group of designs it belongs to: `space_int32` = the generated search (200 designs + the reference V0); `extra_int32_<name>` = later rounds made from the results (e.g. `guided`, `guided2`: variants of the best designs found; `lit`, `forge`: directive sets of published designs; `own`, `sep`: directive sets of the author's earlier designs; `shrink`: designs reduced to fit; `dep`, `aesdir`: benchmark-specific rounds) |
| `variant` | design name (`V0` = reference: the kernel with only the basic pipelining) |
| `pragma_summary` | short description of the directives |
| `pragmas` | the exact Vitis HLS directives of the design (`;`-separated) |
| `hls_exit` | exit code of the HLS run (0 = finished; 124 = stopped at the time limit) |

## Correctness checks (PASS / FAIL)

| column | the check |
|---|---|
| `chk_F_function` | C simulation and co-simulation pass with 0 mismatches: the hardware computes the right result |
| `chk_I_interface` | the interface tables after synthesis are identical to V0 |
| `chk_C_copy_loops` | the loops that copy data in and out still start one iteration per cycle (II = 1) |
| `chk_R_fits_part` | every resource estimate is at most 100 % of the part |
| `chk_T_axi_same` | every AXI timing field equals V0: the data are moved exactly as in V0 |
| `out_axi_check` | the output rebuilt from the AXI write channel of the waveform equals the expected data (a second, independent check) |
| `dse_check_verdict`, `dse_check_why` | OK / REJECT and the failed checks |
| `eligible` | `yes` = verdict OK and `out_axi_check` PASS. Only eligible designs can be selected |

## Speed (cycles)

| column | meaning |
|---|---|
| `T_compute` | cycles of the computation: from the last read data beat (RLAST) to the first write address (AWVALID) on the AXI port |
| `T_read` | from the first read address (ARVALID) to the last read data beat (RLAST) |
| `T_write` | from the first write address (AWVALID) to the last write response (B) |
| `cosim_total` | total cycles of the co-simulation |
| `speedup_compute_vs_V0` | `T_compute` of V0 / `T_compute` of the design |
| `compute_loops_II` | initiation interval reached by the computation loops |

## Resources (HLS estimate)

`BRAM` (number of 18-Kbit block RAMs), `DSP`, `FF`, `LUT`, `URAM` and the share of the part in % (`*_pct`);
`est_slack_ns` = HLS estimate of the timing slack at 100 MHz (0.00 = no violation estimated; only an estimate:
Vivado decides, see `vivado_rejected`).

## Comparison with the CPU (added for this folder)

| column | meaning |
|---|---|
| `vivado_rejected` | empty, or why Vivado rejected the design when it was implemented: "100 MHz path timing not met" or "path implementation did not finish" (does not fit / could not be placed and routed) |
| `soc_end_to_end_us_predicted` | (eligible designs) predicted SoC time, everything in DRAM: (`T_compute` + IO) x 10 ns + the CPU reading the result from DRAM; IO = cycles of moving the data through the whole path, measured once per benchmark (`how_variants_are_selected.md`) |
| `cpu_alone_end_to_end_us` | CPU alone, -O3: kernel with cold caches + reading the result from its cache (`../cpu/cpu_dram_case_end_to_end.csv`) |
| `faster_than_cpu` | `yes` when the predicted SoC time is shorter; "(Vivado rejected)" added when the design cannot be used |
| `selected` | `yes` = one of the 24 selection rules picks it (`selected_variants.csv`) |
