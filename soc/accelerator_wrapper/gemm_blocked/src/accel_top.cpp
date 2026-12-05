// study generic_names (flow/studies/generic_names/make_generic.py, do not edit): src/bbgemm_top.cpp/tb/tb_bbgemm.cpp with generic names.
// bbgemm_top -> accel_top, gmem_rd -> read_port, gmem_wr -> write_port, arguments: m1 -> in1, m2 -> in2, prod -> result
// Interface wrapper for MachSuite gemm/blocked (bbgemm). The kernel is called unchanged; the element type comes from
// the gemm.h on the include path (bench.conf FMT: double = machsuite, int32_t = variants/int32 or variants/q).
//   read phase : in1, in2 from the ACP into on-chip arrays, once      (no H1 re-reads)
//   compute    : original MachSuite gemm() on on-chip arrays
//   write phase: result to the ACP, full 64-byte lines only           (no H3 partial writes)
// Interface pragmas = verified template of docs/report_fa.md §6.
#include "accel_top.h"
extern "C" {
#include "gemm.h"
}

#ifdef GEMM_INT32
static TYPE from_bits(ap_uint<ELEM_BITS> b) { return (TYPE)(int32_t)b.to_uint(); }
static ap_uint<ELEM_BITS> to_bits(TYPE v) { return ap_uint<ELEM_BITS>((uint32_t)v); }
#else
// raw-bit conversion via union: UG1399 v2022.2 "Unions" (fine for double with modification)
static TYPE from_bits(ap_uint<ELEM_BITS> b) {
    union { unsigned long long u; double d; } c;
    c.u = b.to_uint64();
    return c.d;
}
static ap_uint<ELEM_BITS> to_bits(TYPE v) {
    union { unsigned long long u; double d; } c;
    c.d = v;
    return ap_uint<ELEM_BITS>(c.u);
}
#endif

void accel_top(const uint256_t *in1, const uint256_t *in2, uint256_t *result) {
#pragma HLS INTERFACE mode=m_axi port=in1   bundle=read_port offset=slave depth=GEMM_BEATS \
    max_read_burst_length=2  num_read_outstanding=NUM_OUTSTANDING \
    max_write_burst_length=2 num_write_outstanding=1
#pragma HLS INTERFACE mode=m_axi port=in2   bundle=read_port offset=slave depth=GEMM_BEATS \
    max_read_burst_length=2  num_read_outstanding=NUM_OUTSTANDING \
    max_write_burst_length=2 num_write_outstanding=1
#pragma HLS INTERFACE mode=m_axi port=result bundle=write_port offset=slave depth=GEMM_BEATS \
    max_write_burst_length=2 num_write_outstanding=NUM_OUTSTANDING \
    max_read_burst_length=2  num_read_outstanding=1
#pragma HLS INTERFACE mode=s_axilite port=in1     bundle=control
#pragma HLS INTERFACE mode=s_axilite port=in2     bundle=control
#pragma HLS INTERFACE mode=s_axilite port=result   bundle=control
#pragma HLS INTERFACE mode=s_axilite port=return bundle=control
#pragma HLS INTERFACE mode=ap_ctrl_hs port=return

    static TYPE a[GEMM_N], b[GEMM_N], c[GEMM_N];

read_m1:
    for (int i = 0; i < GEMM_BEATS; i++) {
#pragma HLS PIPELINE II=1
        uint256_t w = in1[i];
        for (int k = 0; k < ELEMS_PER_BEAT; k++)
            a[i * ELEMS_PER_BEAT + k] = from_bits(w.range(ELEM_BITS * k + ELEM_BITS - 1, ELEM_BITS * k));
    }
read_m2:
    for (int i = 0; i < GEMM_BEATS; i++) {
#pragma HLS PIPELINE II=1
        uint256_t w = in2[i];
        for (int k = 0; k < ELEMS_PER_BEAT; k++)
            b[i * ELEMS_PER_BEAT + k] = from_bits(w.range(ELEM_BITS * k + ELEM_BITS - 1, ELEM_BITS * k));
    }

    bbgemm(a, b, c);   // MachSuite kernel / integer variant; accumulates into c, which starts at zero (static, one call per run, H1)

write_prod:
    for (int i = 0; i < GEMM_BEATS; i++) {
#pragma HLS PIPELINE II=1
        uint256_t w;
        for (int k = 0; k < ELEMS_PER_BEAT; k++)
            w.range(ELEM_BITS * k + ELEM_BITS - 1, ELEM_BITS * k) = to_bits(c[i * ELEMS_PER_BEAT + k]);
        result[i] = w;
    }
}
