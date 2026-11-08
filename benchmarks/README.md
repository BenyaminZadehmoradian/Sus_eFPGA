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
- `input.data`, `check.data` — MachSuite data format (`%%` sections). Each input value is drawn exactly uniformly
  (MachSuite PRNG, seed 1) from the whole range `[-LIM, LIM]` for which no intermediate result overflows `int32_t`;
  `report.txt` gives `LIM` and the proof (the all-`LIM` input fits, `LIM+1` overflows). The arrays have the fixed
  MachSuite sizes, so a data set does NOT contain every integer of the range, and `-LIM` / `LIM` themselves need not
  appear (e.g. gemm: 8192 values over 11585 integers, about 30 % of them; stencil3d: 16384 values over 3.6e8).
  Problem constants are kept (stencil3d `C`, fft twiddles). For knn every force is 0 with this data (`1/r2` of an
  integer distance above 1 is 0).
- `gen_data.c` — the generator of the two data files (needs `common/fullrange.h` and the original eFPGA-CPU tree for
  the reference kernels; see its header comment).

Not included: the `config` files of the `sustainable-cgras` set (Aladdin directives); the HLS directives of our
designs come with the results.
