# Benchmarks (integer versions)

The MachSuite kernels [1] that are faster on the SoC than on the CPU alone, in their integer form (`int32_t`; aes works on bytes, `uint8_t`), with the input data and the
expected output. The same kernel and the same data are used on both sides of the eFPGA-CPU comparison: the FPGA side
(Vitis HLS, C/RTL co-simulation, Vivado) and the CPU side (Sniper). One folder per benchmark; the problem sizes are
the MachSuite ones.

| folder | MachSuite kernel | size | change against MachSuite for the integer version |
|---|---|---|---|
| `gemm` | gemm/ncubed | 64 x 64 matrices | `TYPE double` -> `int32_t` (gemm.h) |
| `gemm_blocked` | gemm/blocked | 64 x 64 matrices, blocks of 8 | `TYPE double` -> `int32_t` (gemm.h) |
| `stencil2d` | stencil/stencil2d | 128 x 64 image, 3 x 3 filter | none (integer upstream) |
| `stencil3d` | stencil/stencil3d | 32 x 32 x 16 grid (height x col x row) | none (integer upstream) |
| `viterbi` | viterbi/viterbi | 64 states, 64 tokens, 140 observations | `TYPE double` -> `int32_t` (viterbi.h) |
| `knn` | md/knn | 256 atoms, 16 neighbours each | fixed point in `int32_t` (since 2026-12-03): positions with 18 fractional bits, forces with 26; 64-bit intermediates, `1.0/x` -> `2^62/x`, a shift back after every multiply; `lj1`, `lj2` = 1.5 and 2.0 exactly; a pair at distance 0 is skipped (md.c / md.h comments) |
| `aes` | aes/aes | AES-256, one 16-byte block | none (byte kernel upstream) |
| `nw` | nw/nw | two DNA sequences of 128 characters (Needleman-Wunsch alignment, 129 x 129 score matrix) | none (char + int upstream) |
| `spmv_ellpack` | spmv/ellpack | 494 x 494 sparse matrix (IEEE 494-bus), 10 slots per row, 1666 nonzeros | `TYPE double` -> `int32_t` (spmv.h) |

## The other MachSuite kernels

MachSuite [1] has 19 kernels. These were tested in the same way (integer version, whole input range, design-space
search on xc7k70tfbg676-1) but no FPGA design was faster than the CPU alone, so they have no folder here and no implemented
design; their search tables are in `../3_fpga/design_space/data/dse/`: fft/strided, sort/radix, sort/merge, kmp, bfs/bulk,
bfs/queue, spmv/crs and md/grid.

Two are not used, because no meaningful integer version exists:

| MachSuite kernel | why it is not used |
|---|---|
| backprop/backprop | training of a neural network: `exp` and a softmax on `double` values (`net_outputs[i] = exp(-activations[i])/sum`); an integer version would not compute the same thing |
| fft/transpose | its twiddle factors are computed inside the kernel with `cos` / `sin`; in integers they round to −1, 0 and 1, so the result is no longer an FFT |

**nw and spmv_ellpack** have no coverage sets: their `input.data` / `check.data` are the full-range data set (every
value of the allowed range equally likely, drawn independently, MachSuite PRNG seed 1), the same data on both sides
(CPU and FPGA). For nw the "range" is the alphabet {a, c, g, t} of MachSuite's `generate.c`; spmv_ellpack keeps the
upstream matrix structure (`cols`) and draws `nzval` and `vec` in `[-LIM, LIM]` (`input_range_LIM.md`).

## Other files of this folder

| file | content |
|---|---|
| `input_range_LIM.md` | the input range `[-LIM, LIM]` of each benchmark: what LIM is, how it was found, the value per benchmark |
| `coverage_sets.md` | the `cover/` folders: extra data sets so that together they hold every allowed input value; coverage per benchmark |
| `common/fullrange.h` | the data generator shared by every `gen_data.c` |
| `common/support.c` | MachSuite's unchanged `support.c` (reading the `%%`-separated `.data` files), the same in every MachSuite benchmark; needed to build the CPU and the FPGA test programs (`../2_cpu_alone/worked_example.md`, `../4_soc/worked_example.md`); its licence is `common/LICENSE.MachSuite` |

## Files in each folder

- `<kernel>.c`, `<kernel>.h` — the kernel exactly as it was run. MachSuite file names are kept (`gemm.c`, `stencil.c`,
  `md.c`, ...) so the `#include`s work unchanged; `knn` therefore has `md.c` / `md.h`.
- `support.h` — the MachSuite header the kernel headers include (data-file reading/writing, PRNG). `LICENSE.MachSuite`
  is the MachSuite license.
