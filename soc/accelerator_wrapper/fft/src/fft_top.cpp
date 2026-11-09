// Interface wrapper for MachSuite fft/strided, all three number formats (bench.conf FMT: int32, q, double).
// The kernel (variants/<FMT>/fft.c or machsuite/fft.c) is called unchanged on on-chip arrays.
//   read phase : real, img, real_twid, img_twid from the ACP into on-chip arrays, once     (no H1 re-reads)
//   compute    : fft() in place on the on-chip arrays
//   write phase: one output buffer = real (1024) then img (1024), full 64-byte lines only   (no H3 partial writes;
//                upstream fft is in place, the separate output buffer keeps the inputs intact, report §15.2)
// Interface pragmas = verified template of docs/report_fa.md §6 (same as benchmarks/gemm_ncubed/src/gemm_top.cpp).
#include "fft_top.h"
extern "C" {
#include "fft.h"
}

#ifdef FMT_DOUBLE
// raw-bit conversion via union: UG1399 v2022.2 "Unions" (as gemm_top.cpp)
static double from_bits(ap_uint<ELEM_BITS> b) { union { unsigned long long u; double d; } c; c.u = b.to_uint64(); return c.d; }
static ap_uint<ELEM_BITS> to_bits(double v) { union { unsigned long long u; double d; } c; c.d = v; return ap_uint<ELEM_BITS>(c.u); }
typedef double ELEM;
#else
static TYPE from_bits(ap_uint<ELEM_BITS> b) { return (TYPE)(int32_t)b.to_uint(); }
static ap_uint<ELEM_BITS> to_bits(TYPE v) { return ap_uint<ELEM_BITS>((uint32_t)v); }
typedef TYPE ELEM;
#endif

void fft_top(const uint256_t *real_in, const uint256_t *img_in, const uint256_t *rtw_in, const uint256_t *itw_in,
             uint256_t *out) {
#pragma HLS INTERFACE mode=m_axi port=real_in bundle=gmem_rd offset=slave depth=FFT_BEATS \
    max_read_burst_length=2  num_read_outstanding=NUM_OUTSTANDING \
    max_write_burst_length=2 num_write_outstanding=1
#pragma HLS INTERFACE mode=m_axi port=img_in  bundle=gmem_rd offset=slave depth=FFT_BEATS \
    max_read_burst_length=2  num_read_outstanding=NUM_OUTSTANDING \
    max_write_burst_length=2 num_write_outstanding=1
#pragma HLS INTERFACE mode=m_axi port=rtw_in  bundle=gmem_rd offset=slave depth=FFT_TW_BEATS \
    max_read_burst_length=2  num_read_outstanding=NUM_OUTSTANDING \
    max_write_burst_length=2 num_write_outstanding=1
#pragma HLS INTERFACE mode=m_axi port=itw_in  bundle=gmem_rd offset=slave depth=FFT_TW_BEATS \
    max_read_burst_length=2  num_read_outstanding=NUM_OUTSTANDING \
    max_write_burst_length=2 num_write_outstanding=1
#pragma HLS INTERFACE mode=m_axi port=out     bundle=gmem_wr offset=slave depth=FFT_OUT_BEATS \
    max_write_burst_length=2 num_write_outstanding=NUM_OUTSTANDING \
    max_read_burst_length=2  num_read_outstanding=1
#pragma HLS INTERFACE mode=s_axilite port=real_in bundle=control
#pragma HLS INTERFACE mode=s_axilite port=img_in  bundle=control
#pragma HLS INTERFACE mode=s_axilite port=rtw_in  bundle=control
#pragma HLS INTERFACE mode=s_axilite port=itw_in  bundle=control
#pragma HLS INTERFACE mode=s_axilite port=out     bundle=control
#pragma HLS INTERFACE mode=s_axilite port=return  bundle=control
#pragma HLS INTERFACE mode=ap_ctrl_hs port=return

    static ELEM real[FFT_N], img[FFT_N], rtw[FFT_TW], itw[FFT_TW];

read_real:
    for (int i = 0; i < FFT_BEATS; i++) {
#pragma HLS PIPELINE II=1
        uint256_t w = real_in[i];
        for (int k = 0; k < ELEMS_PER_BEAT; k++)
            real[i * ELEMS_PER_BEAT + k] = from_bits(w.range(ELEM_BITS * k + ELEM_BITS - 1, ELEM_BITS * k));
    }
read_img:
    for (int i = 0; i < FFT_BEATS; i++) {
#pragma HLS PIPELINE II=1
        uint256_t w = img_in[i];
        for (int k = 0; k < ELEMS_PER_BEAT; k++)
            img[i * ELEMS_PER_BEAT + k] = from_bits(w.range(ELEM_BITS * k + ELEM_BITS - 1, ELEM_BITS * k));
    }
read_rtw:
    for (int i = 0; i < FFT_TW_BEATS; i++) {
#pragma HLS PIPELINE II=1
        uint256_t w = rtw_in[i];
        for (int k = 0; k < ELEMS_PER_BEAT; k++)
            rtw[i * ELEMS_PER_BEAT + k] = from_bits(w.range(ELEM_BITS * k + ELEM_BITS - 1, ELEM_BITS * k));
    }
read_itw:
    for (int i = 0; i < FFT_TW_BEATS; i++) {
#pragma HLS PIPELINE II=1
        uint256_t w = itw_in[i];
        for (int k = 0; k < ELEMS_PER_BEAT; k++)
            itw[i * ELEMS_PER_BEAT + k] = from_bits(w.range(ELEM_BITS * k + ELEM_BITS - 1, ELEM_BITS * k));
    }

    fft(real, img, rtw, itw);   // MachSuite kernel / integer variant, unchanged

write_real:
    for (int i = 0; i < FFT_BEATS; i++) {
#pragma HLS PIPELINE II=1
        uint256_t w;
        for (int k = 0; k < ELEMS_PER_BEAT; k++)
            w.range(ELEM_BITS * k + ELEM_BITS - 1, ELEM_BITS * k) = to_bits(real[i * ELEMS_PER_BEAT + k]);
        out[i] = w;
    }
write_img:
    for (int i = 0; i < FFT_BEATS; i++) {
#pragma HLS PIPELINE II=1
        uint256_t w;
        for (int k = 0; k < ELEMS_PER_BEAT; k++)
            w.range(ELEM_BITS * k + ELEM_BITS - 1, ELEM_BITS * k) = to_bits(img[i * ELEMS_PER_BEAT + k]);
        out[FFT_BEATS + i] = w;
    }
}
