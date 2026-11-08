# The simulated CPU and its technology (28 nm, 1.0 V)

## The simulated CPU

- **Simulator:** Sniper [1] (a fork of the official Sniper, commit `68feb6c11`), one core (`-n 1`). Core model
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
  with `check.data` (column `check`: every row is `PASS (0 / N mismatches)`). Compiled with gcc / g++ `-O2` and `-O3` (column
  `opt`); **the comparison uses -O3** (faster than -O2 for stencil2d, stencil3d and gemm_blocked, within 0.1 % for
  gemm, fft, viterbi and knn, 0.77 µs slower for aes); -O2 is listed for reference.
- **What is measured:** only the marked region around the kernel call (or the result read), between
  `SimMarker(1,0)` and `SimMarker(2,0)` inside Sniper's region of interest (`--roi`, `-s markers:stats`). The fixed
  cost Sniper adds at the edges of the region of interest is therefore not counted. Time = the core's own cycles in the
  region / 2 GHz (column `time_us`). Address-space randomisation is off (`setarch -R`): repeated runs give identical
  numbers (checked: 3 runs, spread 0 %).

Command (one run):
`setarch x86_64 -R run-sniper -n 1 -c config/cortex-a510-FSC.cfg -g power/technology_node=28 -g power/vdd=1.0
--roi -s markers:stats --trace-args="-sniper:flowff 1000" [--no-cache-warming] -- ./<benchmark>_cpu input.data check.data <mode>`

## Technology node and voltage: 28 nm, 1.0 V

The configuration file says `technology_node = 22` and `vdd = 1.2`. The runs override both with `-g
power/technology_node=28 -g power/vdd=1.0`, without editing the file, so that the CPU is modelled in the SAME technology
as the FPGA it is compared with (AMD Kintex-7 xc7k70tfbg676-1, see `../soc/fpga_designs/`):

- **28 nm** = the technology of the FPGA. Xilinx DS180 (7 Series FPGAs Data Sheet: Overview, v1.17) [2]: "Built on a
  state-of-the-art, high-performance, low-power (HPL), 28 nm, high-k metal gate (HKMG) process technology". A CPU in
  another node would mix the effect of the technology into the CPU-vs-FPGA result.
- **1.0 V** = the typical core voltage of that same 28 nm FPGA. Xilinx DS182 (Kintex-7 FPGAs Data Sheet: DC and AC
  Switching Characteristics, v2.17) [3], Table 2: "For -3, -2, -2LE (1.0V), -1, -1M, -1LM, -1Q devices: internal supply
  voltage 0.97 1.00 1.03 V" (VCCINT). The FPGA power of the project is computed at the same 1.0 V.
- The frequency stays at the configuration's 2.0 GHz; time does not depend on the node or the voltage in this model.

Limits of this choice (to keep in mind when reading the energies):
- A real Cortex-A510 is not made in 28 nm; this is a hypothetical CPU in the FPGA's technology.
- McPAT (the power model inside Sniper) [4] has no 28 nm table: it interpolates between its 32 nm and 22 nm data.
- Sniper runs McPAT with the "high performance" transistor type; the 7-series FPGAs use TSMC 28 nm "high performance,
  low power" (AMD WP423 [5]: "Based on TSMC's 28 nm high performance, low power (HPL) process"; "In principle, an HP process
  sees performance gains over an HPL process" ... "at levels of static power that are often unacceptable for
  programmable devices"). McPAT has no HPL type, so the CPU static power is probably higher than for a real 28 nm HPL
  CPU.
- No document confirms 2 GHz at 1.0 V in 28 nm for this CPU.
- Sensitivity (McPAT, L2 cache, 28 nm): 0.95 V / 1.00 V / 1.05 V give 0.233 / 0.255 / 0.278 nJ per L2 read and
  0.107 / 0.123 / 0.141 W L2 leakage.

## References

[1] T. E. Carlson, W. Heirman, and L. Eeckhout, "Sniper: Exploring the level of abstraction for scalable and accurate parallel multi-core simulation," in *Proc. Int. Conf. High Performance Computing, Networking, Storage and Analysis (SC)*, Seattle, WA, USA, 2011, Art. no. 52.

[2] Xilinx, Inc., *7 Series FPGAs Data Sheet: Overview*, DS180 (v1.17), May 2015. [Online]. Available: https://docs.amd.com/v/u/en-US/ds180_7Series_Overview

[3] Xilinx, Inc., *Kintex-7 FPGAs Data Sheet: DC and AC Switching Characteristics*, DS182 (v2.17), May 2019. [Online]. Available: https://docs.amd.com/v/u/en-US/ds182_Kintex_7_Data_Sheet

[4] S. Li, J. H. Ahn, R. D. Strong, J. B. Brockman, D. M. Tullsen, and N. P. Jouppi, "McPAT: An integrated power, area, and timing modeling framework for multicore and manycore architectures," in *Proc. 42nd Annu. IEEE/ACM Int. Symp. Microarchitecture (MICRO)*, New York, NY, USA, 2009, pp. 469–480.

[5] Xilinx, Inc., *Reducing System Power and Cost with Artix-7 FPGAs*, White Paper WP423 (v2.5.1), Mar. 2018. [Online]. Available: https://docs.amd.com/v/u/en-US/wp423-Reducing-Sys-Power-Cost-28nm
