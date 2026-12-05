// study generic_names (flow/studies/generic_names/make_generic.py, do not edit): src/stencil3d_top.cpp/tb/tb_stencil3d.cpp with generic names.
// stencil3d_top -> accel_top, gmem_rd -> read_port, gmem_wr -> write_port, arguments: c_in -> in1, orig_in -> in2, sol_out -> result
// Interface wrapper for MachSuite stencil/stencil3d. The kernel machsuite/stencil.c is UNCHANGED (int32 upstream).
//   read phase : C and orig from the ACP into on-chip arrays, once           (no H1 re-reads)
//   compute    : original MachSuite stencil3d() on on-chip arrays (it writes every element of sol)
//   write phase: sol to the ACP, full 64-byte lines only                     (no H3 partial writes)
// The C buffer is padded to one 64-B line (2 beats; elements 2..15 unused).
// Interface pragmas = verified template of docs/report_fa.md §6 (same interface as every wrapper).
#include "accel_top.h"
extern "C" {
#include "stencil.h"
}

static TYPE from_bits(ap_uint<ELEM_BITS> b) { return (TYPE)(int32_t)b.to_uint(); }
static ap_uint<ELEM_BITS> to_bits(TYPE v) { return ap_uint<ELEM_BITS>((uint32_t)v); }

void accel_top(const uint256_t *in1, const uint256_t *in2, uint256_t *result) {
#pragma HLS INTERFACE mode=m_axi port=in1    bundle=read_port offset=slave depth=S3D_C_BEATS \
    max_read_burst_length=2  num_read_outstanding=NUM_OUTSTANDING \
    max_write_burst_length=2 num_write_outstanding=1
#pragma HLS INTERFACE mode=m_axi port=in2 bundle=read_port offset=slave depth=S3D_BEATS \
    max_read_burst_length=2  num_read_outstanding=NUM_OUTSTANDING \
    max_write_burst_length=2 num_write_outstanding=1
#pragma HLS INTERFACE mode=m_axi port=result bundle=write_port offset=slave depth=S3D_BEATS \
    max_write_burst_length=2 num_write_outstanding=NUM_OUTSTANDING \
    max_read_burst_length=2  num_read_outstanding=1
#pragma HLS INTERFACE mode=s_axilite port=in1    bundle=control
#pragma HLS INTERFACE mode=s_axilite port=in2 bundle=control
#pragma HLS INTERFACE mode=s_axilite port=result bundle=control
#pragma HLS INTERFACE mode=s_axilite port=return  bundle=control
#pragma HLS INTERFACE mode=ap_ctrl_hs port=return

    static TYPE C[S3D_C], orig[S3D_N], sol[S3D_N];

read_c:
    for (int i = 0; i < S3D_C_BEATS; i++) {
#pragma HLS PIPELINE II=1
        uint256_t w = in1[i];
        for (int k = 0; k < ELEMS_PER_BEAT; k++)
            if (i * ELEMS_PER_BEAT + k < S3D_C)
                C[i * ELEMS_PER_BEAT + k] = from_bits(w.range(ELEM_BITS * k + ELEM_BITS - 1, ELEM_BITS * k));
    }
read_orig:
    for (int i = 0; i < S3D_BEATS; i++) {
#pragma HLS PIPELINE II=1
        uint256_t w = in2[i];
        for (int k = 0; k < ELEMS_PER_BEAT; k++)
            orig[i * ELEMS_PER_BEAT + k] = from_bits(w.range(ELEM_BITS * k + ELEM_BITS - 1, ELEM_BITS * k));
    }

    stencil3d(C, orig, sol);   // MachSuite kernel, unchanged

write_sol:
    for (int i = 0; i < S3D_BEATS; i++) {
#pragma HLS PIPELINE II=1
        uint256_t w;
        for (int k = 0; k < ELEMS_PER_BEAT; k++)
            w.range(ELEM_BITS * k + ELEM_BITS - 1, ELEM_BITS * k) = to_bits(sol[i * ELEMS_PER_BEAT + k]);
        result[i] = w;
    }
}
