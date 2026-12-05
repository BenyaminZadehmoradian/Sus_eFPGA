// study generic_names (flow/studies/generic_names/make_generic.py, do not edit): src/stencil3d_top.cpp/tb/tb_stencil3d.cpp with generic names.
// stencil3d_top -> accel_top, gmem_rd -> read_port, gmem_wr -> write_port, arguments: c_in -> in1, orig_in -> in2, sol_out -> result
#pragma once
#include <ap_int.h>
#include <stdint.h>

typedef ap_uint<256> uint256_t;            // one AXI beat = 32 B

// MachSuite stencil/stencil3d (machsuite/stencil.h): TYPE int32_t, orig/sol 32 x 32 x 16, C[2]
#define ELEM_BITS      32
#define ELEMS_PER_BEAT (256 / ELEM_BITS)              // 8
#define S3D_N          (16 * 32 * 32)                 // 16384 elements = 64 KiB
#define S3D_BEATS      (S3D_N / ELEMS_PER_BEAT)       // 2048
#define S3D_C          2                              // coefficients (8 B)
#define S3D_C_BEATS    2                              // C buffer padded to one 64-B line (H3)

// Mode A (constant AXI ID, serialised): 1.  Mode B (ID-remapping bridge): 32.  docs/report_fa.md §6.4
#ifndef NUM_OUTSTANDING
#define NUM_OUTSTANDING 1
#endif

void accel_top(const uint256_t *in1, const uint256_t *in2, uint256_t *result);
