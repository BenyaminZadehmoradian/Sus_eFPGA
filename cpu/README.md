# CPU side: the benchmarks on the CPU alone, everything in DRAM

This folder holds the CPU simulation of the eight benchmarks for one case: **at the start nothing is in any cache; the
inputs are in DRAM**. It is the CPU half of the worst-case comparison of the project (on the SoC side the FPGA reads the
inputs from DRAM and writes the result to DRAM). Two further measurements give the cost of **bringing the result to
the CPU** after the computation.

## Files

| file | content |
|---|---|
| `cpu_dram_case.csv` | the results, one row per benchmark x measurement x compiler level (main columns, explained below) |
| `cpu_dram_case_all_columns.csv` | the same rows with every column of the simulation output (energy of every McPAT component, provenance) |
| `cpu_dram_case_end_to_end.csv` | per benchmark (-O2): kernel + reading the result, the CPU-alone total; reading the result from DRAM for the SoC side |
| `config/cortex-a510-FSC.cfg` | the Sniper configuration of the CPU (sha256 `02b5948c...`, the same file in every run) |
| `harness/` | the C++ program that runs each benchmark in the simulator (`cpu_harness.cpp` + one `spec_<benchmark>.h` per benchmark) |
| `data_used/<benchmark>/` | `input.data` / `check.data` these runs used (their sha1 is in the CSV, column `data_sha1`) |

The CPU runs were made with the earlier data set of each benchmark (same `[-LIM, LIM]` range, values drawn with
repetition), which is in `data_used/`. The files in `../benchmarks/` are the newer coverage data; runs with them are
still to be made.

## The simulated CPU

- **Simulator:** Sniper (a fork of the official Sniper, commit `68feb6c11`), one core (`-n 1`). Core model
  `cortex-a77-x86`: in-order issue, 3 instructions per cycle (`dispatch_width = 3`), as the Arm Cortex-A510; the
  instructions are x86 (the program is compiled for the x86 host) with the instruction latencies of the Intel Nehalem
  table of that model. So the instruction count and mix are those of x86, not of AArch64.
- **Clock:** 2.0 GHz (`frequency = 2.00` in the config).
- **Caches and memory (config):**

  | level | size | ways | line | access time | other |
  |---|---|---|---|---|---|
  | L1 data | 64 KiB | 4 | 64 B | tags 1 + data 2 cycles | stride prefetcher, 16 outstanding misses |
  | L1 instruction | 64 KiB | 4 | 64 B | tags 1 + data 2 cycles | |
  | L2 | 512 KiB | 8 | 64 B | tags 3 + data 12 cycles | no prefetcher, write-back |
  | L3 | none (`levels = 2`) | | | | |
  | DRAM | | | | 45 ns + queueing | 50 GB/s per controller, `history_list` queue model |

- **Program:** `harness/cpu_harness.cpp` reads `input.data`, runs the UNCHANGED integer kernel and compares the result
  with `check.data` (column `check`: every row is `PASS (0 / N mismatches)`). Compiled with g++ `-O2` and `-O3` (column
  `opt`); **the comparison uses -O2**, -O3 is listed for reference.
- **What is measured:** only the marked region around the kernel call (or the result read), between
  `SimMarker(1,0)` and `SimMarker(2,0)` inside Sniper's region of interest (`--roi`, `-s markers:stats`). The fixed
  cost Sniper adds at the edges of the region of interest is therefore not counted. Time = the core's own cycles in the
  region / 2 GHz (column `time_us`). Address-space randomisation is off (`setarch -R`): repeated runs give identical
  numbers (checked: 3 runs, spread 0 %).

Command (one run):
`setarch x86_64 -R run-sniper -n 1 -c config/cortex-a510-FSC.cfg -g power/technology_node=28 -g power/vdd=1.0
--roi -s markers:stats --trace-args="-sniper:flowff 1000" [--no-cache-warming] -- ./<benchmark>_cpu input.data check.data <mode>`

## The three measurements

