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

void md_top(const uint256_t *px_in, const uint256_t *py_in, const uint256_t *pz_in, const uint256_t *nl_in,
            uint256_t *force_out);
