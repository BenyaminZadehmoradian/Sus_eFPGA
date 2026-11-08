# Input range of each benchmark: LIM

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

The data files and how they cover this range: `coverage_sets.md`.
