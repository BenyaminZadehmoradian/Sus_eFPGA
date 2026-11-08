# CPU side: the benchmarks on the CPU alone, everything in DRAM

This folder holds the CPU simulation of the eight benchmarks for one case: **at the start nothing is in any cache; the
inputs are in DRAM**. It is the CPU half of the worst-case comparison of the project (on the SoC side the FPGA reads the
inputs from DRAM and writes the result to DRAM). A second measurement gives the cost of **bringing the result to the
CPU** after the computation. (The same measurement with the result in DRAM, which is the CPU's part of the SoC case,
is in `../soc/`.)

## Files

| file | content |
|---|---|
| `cpu_dram_case.csv` | the results, one row per benchmark x measurement x compiler level (main columns, explained in `csv_columns.md`; power before energy) |
| `cpu_dram_case_all_columns.csv` | the same rows with every column of the simulation output (energy of every McPAT component [1], provenance) |
| `cpu_dram_case_end_to_end.csv` | per benchmark (-O3): time, power and energy of the kernel, of reading the result, and of both together (the CPU-alone total; end-to-end power = end-to-end energy / end-to-end time) |
| `config/cortex-a510-FSC.cfg` | the Sniper configuration of the CPU [2] (sha256 `02b5948c...`, the same file in every run) |
| `harness/` | the C++ program that runs each benchmark in the simulator (`cpu_harness.cpp` + one `spec_<benchmark>.h` per benchmark) |
| `worked_example.md` | one run (gemm, `cold`, -O3) step by step with the exact commands, from the files here to the numbers in the CSV, and what changes for another benchmark |
| `cpu_model_and_technology.md` | the simulated CPU (Sniper, caches, DRAM, program, what is measured, command), why 28 nm / 1.0 V, and how McPAT estimates 28 nm although it has no 28 nm data (linear interpolation 0.6 × 32 nm + 0.4 × 22 nm, each rescaled to 1.0 V) |
| `time_power_energy_method.md` | how time, power and energy are computed (McPAT, DRAM model) |
| `csv_columns.md` | every column of the CSV files |
| `data_used/<benchmark>/` | `input.data` / `check.data` these runs used (their sha1 is in `cpu_dram_case_all_columns.csv`, column `data_sha1`) |

The CPU runs were made with the earlier data set of each benchmark (same `[-LIM, LIM]` range, values drawn with
repetition), which is in `data_used/`. The files in `../benchmarks/` are the newer coverage data; the runs with them
are running and will replace these results.

## The two measurements

| `case` | cache state before the region | what the region does | harness mode |
|---|---|---|---|
| `cold` | nothing in any cache: `--no-cache-warming` (Sniper only fast-forwards up to the region, no cache is simulated before it) | the kernel: inputs come from DRAM; the result stays in the CPU cache (no DRAM write inside the region) | `k_warm` with `--no-cache-warming` |
| `consume_cached` | the result is in the CPU cache (the CPU just computed it) | the CPU reads every 32-bit word of the result once | `c_cached` |

"Reading the result once" is the least work any user of the result does. It is how the cost of **bringing the result
to the CPU** is obtained: it is not computed by hand from the cache latencies, it is simulated with the latencies of
the cache table of `cpu_model_and_technology.md` (L1, L2 and DRAM access times, the DRAM queue, the stride prefetcher overlapping misses). **CPU alone, end to end** = `cold` + `consume_cached`: the CPU computes the result and then uses it from its
own cache. Example, gemm (-O3): the result is 4096 words = 256 lines of 64 B; reading it from the cache takes 6.2145 µs
with 0 DRAM reads. (On the SoC the result is in DRAM: `../soc/`.)

## Results (-O3, used in the comparison)

| benchmark | kernel time (µs) | kernel power total (W) | kernel energy dynamic / static / total (µJ) | read result from cache: time (µs) / energy (µJ) | CPU alone end to end: time (µs) / energy (µJ) |
|---|---:|---:|---|---|---|
| gemm | 811.579 | 1.454 | 482.31 / 697.72 / 1180.03 | 6.2145 / 9.538 | 817.793 / 1189.567 |
| gemm_blocked | 837.066 | 1.462 | 504.49 / 719.63 / 1224.12 | 6.2145 / 9.538 | 843.280 / 1233.658 |
| stencil2d | 80.572 | 1.464 | 48.67 / 69.27 / 117.94 | 12.5455 / 19.270 | 93.118 / 137.213 |
| stencil3d | 116.553 | 1.339 | 55.86 / 100.20 / 156.07 | 27.5155 / 40.748 | 144.069 / 196.813 |
| fft | 59.596 | 1.836 | 58.17 / 51.24 / 109.40 | 3.2255 / 4.893 | 62.822 / 114.296 |
| viterbi | 2042.897 | 1.468 | 1243.44 / 1756.30 / 2999.74 | 0.1230 / 0.156 | 2043.020 / 2999.897 |
| knn | 65.950 | 1.364 | 33.26 / 56.70 / 89.96 | 1.3595 / 2.002 | 67.309 / 91.959 |
| aes | 5.058 | 1.350 | 2.48 / 4.35 / 6.83 | 0.1450 / 0.129 | 5.202 / 6.958 |

The -O2 rows are in the CSV files (column `opt`).

Very short regions (viterbi and aes result reads: 140 bytes and 16 bytes, tens to hundreds of instructions) are reliable for time;
their energies are small and less certain (McPAT works on Sniper's 100 ns global time steps).

## References

[1] S. Li, J. H. Ahn, R. D. Strong, J. B. Brockman, D. M. Tullsen, and N. P. Jouppi, "McPAT: An integrated power, area, and timing modeling framework for multicore and manycore architectures," in *Proc. 42nd Annu. IEEE/ACM Int. Symp. Microarchitecture (MICRO)*, New York, NY, USA, 2009, pp. 469–480.

[2] T. E. Carlson, W. Heirman, and L. Eeckhout, "Sniper: Exploring the level of abstraction for scalable and accurate parallel multi-core simulation," in *Proc. Int. Conf. High Performance Computing, Networking, Storage and Analysis (SC)*, Seattle, WA, USA, 2011, Art. no. 52.
