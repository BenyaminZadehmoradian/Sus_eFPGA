#pragma once
#include <ap_int.h>
#include <stdint.h>

typedef ap_uint<256> uint256_t;            // one AXI beat = 32 B

// int32 version only (variants/int32/spmv.h: TYPE int32_t); cols is int32_t upstream.
// Every buffer is padded to whole 64-byte lines (16 x int32 = 2 beats); the padding is zero and never used.
#define SPMV_N          494                                    // machsuite/spmv.h N
#define SPMV_L          10                                     // machsuite/spmv.h L (slots per row)
#define ELEMS_PER_BEAT  8                                      // 8 x int32 per 256-bit beat
#define LINE_BEATS(n)   ((((n) + 15) / 16) * 2)                // beats of n int32 padded to whole 64-B lines
#define SPMV_NZ_BEATS   LINE_BEATS(SPMV_N * SPMV_L)            // nzval, cols: 309 lines = 618 beats
#define SPMV_VEC_BEATS  LINE_BEATS(SPMV_N)                     // vec, out: 31 lines = 62 beats

// Mode A (constant AXI ID, serialised): 1.  Mode B (ID-remapping bridge): 32.  docs/report_fa.md §6.4
#ifndef NUM_OUTSTANDING
#define NUM_OUTSTANDING 1
#endif

void spmv_ellpack_top(const uint256_t *nzval_in, const uint256_t *cols_in, const uint256_t *vec_in, uint256_t *y_out);
