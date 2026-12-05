// study generic_names (flow/studies/generic_names/make_generic.py, do not edit): src/spmv_ellpack_top.cpp/tb/tb_spmv_ellpack.cpp with generic names.
// spmv_ellpack_top -> accel_top, gmem_rd -> read_port, gmem_wr -> write_port, arguments: nzval_in -> in1, cols_in -> in2, vec_in -> in3, y_out -> result
// Interface wrapper for MachSuite spmv/ellpack, int32 version (variants/int32: spmv.h TYPE int32_t, spmv.c
// byte-identical to upstream). The kernel ellpack() is called unchanged on on-chip arrays named as its arguments
// (nzval, cols, vec, out), so the array names of MachSuite spmv_dir apply to the wrapper's arrays (dse/V0.tcl).
//   read phase : nzval, cols, vec from the ACP into on-chip arrays, once, 8 elements per beat (no H1 re-reads); the
//                padding of the last line is not stored
//   out        : ellpack() starts every row from out[i] ("TYPE sum = out[i];"); upstream local_support.c zeroes all
//                arguments before the call ("memset(vdata,0,sizeof(struct bench_args_t))") and input.data has no out,
//                so out is NOT read from memory: read_vec writes out = 0 in the same iterations (no extra cycles)
//   compute    : ellpack()
//   write phase: out to a separate output buffer result (no H2), whole 64-byte lines, padding written as zero (no H3)
// Interface pragmas = verified template of docs/report_fa.md §6 (same interface as every wrapper).
#include "accel_top.h"
extern "C" {
#include "spmv.h"
}
#if N != SPMV_N || L != SPMV_L
#error "accel_top.h sizes differ from spmv.h"
#endif

void accel_top(const uint256_t *in1, const uint256_t *in2, const uint256_t *in3, uint256_t *result) {
#pragma HLS INTERFACE mode=m_axi port=in1 bundle=read_port offset=slave depth=SPMV_NZ_BEATS \
    max_read_burst_length=2  num_read_outstanding=NUM_OUTSTANDING \
    max_write_burst_length=2 num_write_outstanding=1
#pragma HLS INTERFACE mode=m_axi port=in2  bundle=read_port offset=slave depth=SPMV_NZ_BEATS \
    max_read_burst_length=2  num_read_outstanding=NUM_OUTSTANDING \
    max_write_burst_length=2 num_write_outstanding=1
#pragma HLS INTERFACE mode=m_axi port=in3   bundle=read_port offset=slave depth=SPMV_VEC_BEATS \
    max_read_burst_length=2  num_read_outstanding=NUM_OUTSTANDING \
    max_write_burst_length=2 num_write_outstanding=1
#pragma HLS INTERFACE mode=m_axi port=result    bundle=write_port offset=slave depth=SPMV_VEC_BEATS \
    max_write_burst_length=2 num_write_outstanding=NUM_OUTSTANDING \
    max_read_burst_length=2  num_read_outstanding=1
#pragma HLS INTERFACE mode=s_axilite port=in1 bundle=control
#pragma HLS INTERFACE mode=s_axilite port=in2  bundle=control
#pragma HLS INTERFACE mode=s_axilite port=in3   bundle=control
#pragma HLS INTERFACE mode=s_axilite port=result    bundle=control
#pragma HLS INTERFACE mode=s_axilite port=return   bundle=control
#pragma HLS INTERFACE mode=ap_ctrl_hs port=return

    static TYPE nzval[N * L], vec[N], out[N];
    static int32_t cols[N * L];

read_nzval:
    for (int i = 0; i < SPMV_NZ_BEATS; i++) {
#pragma HLS PIPELINE II=1
        uint256_t w = in1[i];
        for (int k = 0; k < ELEMS_PER_BEAT; k++)
            if (i * ELEMS_PER_BEAT + k < N * L)
                nzval[i * ELEMS_PER_BEAT + k] = (TYPE)(int32_t)w.range(32 * k + 31, 32 * k).to_uint();
    }
read_cols:
    for (int i = 0; i < SPMV_NZ_BEATS; i++) {
#pragma HLS PIPELINE II=1
        uint256_t w = in2[i];
        for (int k = 0; k < ELEMS_PER_BEAT; k++)
            if (i * ELEMS_PER_BEAT + k < N * L) cols[i * ELEMS_PER_BEAT + k] = (int32_t)w.range(32 * k + 31, 32 * k).to_uint();
    }
read_vec:
    for (int i = 0; i < SPMV_VEC_BEATS; i++) {
#pragma HLS PIPELINE II=1
        uint256_t w = in3[i];
        for (int k = 0; k < ELEMS_PER_BEAT; k++)
            if (i * ELEMS_PER_BEAT + k < N) {
                vec[i * ELEMS_PER_BEAT + k] = (TYPE)(int32_t)w.range(32 * k + 31, 32 * k).to_uint();
                out[i * ELEMS_PER_BEAT + k] = 0;   // upstream start value of out (see the header comment)
            }
    }

    ellpack(nzval, cols, vec, out);   // MachSuite kernel, unchanged (int32 TYPE)

write_out:
    for (int i = 0; i < SPMV_VEC_BEATS; i++) {
#pragma HLS PIPELINE II=1
        uint256_t w = 0;
        for (int k = 0; k < ELEMS_PER_BEAT; k++)
            if (i * ELEMS_PER_BEAT + k < N) w.range(32 * k + 31, 32 * k) = (uint32_t)out[i * ELEMS_PER_BEAT + k];
        result[i] = w;
    }
}
