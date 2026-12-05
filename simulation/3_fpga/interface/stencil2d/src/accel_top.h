// study generic_names (flow/studies/generic_names/make_generic.py, do not edit): src/stencil2d_top.cpp/tb/tb_stencil2d.cpp with generic names.
// stencil2d_top -> accel_top, gmem_rd -> read_port, gmem_wr -> write_port, arguments: orig_in -> in1, filter_in -> in2, sol_out -> result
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

void accel_top(const uint256_t *in1, const uint256_t *in2, uint256_t *result);
