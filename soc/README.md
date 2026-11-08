# SoC side: CPU + FPGA, everything in DRAM

On the SoC the FPGA accelerator reads the inputs from DRAM and writes the result to DRAM. The CPU then has to read the
result from DRAM before it can use it. This folder will hold the whole SoC result (FPGA time, power and energy, the
interconnect, DRAM); for now it holds the CPU's part: **the CPU reading the result that the FPGA wrote to DRAM**.

## Files

| file | content |
|---|---|
| `soc_cpu_reads_result.csv` | the CPU reading the result from DRAM, one row per benchmark x compiler level (main columns; power before energy) |
| `soc_cpu_reads_result_all_columns.csv` | the same rows with every column of the simulation output |
| `METHOD_dram_case.md` | how every SoC number of the "everything in DRAM" scenario is estimated, step by step (latency model, simulation of the path, timing, power, energy) |

## How it is measured

Same simulator, configuration, technology (28 nm, 1.0 V, 2 GHz), program and power model as the CPU-alone runs: see
`../cpu/README.md`. The measured region (`case` = `consume_dram`, harness mode `c_dram`):

- **before the region:** the result (the expected output, `check.data`) is written into its arrays and then pushed out
  of both caches by reading 4 MiB of other data (more than L1 + L2 = 576 KiB; Sniper does not model a cache-flush
  instruction). This is the state after the FPGA has written the result to DRAM.
- **the region:** the CPU reads every 32-bit word of the result once (the least work any user of the result does).

The time is simulated with the cache and DRAM model of the configuration (DRAM 45 ns plus queueing, the L1 stride
prefetcher overlapping misses), not computed by hand. Example, gemm (-O3): 4096 words = 256 lines of 64 B, 12.987 µs and
257 DRAM reads; from the CPU cache (`../cpu/`) the same read takes 6.2145 µs with 0 DRAM reads. [calculation]
(12.987 - 6.2145) µs / 257 = 26.4 ns more per line: less than the 45 ns DRAM latency because the prefetcher keeps
several line reads in flight.

## Results (-O3, used in the comparison; -O2 rows are in the CSV)

| benchmark | result size | time (µs) | DRAM reads | power total (W) | energy dynamic / static / total (µJ) |
|---|---|---:|---:|---:|---|
| gemm | 4096 words | 12.987 | 257 | 1.263 | 5.24 / 11.16 / 16.40 |
| gemm_blocked | 4096 words | 12.987 | 257 | 1.263 | 5.24 / 11.16 / 16.40 |
| stencil2d | 8192 words | 25.799 | 512 | 1.267 | 10.52 / 22.18 / 32.69 |
| stencil3d | 16384 words | 51.632 | 1026 | 1.266 | 20.97 / 44.39 / 65.36 |
| fft | 2 x 1024 words | 6.691 | 131 | 1.253 | 2.63 / 5.75 / 8.38 |
| viterbi | 140 bytes | 0.228 | 4 | 1.124 | 0.06 / 0.20 / 0.26 |
| knn | 3 x 256 words | 3.606 | 52 | 1.139 | 1.01 / 3.10 / 4.11 |
| aes | 16 bytes | 0.145 | 1 | 0.932 | 0.01 / 0.12 / 0.14 |

The data are those of `../cpu/data_used/` (the earlier data set); the runs with the data of `../benchmarks/` are
running and will replace these results.
