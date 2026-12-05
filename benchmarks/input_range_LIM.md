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
| `viterbi` | init, transition, emission | path cost after 140 steps (only additions): 280 LIM | 7,669,584 | 2,147,483,520 / 2,147,483,800 |
| `aes` | key, text | bytes, no arithmetic overflow possible | 0 .. 255 | — |
| `nw` | SEQA, SEQB | characters, compared for equality only; scores \|M\| <= 256 | {a, c, g, t} | — |
| `spmv_ellpack` | nzval, vec | sum of the products of the longest row (10 slots): 10 LIM² | 14,654 | 2,147,397,160 / 2,147,690,250 |

Values that are constants of the problem are NOT replaced by random values and are not part of the range: the stencil3d
coefficients `C = {6, -1}` (3-D Laplacian). The viterbi observations are token numbers, so their range is simply all tokens, `[0, 63]`; the knn neighbour
list is computed from the positions (the 16 nearest atoms), not drawn.

knn is not in the table: since 2026-12-03 it is the fixed-point version, whose input range is MachSuite's own
(positions in [0, 20], 18 fractional bits) and whose intermediates are 64-bit; the bounds are in the comments of
`knn/md.h` and checked on the data in `knn/report.txt` (largest intermediate 2^51.97 of the 2^63 limit).

The data files and how they cover this range: `coverage_sets.md`.