- `input.data` — the inputs of the MAIN data set, in the MachSuite format: one section per kernel argument, each starting
  with a `%%` line, one value per line, sections in the order of the kernel's arguments:

  | folder | sections of `input.data` (number of values) |
  |---|---|
  | `gemm`, `gemm_blocked` | m1 (4096), m2 (4096) |
  | `stencil2d` | orig (8192), filter (9) |
  | `stencil3d` | C (2), orig (16384) |
  | `viterbi` | obs (140), init (64), transition (4096), emission (4096) |
  | `knn` | position x (256), y (256), z (256), neighbour list NL (4096 = 256 x 16 atom indices) |
  | `aes` | key (32 bytes), text block (16 bytes) |
  | `nw` | SEQA (one line of 128 characters), SEQB (one line of 128 characters) |
  | `spmv_ellpack` | nzval (4940 = 494 x 10 slots, padding slots 0), cols (4940 column indices, the upstream matrix), vec (494) |

- `check.data` — the output of THIS integer kernel on `input.data` (same format): gemm prod (4096), stencil2d / stencil3d
  sol (8192 / 16384), viterbi path (140 states), knn force x, y, z
  (256 each, 26 fractional bits), aes ciphertext (16 bytes), nw alignedA and alignedB (one line of 256 characters each; `check_u8.data` = the
  same characters as 512 numbers, read by the check of the FPGA output), spmv_ellpack out (494). A run is correct when its output equals `check.data` exactly. Each value was
  also checked against a 64-bit copy of the kernel (no overflow anywhere).
- `ref.data` — the reference output in real numbers (text, 17 significant digits) for measuring the error of the integer
  version: gemm, viterbi, knn = the UNCHANGED MachSuite `double` kernel on the same inputs; stencil2d / stencil3d = the exact result (MachSuite is integer already); spmv_ellpack = the UNCHANGED MachSuite `double`
  kernel; nw = an independent textbook Needleman-Wunsch (in `gen_data.c`); aes = OpenSSL AES-256-ECB [2]. For gemm,
  stencil2d, stencil3d, viterbi, aes, nw and spmv_ellpack the integer output equals the reference exactly. knn differs by
  the rounding of the fixed-point format: largest absolute error 6.3e-7 on forces up to 0.56, inside MachSuite's own check
  tolerance 1e-6 (`report.txt`).
- `report.txt` — how the data were made and checked, one line per item:
  `inputs` (which arrays, which range), `range limit` (the LIM rule and the all-LIM / all-(LIM+1) check of `input_range_LIM.md`),
  `rejected raw draws` (PRNG draws thrown away to keep the values exactly uniform), `largest |intermediate| seen` on this
  data, `check.data` (integer kernel = 64-bit copy), `coverage` (see `coverage_sets.md`), and the error against `ref.data` (count of
  values not equal, largest absolute error, relative L2 error). knn also gives the number of rejected atom positions
  (two atoms closer than 1.049, the MachSuite rule) and the smallest neighbour distance; aes the check against the
  FIPS-197 example of MachSuite.
- `gen_data.c` — the program that made the files above (uses `common/fullrange.h`). It is built inside the eFPGA-CPU
  project, which also has the upstream reference kernels: `flow/data/make_cover.sh` compiles every generator with gcc and
  the undefined-behaviour sanitizer (an int32 overflow stops it) and writes every data set.
- `cover/set_<k>/` (only gemm, gemm_blocked, stencil2d, aes) — extra data sets, see `coverage_sets.md`.

Status (2026-11-09): every result in this repository uses the data of this folder (`input.data` / `check.data` = the
main coverage set): the CPU results (`../2_cpu_alone/`, `../4_soc/cpu_reads_result.md`) and every FPGA design that has timing,
power and energy (`../3_fpga/design_space/data/selected_variants_detail.csv` "done", `../5_sustainability/`). Designs not yet run with
it are marked **in progress** there. The one exception is the design-space search table (`../3_fpga/design_space/data/`):
its cycle counts and correctness checks come from runs with an earlier data set of the same range; a design's cycle
count does not depend on the input values (checked: the 15 designs run with both sets have identical cycle counts).

## References

[1] B. Reagen, R. Adolf, Y. S. Shao, G.-Y. Wei, and D. Brooks, "MachSuite: Benchmarks for accelerator design and customized architectures," in *Proc. IEEE Int. Symp. Workload Characterization (IISWC)*, Raleigh, NC, USA, 2014, pp. 110–119.

[2] The OpenSSL Project, "OpenSSL: Cryptography and SSL/TLS toolkit." [Online]. Available: https://www.openssl.org
