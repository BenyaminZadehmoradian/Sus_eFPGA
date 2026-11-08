# Benchmarks (integer versions)

Eight MachSuite kernels in their integer (`int32_t`, aes: `uint8_t`) form, with the input and the expected output
used for both the FPGA (Vitis HLS) and the CPU (Sniper) runs of the eFPGA-CPU project. One folder per benchmark,
named as in the `sustainable-cgras` benchmark set; problem sizes are the MachSuite ones.

| folder | MachSuite kernel | size | change against MachSuite for the integer version |
|---|---|---|---|
| `gemm` | gemm/ncubed | 64 x 64 | `TYPE double` -> `int32_t` (gemm.h) |
| `gemm_blocked` | gemm/blocked | 64 x 64, block 8 | `TYPE double` -> `int32_t` (gemm.h) |
| `stencil2d` | stencil/stencil2d | 128 x 64, 3 x 3 filter | none (integer upstream) |
| `stencil3d` | stencil/stencil3d | 32 x 32 x 16 (height x col x row) | none (integer upstream) |
| `fft` | fft/strided | 1024 points | `double` -> `TYPE` = `int32_t` (fft.c, fft.h); twiddles = upstream values rounded to -1, 0, 1 |
| `viterbi` | viterbi/viterbi | 64 states, 64 tokens, 140 steps | `TYPE double` -> `int32_t` (viterbi.h) |
| `knn` | md/knn | 256 atoms, 16 neighbours | `TYPE double` -> `int32_t`; `r2inv = 1/(...)` instead of `1.0/(...)`; `lj1 1`, `lj2 2` (were 1.5, 2.0); a pair at distance 0 is skipped |
| `aes` | aes/aes | AES-256, one 16-byte block | none (byte kernel upstream) |

Files in each folder:

- `<kernel>.c`, `<kernel>.h`, `support.h` — the kernel exactly as it was run (MachSuite file names kept, so the
  `#include`s work unchanged; `LICENSE.MachSuite` is the MachSuite license).
- `input.data`, `check.data`, `report.txt` — the MAIN data set (MachSuite `%%` section format). Inputs cover as much of
  the overflow-free range `[-LIM, LIM]` as possible: no value is repeated inside the set and both ends `-LIM` and
  `LIM` are always in it (`report.txt`: `LIM`, the overflow proof — the all-`LIM` input fits, `LIM+1` overflows —
  and a `coverage` line). Problem constants are kept (stencil3d `C`, fft twiddles; knn neighbour list from the
  positions). For knn every force is 0 with this data (`1/r2` of an integer distance above 1 is 0).
- `cover/set_<k>/` — further data sets where the sets together can hold EVERY value of the range; they are for
  checking the output only (the main set is the one used for time, power and energy).
- `gen_data.c` — the generator (`common/fullrange.h`, `fr_cover`; the original eFPGA-CPU tree builds it:
  `flow/data/make_cover.sh`, gcc with UBSan and the generator's own int64 overflow checks for every set).

Coverage of the input range (counted on the files):

| folder | free inputs per set | range size | main set: distinct values | sets | all sets together |
|---|---:|---:|---:|---:|---:|
| `gemm`, `gemm_blocked` | 8192 | 11,585 | 8192 (70.71 %) | 2 | 100 % |
| `stencil2d` | 8201 | 30,893 | 8201 (26.55 %) | 4 | 100 % |
| `aes` | 48 bytes | 256 | 48 (18.75 %) | 6 | 100 % |
| `knn` (x, y, z) | 768 | 26,755 | 768 (2.87 %) | 35 | 100 % |
| `viterbi` obs | 140 | 64 | 64 (100 %) | 1 | 100 % |
| `viterbi` init, transition, emission | 8256 | 15,339,169 | 8256 (0.054 %) | 1 | 0.054 % |
| `fft` real, img | 2048 | 1,267,699 | 2048 (0.16 %) | 1 | 0.16 % |
| `stencil3d` | 16,384 | 357,913,941 | 16,384 (0.0046 %) | 1 | 0.0046 % |

For fft, stencil3d and the viterbi probabilities full coverage would need about 620, 21,846 and 1,859 data sets; there
the main set is spread evenly over the range (one value in each of n equal strata) with both ends included.

Not included: the `config` files of the `sustainable-cgras` set (Aladdin directives); the HLS directives of our
designs come with the results.