| `case` | cache state before the region | what the region does | harness mode |
|---|---|---|---|
| `cold` | nothing in any cache: `--no-cache-warming` (Sniper only fast-forwards up to the region, no cache is simulated before it) | the kernel: inputs come from DRAM; the result stays in the CPU cache (no DRAM write inside the region) | `k_warm` with `--no-cache-warming` |
| `consume_cached` | the result is in the CPU cache (the CPU just computed it) | the CPU reads every 32-bit word of the result once | `c_cached` |
| `consume_dram` | the result is in DRAM: written, then pushed out of both caches by reading 4 MiB of other data (more than L1 + L2 = 576 KiB; Sniper does not model a cache-flush instruction) | the CPU reads every 32-bit word of the result once | `c_dram` |

"Reading the result once" is the least work any user of the result does. It is how the cost of **bringing the result
to the CPU** is obtained: it is not computed by hand from the cache latencies, it is simulated with the latencies of
the table above (L1, L2 and DRAM access times, the DRAM queue, the stride prefetcher overlapping misses). Two uses:

- **CPU alone (end to end):** `cold` + `consume_cached`: the CPU computes the result and then uses it from its own cache.
- **SoC side:** `consume_dram` is added to the FPGA time and energy: the FPGA wrote the result to DRAM, the CPU then
  reads it from there.

Example, gemm (-O2): the result is 4096 words = 256 lines of 64 B. From the cache it takes 6.2145 µs (0 DRAM reads);
from DRAM 12.987 µs (257 DRAM reads). [calculation] (12.987 - 6.2145) µs / 257 = 26.4 ns more per line than from the
cache: less than the 45 ns DRAM latency because the prefetcher keeps several line reads in flight.

## Technology node and voltage: 28 nm, 1.0 V

The configuration file says `technology_node = 22` and `vdd = 1.2`. The runs override both with `-g
power/technology_node=28 -g power/vdd=1.0`, without editing the file, so that the CPU is modelled in the SAME technology
as the FPGA it is compared with (AMD Zynq-7000, xc7z020):

- **28 nm** = the technology of the FPGA. AMD DS190 (Zynq-7000 Overview, v1.11.1): "28 nm Xilinx programmable logic
  (PL) in a single device". A CPU in another node would mix the effect of the technology into the CPU-vs-FPGA result.
- **1.0 V** = the typical core voltage of that same 28 nm chip, for its own processor and for the FPGA fabric. AMD DS187
  (Zynq-7000 DC and AC Switching Characteristics, v1.21), Table 2: "PS internal logic supply voltage 0.95 1.00 1.05 V"
  (VCCPINT) and "PL internal supply voltage 0.95 1.00 1.05 V" (VCCINT). The FPGA power of the project is computed at
  the same 1.0 V.
- The frequency stays at the configuration's 2.0 GHz; time does not depend on the node or the voltage in this model.

Limits of this choice (to keep in mind when reading the energies):
- A real Cortex-A510 is not made in 28 nm; this is a hypothetical CPU in the FPGA's technology.
- McPAT (the power model inside Sniper) has no 28 nm table: it interpolates between its 32 nm and 22 nm data.
- Sniper runs McPAT with the "high performance" transistor type; the 7-series FPGAs use TSMC 28 nm "high performance,
  low power" (AMD WP423: "Based on TSMC's 28 nm high performance, low power (HPL) process"; "In principle, an HP process
  sees performance gains over an HPL process" ... "at levels of static power that are often unacceptable for
  programmable devices"). McPAT has no HPL type, so the CPU static power is probably higher than for a real 28 nm HPL
  CPU.
- No document confirms 2 GHz at 1.0 V in 28 nm (the processor of the 1.0 V Zynq runs at most at 866 MHz, DS187).
- Sensitivity (McPAT, L2 cache, 28 nm): 0.95 V / 1.00 V / 1.05 V give 0.233 / 0.255 / 0.278 nJ per L2 read and
  0.107 / 0.123 / 0.141 W L2 leakage.

## Power, time and energy

- **Time** (`time_us`): core cycles of the marked region / 2 GHz.
- **Power:** McPAT, run by Sniper's own `tools/mcpat.py` on the statistics of the marked region, at 28 nm / 1.0 V / 2 GHz.
  It gives, per component, the **dynamic power** (switching while the region runs, from the activity counts: instructions,
  cache and DRAM accesses) and the **static power** (leakage: subthreshold leakage with power gating + gate leakage).
  `P_dynamic_W`, `P_static_W`, `P_total_W` = energy / time over all components.
