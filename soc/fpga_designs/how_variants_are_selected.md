# How the designs are selected

Only a few designs of each search go on to the expensive steps (simulation of the whole path to the processor,
Vivado timing at 100 MHz, power from a simulation of the routed design). They are chosen in three steps.

## 1. Eligible

The design passes every correctness check (`eligible = yes` in `dse/<benchmark>_dse.csv`, see `dse_csv_columns.md`)
and was not rejected by Vivado on this FPGA (`vivado_rejected` empty). A design that Vivado rejects is removed and
the selection is done again, so the rules take their next choice.

## 2. Faster than the CPU alone (everything in DRAM)

For every eligible design:

- **SoC, predicted** = (`T_compute` + `IO`) x 10 ns + CPU reading the result from DRAM
  - `T_compute`: cycles of the computation of the design (DSE co-simulation);
  - `IO`: cycles of moving the inputs and the result through the whole path (fixed interface, clock converter,
    adapter, ACP, DRAM latencies) = stage-2 total cycles - `T_compute`, measured on every design already simulated
    with the fixed interface. It is the same for every design of a benchmark (checked: identical for all of them),
    because every design moves the same data in the same AXI transactions (since 2026-12-03, case R-U__W-full-U-dw,
    generic names: gemm, gemm_blocked 1596, stencil2d 2110, stencil3d 4157, viterbi 1412, nw 705, spmv_ellpack 1447,
    knn 864 cycles; aes 129, and 65 for the designs that copy the bytes in parallel; until 2026-11-30, case
    R-U__W-full-EM-dw: gemm 1597, stencil2d 2111, stencil3d 4158, aes 130; with the earlier interface 2884, 4167, 8263, 144);
  - CPU reading the result from DRAM: `../cpu_reads_result/cpu_reads_result.csv`, -O3.
- **CPU alone** = kernel with cold caches + reading the result from its own cache, -O3
  (`../../cpu_alone/cpu_dram_case_end_to_end.csv`).

A design goes on when SoC, predicted < CPU alone.

## 3. The 24 rules

Each design is described by four numbers: speed (`T_compute`), `BRAM`, `DSP` and `LUT` (HLS estimates). A rule is
one order of priority of the four, for example "speed > BRAM > DSP > LUT": take the fastest designs; among equally
fast ones the fewest BRAM; then the fewest DSP; then the fewest LUT. With 4 numbers there are 4! = 24 orders, R01 to
R24. Each rule picks one design among those of step 2; the selected designs are all designs picked by at least one
rule (often one design is picked by several rules).

## 4. Rule R25: the smallest design (for the carbon footprint)

The 24 rules care about speed and about each resource separately. The carbon footprint of a design
(`../sustainability/`) depends instead on **s = the largest of the four utilizations** (LUT %, FF %, BRAM %, DSP %),
because the design is charged that share of the FPGA's area. So R25 adds the design with the smallest s, again ONLY
among the designs of step 2: the FPGA is an accelerator, so a design slower than the CPU is never taken, however small.
Ties are broken by the faster `T_compute`. s here is the HLS estimate; the s of the routed design is in
`../sustainability/implementation_results.csv` (it can differ: Vivado decides). In `rules` it appears as
`R25 (min s = max(LUT%, FF%, BRAM%, DSP%) = 16 %, rank 1)`.

## Columns of `selected_variants.csv`

One row per selected design. The column "example" is the row of gemm, design V1000.

| column | meaning | example |
|---|---|---|
| `benchmark` | benchmark name | `gemm` |
| `part` | FPGA part | `xc7k70tfbg676-1` |
| `variant` | design name (the same row is in `dse/<benchmark>_dse.csv`) | `V1000` |
| `round` | group of designs it comes from (`dse_csv_columns.md`) | `extra_int32_guided` |
| `n_rules` | how many of the 25 rules (R01–R24, R25) pick this design | `6` |
| `rules` | which rules, each with its priority order | `R01 (speed > BRAM > DSP > LUT); R02 (...); ...` |
| `T_compute_cycles` | cycles of the computation of the design | `8229` |
| `io_cycles` | cycles of moving all data through the whole path to the processor (same for every design of the benchmark) | `1596` |
| `soc_compute_us_predicted` | FPGA side, predicted: (`T_compute` + IO) x 10 ns | `98.25` |
| `cpu_reads_result_us` | the CPU reading the result from DRAM, -O3 (`../cpu_reads_result/cpu_reads_result.csv`) | `12.99` |
| `soc_end_to_end_us_predicted` | sum of the two: the SoC time used for the selection | `111.24` |
| `cpu_alone_end_to_end_us` | CPU alone, -O3: kernel with cold caches + reading the result from its own cache | `817.79` |
| `speedup_vs_cpu_predicted` | CPU alone / SoC predicted (> 1 = the SoC is faster) | `7.35` |
| `soc_compute_us_simulated` | FPGA side from the stage-2 simulation of this design (accelerator + whole path); empty when not run yet. Close to the predicted value when the prediction is right | `98.25` |
| `WNS_100MHz_ns` | worst setup slack of the routed FPGA part at 100 MHz; >= 0 = the design runs at 100 MHz | `0.605` |
| `timing_and_power_on_this_part` | `done` = path simulated, Vivado timing met and power measured on this part; otherwise "in progress (fixed interface, main data set)" | `done` |
| `BRAM`, `BRAM_pct` | 18-Kbit block RAMs (HLS estimate) and % of the part | `74`, `27` |
| `DSP`, `DSP_pct` | DSP blocks and % | `137`, `57` |
| `LUT`, `LUT_pct` | look-up tables and % | `15846`, `38` |
| `FF`, `FF_pct` | flip-flops and % | `10642`, `12` |
| `pragma_summary` | short description of the directives | "V37 + bram ..." |
| `pragmas` | the exact Vitis HLS directives | `set_directive_pipeline gemm/inner ; set_directive_unroll -factor 32 gemm/inner ; ... accel_top ...` |

Example, gemm V1000: `T_compute` 8229 + IO 1596 = 9825 cycles = 98.25 µs; + 12.99 µs reading the result from DRAM
= 111.24 µs, against 817.79 µs for the CPU alone: 7.35 times faster (predicted). Simulated stage-2 time: 98.25 µs,
equal to the prediction. [calculation]
