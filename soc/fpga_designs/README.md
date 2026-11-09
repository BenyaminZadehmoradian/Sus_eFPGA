# FPGA side: the accelerator designs of each benchmark

Every benchmark kernel (`../../benchmarks/`, unchanged) is turned into a hardware accelerator by AMD Vitis HLS [1]. Many
designs are made of the same kernel, each with a different set of HLS directives (pipelining, unrolling, splitting
arrays into banks, memory type, ...). This search is the design-space exploration (DSE). From it, the designs that
are faster than the CPU are chosen and simulated with the whole path to the processor
(`../estimation_method_dram_case.md`).

- **FPGA:** AMD Kintex-7 **xc7k70tfbg676-1** (28 nm, speed grade -1, package FBG676; die 5.99 x 9.68 mm = 57.98 mm²,
  AMD UG475 v1.20, Figure 4-26 [2]).
- **Tools:** Vitis HLS and Vivado 2025.2.1; accelerator clock 100 MHz.
- **Fixed for every design:** the data interface (two AXI master ports, one for reading and one for writing, 64-byte
  bursts, 32 outstanding reads and 32 outstanding writes) and the C code. Only the directives of the computation change, so every design moves the same
  data in the same AXI transactions.

## Files

| file | content |
|---|---|
| `dse/<benchmark>_dse.csv` | every design of the search of one benchmark: its directives, the correctness checks, cycles, HLS resource estimate, and whether it is predicted faster than the CPU and selected |
| `selected_variants.csv` | the selected designs of all benchmarks (one row per design): why selected, predicted and simulated time, timing result, resources, directives |
| `dse_csv_columns.md` | what every column of `dse/<benchmark>_dse.csv` means |
| `how_variants_are_selected.md` | the selection rule step by step, and the columns of `selected_variants.csv` |
| `../why_stencil3d_and_fft_are_not_faster.md` | analysis: where the time of these two benchmarks goes (computation or data movement) and what could make them faster |

## Status per benchmark (xc7k70tfbg676-1, CPU times -O3)

| benchmark | designs in the search | eligible (correct, see `dse_csv_columns.md`) | rejected by Vivado | predicted faster than the CPU | selected | selected with timing + power done |
|---|---:|---:|---:|---:|---:|---:|
| gemm | 263 | 193 | 5 | 51 | 9 | 6 |
| gemm_blocked | 271 | 243 | 3 | 108 | 11 | 4 |
| stencil2d | 258 | 235 | 21 | 50 | 9 | 1 |
| stencil3d | 255 | 237 | 25 | 0 | 0 | — |
| fft | 253 | 159 | 0 | 0 | 0 | — |
| aes | 231 | 231 | 0 | 29 | 6 | 4 |
| viterbi | **in progress** (see below) | | | | | |
| knn | **in progress**: search finished, tables being added | | | | | |

- **stencil3d, fft:** no design is faster than the CPU in the everything-in-DRAM scenario (full analysis:
  `../why_stencil3d_and_fft_are_not_faster.md`). [calculation] Fastest
  stencil3d design that Vivado accepted (V801, 1953 cycles): (1953 + 8263) x 10 ns + 51.632 µs = 153.79 µs > CPU
  144.07 µs. Of these 153.79 µs, the computation is only 19.53 µs; moving the data through the path (8263 cycles =
  82.63 µs) and the CPU reading the result from DRAM (51.632 µs) take the rest. fft: the fastest design (V1114) needs
  169.13 µs already without the path to the processor, CPU 62.82 µs.
- **Designs marked "not run yet on this part"** in `selected_variants.csv` (gemm 3, gemm_blocked 7, stencil2d 8,
  aes 2): they are running now. Two reasons: (1) rule R25 (smallest design among those faster than the CPU,
  `how_variants_are_selected.md` section 4) added gemm V1015 V1017 V1128, gemm_blocked V127 V178 V281, stencil2d V276
  V1121, aes V1215; (2) the selection now uses the -O3 CPU times (the earlier selection used -O2: gemm_blocked 1133.30 µs, stencil2d 297.80 µs,
  aes 4.37 µs; -O3: 843.28, 93.12, 5.20 µs). This changed which designs are faster than the CPU, and these designs
  have not yet gone through the simulation of the path, timing and power on this FPGA.
- **viterbi (in progress, 2026-11-09):** on this FPGA the reference design V0 did not finish in HLS within the time
  limit (1.5 h), so the checks "same interface as V0" and "same AXI transactions as V0" fail for every design. V0 alone
  is being run again, with unchanged directives and a 24 h limit; the table follows after that.
- **knn (in progress, 2026-11-09):** the search with the integer kernel of `../../benchmarks/knn/` is finished on this
  FPGA, including the path simulation, timing and power of its selected designs; the tables are being added.
- **In progress for every benchmark (2026-11-09):** (1) the FPGA side with the main coverage data set of
  `../../benchmarks/` (finished, tables being updated); (2) a study of the data interface (number of outstanding
  requests, AXI crossbar or none), whose result will become the one fixed interface of every design.
- The DSE used the earlier data set (`../../cpu_alone/data_used/`); the cycle count of a design does not depend on the input
  values.

## References

[1] Advanced Micro Devices, Inc., *Vitis High-Level Synthesis User Guide*, UG1399 (v2025.2), 2025. [Online]. Available: https://docs.amd.com/r/2025.2-English/ug1399-vitis-hls

[2] Advanced Micro Devices, Inc., *7 Series FPGAs Packaging and Pinout Product Specification*, UG475 (v1.20), Mar. 2024. [Online]. Available: https://docs.amd.com/v/u/en-US/ug475_7Series_Pkg_Pinout