- **Energy** = power x time of the region, for the whole CPU system: core (integer ALU, instruction fetch, memory unit,
  other), L1 instruction and data caches, L2, the on-chip network and DRAM. `E_dynamic_uJ` + `E_static_uJ` = `E_total_uJ`.
  The energy of every component is in `cpu_dram_case_all_columns.csv` (`dyn_*`, `static_*`).
- **DRAM energy** comes from the fork's own DRAM model (`tools/mcpat.py`, `compute_dram_power_svr`):
  `energy_reads = nread * 8 * 1e-12 * 512 #8 pJ / bit * 512 bit / cache-line` and `static_power = 0.5`, i.e. 4.096 nJ
  per 64-byte line read or written (`E_dynamic_dram_uJ`) and 0.5 W static (`E_static_dram_uJ` = 0.5 W x time). These
  constants are model numbers of the simulator (its code says they are extrapolated from 2 pJ/bit at 18 nm), not a
  datasheet value. Check, gemm `cold`: 774 DRAM reads x 4.096 nJ = 3.170 µJ = `E_dynamic_dram_uJ`; 0.5 W x 811.579 µs =
  405.79 µJ = `E_static_dram_uJ`.
- The static energy is large because it grows with time for the whole system, DRAM included (gemm `cold`: 697.7 of
  1180.0 µJ, of which 405.8 µJ is DRAM). The project compares CPU and FPGA on dynamic energy and, separately, on total
  energy; both columns are given.

## Results (-O2)

| benchmark | kernel time (µs) | kernel energy dynamic / static / total (µJ) | read result from cache: time (µs) / energy (µJ) | CPU alone end to end: time (µs) / energy (µJ) | read result from DRAM (SoC side): time (µs) / energy (µJ) |
|---|---:|---|---|---|---|
| gemm | 811.579 | 482.31 / 697.72 / 1180.03 | 6.2145 / 9.607 | 817.794 / 1189.635 | 12.987 / 16.401 |
| gemm_blocked | 1127.087 | 633.42 / 968.97 / 1602.38 | 6.2145 / 9.538 | 1133.301 / 1611.921 | 12.987 / 16.401 |
| stencil2d | 285.257 | 158.31 / 245.24 / 403.55 | 12.5455 / 19.270 | 297.803 / 422.823 | 25.799 / 32.694 |
| stencil3d | 189.832 | 101.06 / 163.20 / 264.26 | 27.5155 / 40.686 | 217.348 / 304.950 | 51.632 / 65.361 |
| fft | 59.597 | 58.17 / 51.24 / 109.40 | 3.2255 / 4.893 | 62.822 / 114.296 | 6.691 / 8.421 |
| viterbi | 2042.882 | 1243.46 / 1756.28 / 2999.75 | 0.1925 / 0.244 | 2043.074 / 2999.989 | 0.298 / 0.308 |
| knn | 65.890 | 33.98 / 56.65 / 90.63 | 1.3595 / 1.942 | 67.250 / 92.571 | 3.606 / 4.108 |
| aes | 4.287 | 2.48 / 3.69 / 6.17 | 0.083 / 0.080 | 4.370 / 6.248 | 0.136 / 0.126 |

Very short regions (viterbi and aes result reads: 140 bytes and 16 bytes, tens of instructions) are reliable for time;
their energies are small and less certain (McPAT works on Sniper's 100 ns global time steps).

## Columns of `cpu_dram_case.csv`

`benchmark`, `case` (table above), `what_is_measured`, `opt` (-O2 / -O3), `used_in_comparison`, `check` (result vs
`check.data`), `instructions`, `core_cycles`, `time_us`, `IPC` (instructions per cycle), `L1D_loads` /
`L1D_load_misses` / `L1D_stores` / `L1D_store_misses`, `L2_loads` / `L2_load_misses` / `L2_stores` / `L2_store_misses`,
`DRAM_reads` / `DRAM_writes` (64-byte lines), `E_dynamic_uJ`, `E_static_uJ`, `E_total_uJ`, `E_dynamic_dram_uJ`,
`E_static_dram_uJ` (part of the two before), `P_dynamic_W`, `P_static_W`, `P_total_W`, `technology_nm`, `vdd_V`,
`frequency_GHz`, `data_files`.
