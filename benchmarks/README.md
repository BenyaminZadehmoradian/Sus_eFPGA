# Benchmarks (integer versions)

Eight MachSuite kernels in their integer form (`int32_t`; aes works on bytes, `uint8_t`), with the input data and the
expected output. The same kernel and the same data are used on both sides of the eFPGA-CPU comparison: the FPGA side
(Vitis HLS, C/RTL co-simulation, Vivado) and the CPU side (Sniper). One folder per benchmark; the problem sizes are
the MachSuite ones.

| folder | MachSuite kernel | size | change against MachSuite for the integer version |
|---|---|---|---|
| `gemm` | gemm/ncubed | 64 x 64 matrices | `TYPE double` -> `int32_t` (gemm.h) |
| `gemm_blocked` | gemm/blocked | 64 x 64 matrices, blocks of 8 | `TYPE double` -> `int32_t` (gemm.h) |
| `stencil2d` | stencil/stencil2d | 128 x 64 image, 3 x 3 filter | none (integer upstream) |
| `stencil3d` | stencil/stencil3d | 32 x 32 x 16 grid (height x col x row) | none (integer upstream) |
| `fft` | fft/strided | 1024 complex points | `double` -> `TYPE` = `int32_t` (fft.c, fft.h); twiddles = the upstream values rounded to -1, 0 or 1 |
| `viterbi` | viterbi/viterbi | 64 states, 64 tokens, 140 observations | `TYPE double` -> `int32_t` (viterbi.h) |
| `knn` | md/knn | 256 atoms, 16 neighbours each | `TYPE double` -> `int32_t`; `r2inv = 1/(...)` instead of `1.0/(...)`; `lj1 1`, `lj2 2` (were 1.5, 2.0); a pair at distance 0 is skipped |
| `aes` | aes/aes | AES-256, one 16-byte block | none (byte kernel upstream) |

## What LIM is

All arithmetic of the integer kernels is done in 32-bit integers, which hold values up to `INT32_MAX` = 2,147,483,647.
If an input is too large, some intermediate result (a product, a partial sum) goes past that limit and the result is
wrong (overflow). `LIM` is the largest input magnitude for which this can NOT happen, for ANY input whose values all lie
in `[-LIM, LIM]`. It is found from the kernel's largest intermediate result and checked both ways with a 64-bit copy of
the kernel: an input with every value at `LIM` stays inside `int32_t`, the same input at `LIM + 1` goes past it. So the
range is as large as possible ("tight") and still safe.

| folder | inputs in `[-LIM, LIM]` | largest intermediate result | LIM | worst input at LIM / at LIM+1 |
|---|---|---|---:|---|
| `gemm`, `gemm_blocked` | m1, m2 | sum of 64 products m1 x m2: 64 LIM² | 5,792 | 2,147,024,896 / 2,147,766,336 |
| `stencil2d` | orig, filter | sum of 9 products filter x orig: 9 LIM² | 15,446 | 2,147,210,244 / 2,147,488,281 |
| `stencil3d` | orig | 6 x centre - sum of 6 neighbours: 12 LIM | 178,956,970 | 2,147,483,640 / 2,147,483,652 |
| `fft` | real, img | largest butterfly value: LIM x 3388 (sum of the absolute coefficients of the worst intermediate, traced through all 10 stages) | 633,849 | 2,147,480,412 / 2,147,483,800 |
| `viterbi` | init, transition, emission | path cost after 140 steps (only additions): 280 LIM | 7,669,584 | 2,147,483,520 / 2,147,483,800 |
| `knn` | x, y, z | squared distance of two opposite corners: 12 LIM² | 13,377 | 2,147,329,548 / 2,147,650,608 |
| `aes` | key, text | bytes, no arithmetic overflow possible | 0 .. 255 | — |

Values that are constants of the problem are NOT replaced by random values and are not part of the range: the stencil3d
coefficients `C = {6, -1}` (3-D Laplacian) and the fft twiddle factors (cos / -sin, rounded to -1, 0, 1 in the integer
version). The viterbi observations are token numbers, so their range is simply all tokens, `[0, 63]`; the knn neighbour
list is computed from the positions (the 16 nearest atoms), not drawn.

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
  | `fft` | real (1024), img (1024), real_twid (512), img_twid (512) |
  | `viterbi` | obs (140), init (64), transition (4096), emission (4096) |
  | `knn` | position x (256), y (256), z (256), neighbour list NL (4096 = 256 x 16 atom indices) |
  | `aes` | key (32 bytes), text block (16 bytes) |

- `check.data` — the output of THIS integer kernel on `input.data` (same format): gemm prod (4096), stencil2d / stencil3d
  sol (8192 / 16384), fft real and img (1024 + 1024; fft works in place), viterbi path (140 states), knn force x, y, z
  (256 each), aes ciphertext (16 bytes). A run is correct when its output equals `check.data` exactly. Each value was
  also checked against a 64-bit copy of the kernel (no overflow anywhere).
