// study generic_names (flow/studies/generic_names/make_generic.py, do not edit): src/md_top.cpp/tb/tb_md.cpp with generic names.
// md_top -> accel_top, gmem_rd -> read_port, gmem_wr -> write_port, arguments: px_in -> in1, py_in -> in2, pz_in -> in3, nl_in -> in4, force_out -> result
#pragma once
#include <ap_int.h>
#include <stdint.h>

typedef ap_uint<256> uint256_t;            // one AXI beat = 32 B

// Position / force element type follows the md.h on the include path (bench.conf FMT):
//   variants/int32/md.h, variants/q/md.h -> int32_t (32-bit);  machsuite/md.h -> double (FMT_DOUBLE)
// NL is int32_t in every format.
#ifdef FMT_DOUBLE
#define ELEM_BITS 64
#else
#define ELEM_BITS 32
#endif
#define ELEMS_PER_BEAT (256 / ELEM_BITS)                 // 8 (int32) or 4 (double)
#define MD_ATOMS       256
#define MD_NL          (256 * 16)
#define MD_POS_BEATS   (MD_ATOMS / ELEMS_PER_BEAT)       // position_x / _y / _z
#define MD_NL_BEATS    (MD_NL / 8)                       // NL, 8 x int32 per beat
#define MD_OUT_BEATS   (3 * MD_ATOMS / ELEMS_PER_BEAT)   // out = force_x, force_y, force_z (256 each)

// Mode A (constant AXI ID, serialised): 1.  Mode B (ID-remapping bridge): 32.  docs/report_fa.md §6.4
#ifndef NUM_OUTSTANDING
#define NUM_OUTSTANDING 1
#endif

void accel_top(const uint256_t *in1, const uint256_t *in2, const uint256_t *in3, const uint256_t *in4,
            uint256_t *result);
