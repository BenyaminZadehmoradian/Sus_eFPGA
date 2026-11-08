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
  - `IO`: cycles of moving the inputs and the result through the whole path (crossbar, clock converter, adapter, ACP,
    DRAM latencies) = stage-2 total cycles - `T_compute`, measured on designs already simulated. It is the same for
    every design of a benchmark, because every design moves the same data in the same AXI transactions
    (gemm, gemm_blocked 2884, stencil2d 4167, stencil3d 8263, aes 144 cycles);
  - CPU reading the result from DRAM: `../soc/soc_cpu_reads_result.csv`, -O3.
- **CPU alone** = kernel with cold caches + reading the result from its own cache, -O3
  (`../cpu/cpu_dram_case_end_to_end.csv`).

A design goes on when SoC, predicted < CPU alone.

## 3. The 24 rules

Each design is described by four numbers: speed (`T_compute`), `BRAM`, `DSP` and `LUT` (HLS estimates). A rule is
one order of priority of the four, for example "speed > BRAM > DSP > LUT": take the fastest designs; among equally
fast ones the fewest BRAM; then the fewest DSP; then the fewest LUT. With 4 numbers there are 4! = 24 orders, R01 to
R24. Each rule picks one design among those of step 2; the selected designs are all designs picked by at least one
rule (often one design is picked by several rules).

## Columns of `selected_variants.csv`

| column | meaning |
|---|---|
| `benchmark`, `part`, `variant`, `round` | which design (see `dse_csv_columns.md`) |
| `n_rules`, `rules` | how many and which rules pick it, with their priority order |
| `T_compute_cycles`, `io_cycles` | the two parts of the predicted FPGA time (step 2) |
| `soc_compute_us_predicted` | (`T_compute` + `IO`) x 10 ns |
| `cpu_reads_result_us` | CPU reading the result from DRAM, -O3 |
| `soc_end_to_end_us_predicted` | sum of the two |
| `cpu_alone_end_to_end_us` | CPU alone, -O3 |
| `speedup_vs_cpu_predicted` | CPU alone / SoC predicted |
| `soc_compute_us_simulated` | simulated stage-2 time of the design (accelerator + whole path), when it has been run on this part |
| `WNS_100MHz_ns` | worst setup slack of the routed accelerator + crossbar at 100 MHz (>= 0 = timing met) |
| `timing_and_power_on_this_part` | `done` = simulated path, Vivado timing met and power measured on xc7k70tfbg676-1; otherwise "not run yet on this part" |
| `BRAM`, `DSP`, `LUT`, `FF` (+ `_pct`) | HLS resource estimate and share of the part |
| `pragma_summary`, `pragmas` | the directives of the design |

Example, gemm V1000: `T_compute` 8229 + IO 2884 = 11113 cycles = 111.13 µs; + 12.99 µs reading the result from DRAM
= 124.12 µs, against 817.79 µs for the CPU alone: 6.59 times faster (predicted). Simulated stage-2 time: 111.14 µs.
[calculation]
