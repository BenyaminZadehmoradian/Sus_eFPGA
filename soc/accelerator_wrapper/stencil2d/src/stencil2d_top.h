#pragma once
#include <ap_int.h>
#include <stdint.h>

typedef ap_uint<256> uint256_t;            // one AXI beat = 32 B

// MachSuite stencil/stencil2d (machsuite/stencil.h): TYPE int32_t, orig/sol 128 x 64, filter 9
#define ELEM_BITS      32
#define ELEMS_PER_BEAT (256 / ELEM_BITS)              // 8
#define S2D_N          (128 * 64)                     // 8192 elements = 32 KiB
#define S2D_BEATS      (S2D_N / ELEMS_PER_BEAT)       // 1024
#define S2D_F          9                              // filter elements (36 B)
#define S2D_F_BEATS    2                              // filter buffer padded to one 64-B line (H3)

// Mode A (constant AXI ID, serialised): 1.  Mode B (ID-remapping bridge): 32.  docs/report_fa.md §6.4
#ifndef NUM_OUTSTANDING
#define NUM_OUTSTANDING 1
#endif

void stencil2d_top(const uint256_t *orig_in, const uint256_t *filter_in, uint256_t *sol_out);
