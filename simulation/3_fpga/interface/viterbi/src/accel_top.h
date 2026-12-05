// study generic_names (flow/studies/generic_names/make_generic.py, do not edit): src/viterbi_top.cpp/tb/tb_viterbi.cpp with generic names.
// viterbi_top -> accel_top, gmem_rd -> read_port, gmem_wr -> write_port, arguments: obs_in -> in1, init_in -> in2, tr_in -> in3, em_in -> in4, path_out -> result
#pragma once
#include <ap_int.h>
#include <stdint.h>

typedef ap_uint<256> uint256_t;            // one AXI beat = 32 B

// Probability element type follows the viterbi.h on the include path (bench.conf FMT):
//   variants/int32/viterbi.h, variants/q/viterbi.h -> int32_t (32-bit);  machsuite/viterbi.h -> double (FMT_DOUBLE)
// obs and path are uint8_t in every format (32 per beat).
#ifdef FMT_DOUBLE
#define ELEM_BITS 64
#else
#define ELEM_BITS 32
#endif
#define ELEMS_PER_BEAT (256 / ELEM_BITS)                       // 8 (int32) or 4 (double)
#define V_STATES       64
#define V_OBS          140
#define V_INIT_BEATS   (V_STATES / ELEMS_PER_BEAT)             // init[64]
#define V_MAT_BEATS    (V_STATES * V_STATES / ELEMS_PER_BEAT)  // transition[64*64], emission[64*64]
#define V_BYTE_BEATS   6                                       // obs / path: 140 B padded to 3 full 64-B lines (H3)

// Mode A (constant AXI ID, serialised): 1.  Mode B (ID-remapping bridge): 32.  docs/report_fa.md §6.4
#ifndef NUM_OUTSTANDING
#define NUM_OUTSTANDING 1
#endif

void accel_top(const uint256_t *in1, const uint256_t *in2, const uint256_t *in3, const uint256_t *in4,
                 uint256_t *result);
