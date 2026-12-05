// study generic_names (flow/studies/generic_names/make_generic.py, do not edit): src/bbgemm_top.cpp/tb/tb_bbgemm.cpp with generic names.
// bbgemm_top -> accel_top, gmem_rd -> read_port, gmem_wr -> write_port, arguments: m1 -> in1, m2 -> in2, prod -> result
#pragma once
#include <ap_int.h>
#include <stdint.h>

typedef ap_uint<256> uint256_t;            // one AXI beat = 32 B

// Element type follows the MachSuite gemm.h that is on the include path:
//   machsuite/gemm.h                      -> TYPE double  (original)
//   variants/int32/gemm.h, variants/q/gemm.h -> TYPE int32_t (define GEMM_INT32)
#ifdef GEMM_INT32
#define ELEM_BITS 32
#else
#define ELEM_BITS 64
#endif

#define GEMM_N         4096                          // 64 x 64
#define ELEMS_PER_BEAT (256 / ELEM_BITS)             // 8 (int32) or 4 (double)
#define GEMM_BEATS     (GEMM_N / ELEMS_PER_BEAT)     // 512 (int32) or 1024 (double)

// Mode A (constant AXI ID, serialised): 1.  Mode B (ID-remapping bridge): 32.  docs/report_fa.md §6.4
#ifndef NUM_OUTSTANDING
#define NUM_OUTSTANDING 1
#endif

void accel_top(const uint256_t *in1, const uint256_t *in2, uint256_t *result);