- `ref.data` — the reference output in real numbers (text, 17 significant digits) for measuring the error of the integer
  version: gemm, fft, viterbi, knn = the UNCHANGED MachSuite `double` kernel on the same inputs (fft with the exact
  twiddles); stencil2d / stencil3d = the exact result (MachSuite is integer already); aes = OpenSSL AES-256-ECB. For gemm,
  stencil2d, stencil3d, viterbi and aes the integer output equals the reference exactly. fft differs (rounded twiddles
  give a different transform) and knn differs (the integer kernel gives force 0, the double kernel tiny forces around
  1e-20): that is the error of the integer format, listed in `report.txt`.
- `report.txt` — how the data were made and checked, one line per item:
  `inputs` (which arrays, which range), `range limit` (the LIM rule and the all-LIM / all-(LIM+1) check above),
  `rejected raw draws` (PRNG draws thrown away to keep the values exactly uniform), `largest |intermediate| seen` on this
  data, `check.data` (integer kernel = 64-bit copy), `coverage` (see below), and the error against `ref.data` (count of
  values not equal, largest absolute error, relative L2 error). knn also gives the number of rejected atom positions
  (two atoms closer than 1.049, the MachSuite rule) and the smallest neighbour distance; aes the check against the
  FIPS-197 example of MachSuite.
- `gen_data.c` — the program that made the files above (uses `common/fullrange.h`). It is built inside the eFPGA-CPU
  project, which also has the upstream reference kernels: `flow/data/make_cover.sh` compiles every generator with gcc and
  the undefined-behaviour sanitizer (an int32 overflow stops it) and writes every data set.
- `cover/set_<k>/` (only gemm, gemm_blocked, stencil2d, knn, aes) — extra data sets, see the next section.

## The `cover/` folder: extra data sets so that every input value is tested

**The problem.** An input array has a fixed number of places, and the range of allowed values can be larger than that.
Example, gemm: every input may be any whole number from -5,792 to 5,792, which is 11,585 different values, but the two
input matrices together have only 64 x 64 x 2 = 8,192 places. One run therefore cannot contain every allowed value.

**The solution.** The values are split over several data sets:
- the **main set** is `input.data` in the benchmark folder itself (for gemm: 8,192 different values of the 11,585);
- the **extra sets** are `cover/set_1/`, `cover/set_2/`, ... (for gemm one extra set with the 3,393 values that did not
  fit, filled up with values from the main set).

All sets together contain every allowed value at least once. Running the kernel on every set therefore tests it on
every possible input value.

| folder | sets needed (main + extra) | extra sets in `cover/` |
|---|---:|---|
| `gemm`, `gemm_blocked` | 2 | `set_1` |
| `stencil2d` | 4 | `set_1` .. `set_3` |
| `aes` | 6 | `set_1` .. `set_5` |
| `knn` | 35 | `set_1` .. `set_34` |

Each extra set has the same four files as the main set (`input.data`, `check.data`, `ref.data`, `report.txt`).

**What they are used for.** Only to check that the output is correct: on every set the kernel output must equal that
set's `check.data` exactly (done for all 52 sets, every one correct). Time, power and energy are measured with the main
set only: in this model the time does not depend on the values, and a full simulation of every set would cost many
times more.

**Why fft, stencil3d and viterbi have no `cover/` folder.** Their range has millions of values (fft 1,267,699, stencil3d
357,913,941, viterbi costs 15,339,169) for a few thousand places; covering it would need about 620, 21,846 and 1,859
sets. There the main set is spread evenly over the whole range and always contains both ends. (The viterbi observations,
64 token numbers in 140 places, are all in the main set.)

## Coverage of the input range

The inputs are spread over `[-LIM, LIM]` as much as the array sizes allow (`common/fullrange.h`, `fr_cover`): no value
is repeated inside a data set, both ends `-LIM` and `LIM` are always in the main set, and where the range is small enough,
several sets are made that together hold every value of the range (a random order of all values of the range, cut into
pieces of one set's size). Where it is too large, the range is cut into as many equal pieces as there are input values
and one value is drawn in each piece. Counted on the files:

| folder | input values per set | values in the range | main set: different values | sets | all sets together |
|---|---:|---:|---:|---:|---:|
| `gemm`, `gemm_blocked` | 8192 | 11,585 | 8192 (70.71 %) | 2 | 100 % |
| `stencil2d` | 8201 | 30,893 | 8201 (26.55 %) | 4 | 100 % |
| `aes` | 48 bytes | 256 | 48 (18.75 %) | 6 | 100 % |
| `knn` (x, y, z) | 768 | 26,755 | 768 (2.87 %) | 35 | 100 % |
| `viterbi` obs | 140 | 64 | 64 (100 %) | 1 | 100 % |
| `viterbi` init, transition, emission | 8256 | 15,339,169 | 8256 (0.054 %) | 1 | 0.054 % |
| `fft` real, img | 2048 | 1,267,699 | 2048 (0.16 %) | 1 | 0.16 % |
| `stencil3d` | 16,384 | 357,913,941 | 16,384 (0.0046 %) | 1 | 0.0046 % |

Covering fft, stencil3d and the viterbi costs completely would need about 620, 21,846 and 1,859 data sets.

Status: the CPU results now in `../cpu/` and `../soc/` were made with the earlier data set of the same range, whose
values were drawn WITH repetition (in `../cpu/data_used/`). The runs with the data of this folder are running and will
replace them.
