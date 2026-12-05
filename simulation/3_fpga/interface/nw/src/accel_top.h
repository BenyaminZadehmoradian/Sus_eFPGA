// study generic_names (flow/studies/generic_names/make_generic.py, do not edit): src/nw_top.cpp/tb/tb_nw.cpp with generic names.
// nw_top -> accel_top, gmem_rd -> read_port, gmem_wr -> write_port, arguments: seqA_in -> in1, seqB_in -> in2, aligned_out -> result
#pragma once
#include <ap_int.h>
#include <stdint.h>

typedef ap_uint<256> uint256_t;            // one AXI beat = 32 B

// MachSuite nw/nw is a char algorithm (char SEQA[128], SEQB[128] -> char alignedA[256], alignedB[256]; int scores):
// the integer version is the upstream kernel itself, no type change. Sizes = nw.h ALEN = BLEN = 128.
#define NW_SEQ_BYTES  128                  // SEQA, SEQB: 2 full 64-B lines each
#define NW_SEQ_BEATS  4
#define NW_ALN_BYTES  256                  // alignedA, alignedB: ALEN + BLEN = 4 lines each
#define NW_OUT_BYTES  512                  // result = alignedA then alignedB, 8 full lines (no H3 partial write)
#define NW_OUT_BEATS  16

// Mode A (constant AXI ID, serialised): 1.  Mode B (ID-remapping bridge): 32.  docs/report_fa.md §6.4
#ifndef NUM_OUTSTANDING
#define NUM_OUTSTANDING 1
#endif

void accel_top(const uint256_t *in1, const uint256_t *in2, uint256_t *result);
