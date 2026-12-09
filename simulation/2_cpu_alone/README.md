# CPU side: the benchmarks on the CPU alone, everything in DRAM

This folder holds the CPU simulation of the benchmarks for one case: **at the start nothing is in any cache; the
inputs are in DRAM**. It is the CPU half of the worst-case comparison of the project (on the SoC side the FPGA reads the
inputs from DRAM and writes the result to DRAM). A second measurement gives the cost of **bringing the result to the
CPU** after the computation. (The same measurement with the result in DRAM, which is the CPU's part of the SoC case,
is in `../4_soc/`.)

## Files

| file | content |
|---|---|
| `data/cpu_config.csv` | the simulated CPU and memory in one table (like Table II of the ASI paper): core, TLBs, caches, DRAM, power model (made by `scripts/make_cpu_config_table.py` from the config file) |
| `data/cpu_config_detail.csv` | the same rows with the config key and line of every value, the source of the values that are not in the config, and the ASI paper's Table II In-Order value |
| `data/cpu_dram_case.csv` | the results, one row per benchmark x measurement x compiler level (main columns, explained in `csv_columns.md`; power before energy) |
| `data/cpu_dram_case_detail.csv` | the same rows with every column of the simulation output (energy of every McPAT component [1], provenance) |
| `data/cpu_dram_case_end_to_end.csv` | per benchmark (-O3): time, power and energy of the kernel, of reading the result, and of both together (the CPU-alone total; end-to-end power = end-to-end energy / end-to-end time) |
| `scripts/config/cortex-a510-FSC.cfg` | the Sniper configuration of the CPU [2] (sha256 `02b5948c...`, the same file in every run) |
| `scripts/harness/` | the C++ program that runs each benchmark in the simulator (`cpu_harness.cpp` + one `spec_<benchmark>.h` per benchmark) |
| `worked_example.md` | one run (gemm, `cold`, -O3) step by step with the exact commands, from the files here to the numbers in the CSV, and what changes for another benchmark |
| `cpu_model_and_technology.md` | the simulated CPU (Sniper, caches, DRAM, program, what is measured, command), why 28 nm / 1.0 V, and how McPAT estimates 28 nm although it has no 28 nm data (linear interpolation 0.6 × 32 nm + 0.4 × 22 nm, each rescaled to 1.0 V) |
| `time_power_energy_method.md` | how time, power and energy are computed (McPAT, DRAM model) |
| `csv_columns.md` | every column of the CSV files |

The CPU runs use the main coverage data set of each benchmark (nw and spmv_ellpack: their full-range data set, they
have no coverage sets; `../1_benchmarks/README.md`), `../1_benchmarks/<benchmark>/input.data` and
`check.data` (no value repeated inside the set, `±LIM` included; `../1_benchmarks/coverage_sets.md`). Every row of the CSV
files names them in `data_files` (`variants/int32_cover/set_0/...` or, for nw and spmv_ellpack, `variants/int32_full/...` in
the project repository) and gives their sha1 in
`data/cpu_dram_case_detail.csv` (`data_sha1`), which equals the files of `../1_benchmarks/`.

## The two measurements

| `case` | cache state before the region | what the region does | harness mode |
|---|---|---|---|
| `cold` | nothing in any cache: `--no-cache-warming` (Sniper only fast-forwards up to the region, no cache is simulated before it) | the kernel: inputs come from DRAM; the result stays in the CPU cache (no DRAM write inside the region) | `k_warm` with `--no-cache-warming` |
| `consume_cached` | the result is in the CPU cache (the CPU just computed it) | the CPU reads every 32-bit word of the result once | `c_cached` |

"Reading the result once" is the least work any user of the result does. It is how the cost of **bringing the result
to the CPU** is obtained: it is not computed by hand from the cache latencies, it is simulated with the latencies of
the cache table of `cpu_model_and_technology.md` (L1, L2 and DRAM access times, the DRAM queue, the stride prefetcher overlapping misses). **CPU alone, end to end** = `cold` + `consume_cached`: the CPU computes the result and then uses it from its
own cache. Example, gemm (-O3): the result is 4096 words = 256 lines of 64 B; reading it from the cache takes 6.2145 µs
with 0 DRAM reads. (On the SoC the result is in DRAM: `../4_soc/`.)

## Results (-O3, used in the comparison)

| benchmark | kernel time (µs) | kernel power total (W) | kernel energy dynamic / static / total (µJ) | read result from cache: time (µs) / energy (µJ) | CPU alone end to end: time (µs) / energy (µJ) |
|---|---:|---:|---|---|---|
| gemm | 811.579 | 1.454 | 482.27 / 697.72 / 1179.99 | 6.2145 / 9.528 | 817.793 / 1189.516 |
| gemm_blocked | 837.066 | 1.462 | 504.45 / 719.63 / 1224.08 | 6.2145 / 9.528 | 843.280 / 1233.609 |
| stencil2d | 80.573 | 1.463 | 48.63 / 69.27 / 117.90 | 12.5565 / 19.182 | 93.129 / 137.082 |
| stencil3d | 116.555 | 1.339 | 55.84 / 100.20 / 156.04 | 27.5155 / 40.676 | 144.071 / 196.718 |
| viterbi | 2041.465 | 1.469 | 1243.45 / 1755.07 / 2998.52 | 0.1230 / – | 2041.588 / 2998.519 |
| knn | 161.953 | 1.134 | 44.35 / 139.23 / 183.59 | 1.3685 / 1.974 | 163.321 / 185.559 |
| aes | 5.005 | 1.350 | 2.45 / 4.30 / 6.76 | 0.1450 / 0.128 | 5.150 / 6.884 |
| nw | 163.871 | 1.592 | 120.02 / 140.88 / 260.90 | 0.3460 / 0.433 | 164.217 / 261.335 |
| spmv_ellpack | 36.051 | 1.201 | 12.32 / 30.99 / 43.31 | 0.8160 / 1.206 | 36.867 / 44.516 |

Very short regions (viterbi and aes result reads: 140 bytes and 16 bytes, tens to hundreds of instructions) are reliable for time;
their energies are small and less certain (McPAT works on Sniper's 100 ns global time steps). The viterbi result read
(0.123 µs) is shorter than one 100 ns step and has no McPAT energy (–): its end-to-end energy is the kernel energy
alone. [calculation] At the power of the other result reads (about 1.5 W) it would be about 0.18 µJ, below 0.01 % of the
2998.5 µJ kernel energy.

## References

[1] S. Li, J. H. Ahn, R. D. Strong, J. B. Brockman, D. M. Tullsen, and N. P. Jouppi, "McPAT: An integrated power, area, and timing modeling framework for multicore and manycore architectures," in *Proc. 42nd Annu. IEEE/ACM Int. Symp. Microarchitecture (MICRO)*, New York, NY, USA, 2009, pp. 469–480.

[2] T. E. Carlson, W. Heirman, and L. Eeckhout, "Sniper: Exploring the level of abstraction for scalable and accurate parallel multi-core simulation," in *Proc. Int. Conf. High Performance Computing, Networking, Storage and Analysis (SC)*, Seattle, WA, USA, 2011, Art. no. 52.
