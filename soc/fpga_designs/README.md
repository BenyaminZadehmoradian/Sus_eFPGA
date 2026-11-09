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

## Status per benchmark (xc7k70tfbg676-1, CPU times -O3, updated 2026-11-09)

Every time, power and energy here uses the data of `../../benchmarks/` (main coverage set): the CPU times
(`../../cpu_alone/`) and every selected design marked "done" (FPGA side re-run with it, 2026-11-09). A selected design
not yet run with this data set is marked "not run yet with the main data set" (**in progress**). A design that Vivado rejected (100 MHz timing
not met, also after a second try with the documented high-effort directives) is replaced by the next design of the same
rule, as the selection method says; the new picks that have not been simulated yet are marked "not run yet on this part"
in `selected_variants.csv` (**in progress**).

| benchmark | designs in the search | eligible (correct, see `dse_csv_columns.md`) | rejected by Vivado | predicted faster than the CPU | selected | selected with timing + power done (main data set) |
|---|---:|---:|---:|---:|---:|---:|
| gemm | 263 | 193 | 5 | 51 | 9 | 9 |
| gemm_blocked | 271 | 243 | 4 | 107 | 10 | 10 |
| stencil2d | 258 | 235 | 26 | 45 | 10 | 2 (8 in progress) |
| stencil3d | 255 | 237 | 25 | 0 | 0 | — |
| fft | 253 | 159 | 0 | 0 | 0 | — |
| aes | 231 | 231 | 0 | 29 | 6 | 6 |
| knn | 212 | 146 | 3 | 58 | 5 | 0 (in progress) |
| viterbi | **in progress** (see below) | | | | | |

- **stencil3d, fft:** no design is faster than the CPU in the everything-in-DRAM scenario (full analysis:
  `../why_stencil3d_and_fft_are_not_faster.md`). [calculation] Fastest
  stencil3d design that Vivado accepted (V801, 1953 cycles): (1953 + 8263) x 10 ns + 51.632 µs = 153.79 µs > CPU
  144.07 µs. Of these 153.79 µs, the computation is only 19.53 µs; moving the data through the path (8263 cycles =
  82.63 µs) and the CPU reading the result from DRAM (51.632 µs) take the rest. fft: the fastest design (V1114) needs
  169.13 µs already without the path to the processor, CPU 62.82 µs.
- **Designs marked "not run yet with the main data set"** in `selected_variants.csv` (**in progress**): stencil2d 8 (the
  picks that replaced designs Vivado rejected) and knn 5 (its earlier runs used the earlier data set).
- **viterbi (in progress, 2026-11-09):** on this FPGA the reference design V0 did not finish in HLS within the time
  limit (1.5 h), so the checks "same interface as V0" and "same AXI transactions as V0" fail for every design. V0 alone
  is being run again, with unchanged directives and a 24 h limit; the table follows after that.
- **knn (2026-11-09):** the search with the integer kernel of `../../benchmarks/knn/` is in `dse/knn_dse.csv`; its 5
  selected designs are being run with the main data set (**in progress**).
- **In progress for every benchmark (2026-11-09):** a study of the data interface (number of outstanding requests, AXI
  crossbar or none), whose result will become the one fixed interface of every design.
- The design-space search (`dse/`) ran with an earlier data set of the same range (not kept here). It gives only cycle
  counts, resource estimates and correctness checks; a design's cycle count does not depend on the input values
  (checked: the 15 selected designs run with both data sets have identical cycle counts). Every selected design is
  re-run with the main data set before its timing, power and energy are reported.

## References

[1] Advanced Micro Devices, Inc., *Vitis High-Level Synthesis User Guide*, UG1399 (v2025.2), 2025. [Online]. Available: https://docs.amd.com/r/2025.2-English/ug1399-vitis-hls

[2] Advanced Micro Devices, Inc., *7 Series FPGAs Packaging and Pinout Product Specification*, UG475 (v1.20), Mar. 2024. [Online]. Available: https://docs.amd.com/v/u/en-US/ug475_7Series_Pkg_Pinout
