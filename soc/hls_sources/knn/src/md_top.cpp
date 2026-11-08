// Interface wrapper for MachSuite md/knn, all three number formats (bench.conf FMT: int32, q, double).
// The kernel (variants/<FMT>/md.c or machsuite/md.c) is called unchanged on on-chip arrays.
//   read phase : position_x/_y/_z and NL from the ACP into on-chip arrays, once         (no H1 re-reads)
//   compute    : md_kernel()
//   write phase: one output buffer = force_x, force_y, force_z (256 each), full 64-byte lines only  (no H3)
// Interface pragmas = verified template of docs/report_fa.md §6 (same as benchmarks/gemm_ncubed/src/gemm_top.cpp).
#include "md_top.h"
extern "C" {
#include "md.h"
}

#ifdef FMT_DOUBLE
static TYPE from_bits(ap_uint<ELEM_BITS> b) { union { unsigned long long u; double d; } c; c.u = b.to_uint64(); return c.d; }
static ap_uint<ELEM_BITS> to_bits(TYPE v) { union { unsigned long long u; double d; } c; c.d = v; return ap_uint<ELEM_BITS>(c.u); }
#else
static TYPE from_bits(ap_uint<ELEM_BITS> b) { return (TYPE)(int32_t)b.to_uint(); }
static ap_uint<ELEM_BITS> to_bits(TYPE v) { return ap_uint<ELEM_BITS>((uint32_t)v); }
#endif

void md_top(const uint256_t *px_in, const uint256_t *py_in, const uint256_t *pz_in, const uint256_t *nl_in,
            uint256_t *force_out) {
#pragma HLS INTERFACE mode=m_axi port=px_in     bundle=gmem_rd offset=slave depth=MD_POS_BEATS \
    max_read_burst_length=2  num_read_outstanding=NUM_OUTSTANDING \
    max_write_burst_length=2 num_write_outstanding=1
#pragma HLS INTERFACE mode=m_axi port=py_in     bundle=gmem_rd offset=slave depth=MD_POS_BEATS \
    max_read_burst_length=2  num_read_outstanding=NUM_OUTSTANDING \
    max_write_burst_length=2 num_write_outstanding=1
#pragma HLS INTERFACE mode=m_axi port=pz_in     bundle=gmem_rd offset=slave depth=MD_POS_BEATS \
    max_read_burst_length=2  num_read_outstanding=NUM_OUTSTANDING \
    max_write_burst_length=2 num_write_outstanding=1
#pragma HLS INTERFACE mode=m_axi port=nl_in     bundle=gmem_rd offset=slave depth=MD_NL_BEATS \
    max_read_burst_length=2  num_read_outstanding=NUM_OUTSTANDING \
    max_write_burst_length=2 num_write_outstanding=1
#pragma HLS INTERFACE mode=m_axi port=force_out bundle=gmem_wr offset=slave depth=MD_OUT_BEATS \
    max_write_burst_length=2 num_write_outstanding=NUM_OUTSTANDING \
    max_read_burst_length=2  num_read_outstanding=1
#pragma HLS INTERFACE mode=s_axilite port=px_in     bundle=control
#pragma HLS INTERFACE mode=s_axilite port=py_in     bundle=control
#pragma HLS INTERFACE mode=s_axilite port=pz_in     bundle=control
#pragma HLS INTERFACE mode=s_axilite port=nl_in     bundle=control
#pragma HLS INTERFACE mode=s_axilite port=force_out bundle=control
#pragma HLS INTERFACE mode=s_axilite port=return    bundle=control
#pragma HLS INTERFACE mode=ap_ctrl_hs port=return

    static TYPE px[MD_ATOMS], py[MD_ATOMS], pz[MD_ATOMS], fx[MD_ATOMS], fy[MD_ATOMS], fz[MD_ATOMS];
    static int32_t nl[MD_NL];

read_px:
    for (int i = 0; i < MD_POS_BEATS; i++) {
#pragma HLS PIPELINE II=1
        uint256_t w = px_in[i];
        for (int k = 0; k < ELEMS_PER_BEAT; k++)
            px[i * ELEMS_PER_BEAT + k] = from_bits(w.range(ELEM_BITS * k + ELEM_BITS - 1, ELEM_BITS * k));
    }
read_py:
    for (int i = 0; i < MD_POS_BEATS; i++) {
#pragma HLS PIPELINE II=1
        uint256_t w = py_in[i];
        for (int k = 0; k < ELEMS_PER_BEAT; k++)
            py[i * ELEMS_PER_BEAT + k] = from_bits(w.range(ELEM_BITS * k + ELEM_BITS - 1, ELEM_BITS * k));
    }
read_pz:
    for (int i = 0; i < MD_POS_BEATS; i++) {
#pragma HLS PIPELINE II=1
        uint256_t w = pz_in[i];
        for (int k = 0; k < ELEMS_PER_BEAT; k++)
            pz[i * ELEMS_PER_BEAT + k] = from_bits(w.range(ELEM_BITS * k + ELEM_BITS - 1, ELEM_BITS * k));
    }
read_nl:
    for (int i = 0; i < MD_NL_BEATS; i++) {
#pragma HLS PIPELINE II=1
        uint256_t w = nl_in[i];
        for (int k = 0; k < 8; k++)
            nl[i * 8 + k] = (int32_t)w.range(32 * k + 31, 32 * k).to_uint();
    }

    md_kernel(fx, fy, fz, px, py, pz, nl);   // MachSuite kernel / integer variant, unchanged

write_fx:
    for (int i = 0; i < MD_POS_BEATS; i++) {
#pragma HLS PIPELINE II=1
        uint256_t w;
        for (int k = 0; k < ELEMS_PER_BEAT; k++)
            w.range(ELEM_BITS * k + ELEM_BITS - 1, ELEM_BITS * k) = to_bits(fx[i * ELEMS_PER_BEAT + k]);
        force_out[i] = w;
    }
write_fy:
    for (int i = 0; i < MD_POS_BEATS; i++) {
#pragma HLS PIPELINE II=1
        uint256_t w;
        for (int k = 0; k < ELEMS_PER_BEAT; k++)
            w.range(ELEM_BITS * k + ELEM_BITS - 1, ELEM_BITS * k) = to_bits(fy[i * ELEMS_PER_BEAT + k]);
        force_out[MD_POS_BEATS + i] = w;
    }
write_fz:
    for (int i = 0; i < MD_POS_BEATS; i++) {
#pragma HLS PIPELINE II=1
        uint256_t w;
        for (int k = 0; k < ELEMS_PER_BEAT; k++)
            w.range(ELEM_BITS * k + ELEM_BITS - 1, ELEM_BITS * k) = to_bits(fz[i * ELEMS_PER_BEAT + k]);
        force_out[2 * MD_POS_BEATS + i] = w;
    }
}
