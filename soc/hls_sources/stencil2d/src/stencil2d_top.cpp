// Interface wrapper for MachSuite stencil/stencil2d. The kernel machsuite/stencil.c is UNCHANGED (int32 upstream).
//   read phase : orig and filter from the ACP into on-chip arrays, once      (no H1 re-reads)
//   compute    : original MachSuite stencil() on on-chip arrays
//   write phase: sol to the ACP, full 64-byte lines only                     (no H3 partial writes)
// The filter buffer is padded to one 64-B line (2 beats; elements 9..15 unused). sol starts at zero (static array,
// one call per run, H1) like MachSuite's harness, so the border the kernel does not write matches check.data.
// Interface pragmas = verified template of docs/report_fa.md §6 (same as benchmarks/gemm_ncubed/src/gemm_top.cpp).
#include "stencil2d_top.h"
extern "C" {
#include "stencil.h"
}

static TYPE from_bits(ap_uint<ELEM_BITS> b) { return (TYPE)(int32_t)b.to_uint(); }
static ap_uint<ELEM_BITS> to_bits(TYPE v) { return ap_uint<ELEM_BITS>((uint32_t)v); }

void stencil2d_top(const uint256_t *orig_in, const uint256_t *filter_in, uint256_t *sol_out) {
#pragma HLS INTERFACE mode=m_axi port=orig_in   bundle=gmem_rd offset=slave depth=S2D_BEATS \
    max_read_burst_length=2  num_read_outstanding=NUM_OUTSTANDING \
    max_write_burst_length=2 num_write_outstanding=1
#pragma HLS INTERFACE mode=m_axi port=filter_in bundle=gmem_rd offset=slave depth=S2D_F_BEATS \
    max_read_burst_length=2  num_read_outstanding=NUM_OUTSTANDING \
    max_write_burst_length=2 num_write_outstanding=1
#pragma HLS INTERFACE mode=m_axi port=sol_out   bundle=gmem_wr offset=slave depth=S2D_BEATS \
    max_write_burst_length=2 num_write_outstanding=NUM_OUTSTANDING \
    max_read_burst_length=2  num_read_outstanding=1
#pragma HLS INTERFACE mode=s_axilite port=orig_in   bundle=control
#pragma HLS INTERFACE mode=s_axilite port=filter_in bundle=control
#pragma HLS INTERFACE mode=s_axilite port=sol_out   bundle=control
#pragma HLS INTERFACE mode=s_axilite port=return    bundle=control
#pragma HLS INTERFACE mode=ap_ctrl_hs port=return

    static TYPE orig[S2D_N], sol[S2D_N], filter[S2D_F];

read_orig:
    for (int i = 0; i < S2D_BEATS; i++) {
#pragma HLS PIPELINE II=1
        uint256_t w = orig_in[i];
        for (int k = 0; k < ELEMS_PER_BEAT; k++)
            orig[i * ELEMS_PER_BEAT + k] = from_bits(w.range(ELEM_BITS * k + ELEM_BITS - 1, ELEM_BITS * k));
    }
read_filter:
    for (int i = 0; i < S2D_F_BEATS; i++) {
#pragma HLS PIPELINE II=1
        uint256_t w = filter_in[i];
        for (int k = 0; k < ELEMS_PER_BEAT; k++)
            if (i * ELEMS_PER_BEAT + k < S2D_F)
                filter[i * ELEMS_PER_BEAT + k] = from_bits(w.range(ELEM_BITS * k + ELEM_BITS - 1, ELEM_BITS * k));
    }

    stencil(orig, sol, filter);   // MachSuite kernel, unchanged

write_sol:
    for (int i = 0; i < S2D_BEATS; i++) {
#pragma HLS PIPELINE II=1
        uint256_t w;
        for (int k = 0; k < ELEMS_PER_BEAT; k++)
            w.range(ELEM_BITS * k + ELEM_BITS - 1, ELEM_BITS * k) = to_bits(sol[i * ELEMS_PER_BEAT + k]);
        sol_out[i] = w;
    }
}
