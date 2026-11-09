// Interface wrapper for MachSuite viterbi/viterbi, all three number formats (bench.conf FMT: int32, q, double).
// The kernel viterbi.c is called unchanged on on-chip arrays (byte-identical in every format).
//   read phase : obs (uint8), init, transition, emission from the ACP into on-chip arrays, once  (no H1 re-reads)
//   compute    : viterbi()
//   write phase: path (uint8, 140 B) padded with zeros to 3 full 64-byte lines                  (no H3 partial writes)
// The byte arrays are copied one element per loop iteration (a beat is read / written every 32 iterations), so the
// copy loops keep II = 1 with a single-port on-chip array.
// Interface pragmas = verified template of docs/report_fa.md §6 (same as benchmarks/gemm_ncubed/src/gemm_top.cpp).
#include "viterbi_top.h"
extern "C" {
#include "viterbi.h"
}

#ifdef FMT_DOUBLE
static prob_t from_bits(ap_uint<ELEM_BITS> b) { union { unsigned long long u; double d; } c; c.u = b.to_uint64(); return c.d; }
#else
static prob_t from_bits(ap_uint<ELEM_BITS> b) { return (prob_t)(int32_t)b.to_uint(); }
#endif

void viterbi_top(const uint256_t *obs_in, const uint256_t *init_in, const uint256_t *tr_in, const uint256_t *em_in,
                 uint256_t *path_out) {
#pragma HLS INTERFACE mode=m_axi port=obs_in   bundle=gmem_rd offset=slave depth=V_BYTE_BEATS \
    max_read_burst_length=2  num_read_outstanding=NUM_OUTSTANDING \
    max_write_burst_length=2 num_write_outstanding=1
#pragma HLS INTERFACE mode=m_axi port=init_in  bundle=gmem_rd offset=slave depth=V_INIT_BEATS \
    max_read_burst_length=2  num_read_outstanding=NUM_OUTSTANDING \
    max_write_burst_length=2 num_write_outstanding=1
#pragma HLS INTERFACE mode=m_axi port=tr_in    bundle=gmem_rd offset=slave depth=V_MAT_BEATS \
    max_read_burst_length=2  num_read_outstanding=NUM_OUTSTANDING \
    max_write_burst_length=2 num_write_outstanding=1
#pragma HLS INTERFACE mode=m_axi port=em_in    bundle=gmem_rd offset=slave depth=V_MAT_BEATS \
    max_read_burst_length=2  num_read_outstanding=NUM_OUTSTANDING \
    max_write_burst_length=2 num_write_outstanding=1
#pragma HLS INTERFACE mode=m_axi port=path_out bundle=gmem_wr offset=slave depth=V_BYTE_BEATS \
    max_write_burst_length=2 num_write_outstanding=NUM_OUTSTANDING \
    max_read_burst_length=2  num_read_outstanding=1
#pragma HLS INTERFACE mode=s_axilite port=obs_in   bundle=control
#pragma HLS INTERFACE mode=s_axilite port=init_in  bundle=control
#pragma HLS INTERFACE mode=s_axilite port=tr_in    bundle=control
#pragma HLS INTERFACE mode=s_axilite port=em_in    bundle=control
#pragma HLS INTERFACE mode=s_axilite port=path_out bundle=control
#pragma HLS INTERFACE mode=s_axilite port=return   bundle=control
#pragma HLS INTERFACE mode=ap_ctrl_hs port=return

    static tok_t obs[V_OBS];
    static prob_t init[V_STATES], transition[V_STATES * V_STATES], emission[V_STATES * V_STATES];
    static state_t path[V_OBS];

    uint256_t wo = 0;
read_obs:
    for (int j = 0; j < V_OBS; j++) {
#pragma HLS PIPELINE II=1
        if (j % 32 == 0) wo = obs_in[j / 32];
        obs[j] = (tok_t)wo.range(8 * (j % 32) + 7, 8 * (j % 32)).to_uint();
    }
read_init:
    for (int i = 0; i < V_INIT_BEATS; i++) {
#pragma HLS PIPELINE II=1
        uint256_t w = init_in[i];
        for (int k = 0; k < ELEMS_PER_BEAT; k++)
            init[i * ELEMS_PER_BEAT + k] = from_bits(w.range(ELEM_BITS * k + ELEM_BITS - 1, ELEM_BITS * k));
    }
read_tr:
    for (int i = 0; i < V_MAT_BEATS; i++) {
#pragma HLS PIPELINE II=1
        uint256_t w = tr_in[i];
        for (int k = 0; k < ELEMS_PER_BEAT; k++)
            transition[i * ELEMS_PER_BEAT + k] = from_bits(w.range(ELEM_BITS * k + ELEM_BITS - 1, ELEM_BITS * k));
    }
read_em:
    for (int i = 0; i < V_MAT_BEATS; i++) {
#pragma HLS PIPELINE II=1
        uint256_t w = em_in[i];
        for (int k = 0; k < ELEMS_PER_BEAT; k++)
            emission[i * ELEMS_PER_BEAT + k] = from_bits(w.range(ELEM_BITS * k + ELEM_BITS - 1, ELEM_BITS * k));
    }

    viterbi(obs, init, transition, emission, path);   // MachSuite kernel, unchanged

    uint256_t wp = 0;
write_path:
    for (int j = 0; j < V_BYTE_BEATS * 32; j++) {
#pragma HLS PIPELINE II=1
        wp.range(8 * (j % 32) + 7, 8 * (j % 32)) = j < V_OBS ? (unsigned)path[j] : 0u;
        if (j % 32 == 31) path_out[j / 32] = wp;
    }
}
