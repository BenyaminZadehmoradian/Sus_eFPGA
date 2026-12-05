# The CPU reading the result from DRAM (the CPU's part of the SoC)

On the SoC the FPGA writes the result to DRAM; before the CPU can use it, it must read it from there. This file
explains how that cost is measured and gives the results (`data/cpu_reads_result.csv`).

## How it is measured

Same simulator, configuration, technology (28 nm, 1.0 V, 2 GHz), program and power model as the CPU-alone runs: see
`../2_cpu_alone/cpu_model_and_technology.md` and `../2_cpu_alone/time_power_energy_method.md`. The measured region (`case` = `consume_dram`, harness mode `c_dram`):

- **before the region:** the result (the expected output, `check.data`) is written into its arrays and then pushed out
  of both caches by reading 4 MiB of other data (more than L1 + L2 = 576 KiB; the simulator [1] does not model a cache-flush
  instruction, CLFLUSH: tested in this project). This is the state after the FPGA has written the result to DRAM.
- **the region:** the CPU reads every 32-bit word of the result once (the least work any user of the result does).

The time is simulated with the cache and DRAM model of the configuration (DRAM 45 ns plus queueing, the L1 stride
prefetcher overlapping misses), not computed by hand. Example, gemm (-O3): 4096 words = 256 lines of 64 B, 12.987 µs and
257 DRAM reads; from the CPU cache (`../2_cpu_alone/`) the same read takes 6.2145 µs with 0 DRAM reads. [calculation]
(12.987 - 6.2145) µs / 257 = 26.4 ns more per line: less than the 45 ns DRAM latency because the prefetcher keeps
several line reads in flight.

## Results (-O3, used in the comparison; -O2 rows are in the CSV)

| benchmark | result size | time (µs) | DRAM reads | power total (W) | energy dynamic / static / total (µJ) |
|---|---|---:|---:|---:|---|
| gemm | 4096 words | 12.987 | 257 | 1.263 | 5.24 / 11.16 / 16.40 |
| gemm_blocked | 4096 words | 12.987 | 257 | 1.263 | 5.24 / 11.16 / 16.40 |
| stencil2d | 8192 words | 25.799 | 512 | 1.266 | 10.47 / 22.18 / 32.65 |
| stencil3d | 16384 words | 51.632 | 1026 | 1.266 | 20.97 / 44.39 / 65.36 |
| viterbi | 140 bytes | 0.228 | 4 | 1.389 | 0.12 / 0.20 / 0.32 |
| knn | 3 x 256 words | 3.606 | 52 | 1.139 | 1.01 / 3.10 / 4.11 |
| aes | 16 bytes | 0.145 | 1 | 0.896 | 0.01 / 0.12 / 0.13 |
| nw | 2 x 256 bytes | 0.661 | 10 | 1.107 | 0.16 / 0.57 / 0.73 |
| spmv_ellpack | 494 words | 1.709 | 33 | 1.236 | 0.64 / 1.47 / 2.11 |

The data are those of `../1_benchmarks/<benchmark>/` (main coverage set; nw and spmv_ellpack: full-range set; the same as `../2_cpu_alone/`); every row
names them in `data_files` and gives their sha1 in `data/cpu_reads_result_all_columns.csv` (`data_sha1`).

## References

[1] T. E. Carlson, W. Heirman, and L. Eeckhout, "Sniper: Exploring the level of abstraction for scalable and accurate parallel multi-core simulation," in *Proc. Int. Conf. High Performance Computing, Networking, Storage and Analysis (SC)*, Seattle, WA, USA, 2011, Art. no. 52.
