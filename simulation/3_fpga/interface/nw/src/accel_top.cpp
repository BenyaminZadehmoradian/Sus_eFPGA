// study generic_names (flow/studies/generic_names/make_generic.py, do not edit): src/nw_top.cpp/tb/tb_nw.cpp with generic names.
// nw_top -> accel_top, gmem_rd -> read_port, gmem_wr -> write_port, arguments: seqA_in -> in1, seqB_in -> in2, aligned_out -> result
// Interface wrapper for MachSuite nw/nw (Needleman-Wunsch, ALEN = BLEN = 128), integer version = upstream code.
// The kernel machsuite/nw.c is called unchanged on on-chip arrays.
//   read phase : SEQA, SEQB (128 chars each = 2 full 64-B lines each) from the ACP into on-chip arrays, once (no H1).
//   compute    : needwun(). Its work arrays M (int, 129 x 129) and ptr (char, 129 x 129) stay on chip: they are
//                neither inputs nor checked outputs (local_support.c check_data compares only alignedA / alignedB).
//                ptr row 0 and column 0 are never written by the kernel (fill starts at index 1); the traceback reads
//                column 0 (value 0 = SKIPA branch, correct there) and would read row 0 only if the optimal path reached
//                row 0 before column 0, which variants/int32_full/report.txt shows does not happen for the data.
//                MachSuite zeroes the whole bench_args_t before the call; the static on-chip array starts at 0 and
//                row 0 / column 0 are never written, so they are 0 at every call, as upstream.
//   write phase: alignedA then alignedB (256 + 256 chars) to ONE separate output buffer of 8 full 64-B lines
//                (no H2, no H3; one output argument = the stage-2 rule of flow/acp/make_acp_mem.py).
// Chars are copied one per loop iteration (a beat every 32 iterations), so the copy loops keep II = 1 with any storage
// of the on-chip arrays (same scheme as benchmarks/aes/src/aes_top.cpp).
// Interface pragmas = verified template of docs/report_fa.md §6 (same interface as every wrapper).
#include "accel_top.h"
extern "C" {
#include "nw.h"
}

void accel_top(const uint256_t *in1, const uint256_t *in2, uint256_t *result) {
#pragma HLS INTERFACE mode=m_axi port=in1     bundle=read_port offset=slave depth=NW_SEQ_BEATS \
    max_read_burst_length=2  num_read_outstanding=NUM_OUTSTANDING \
    max_write_burst_length=2 num_write_outstanding=1
#pragma HLS INTERFACE mode=m_axi port=in2     bundle=read_port offset=slave depth=NW_SEQ_BEATS \
    max_read_burst_length=2  num_read_outstanding=NUM_OUTSTANDING \
    max_write_burst_length=2 num_write_outstanding=1
#pragma HLS INTERFACE mode=m_axi port=result bundle=write_port offset=slave depth=NW_OUT_BEATS \
    max_write_burst_length=2 num_write_outstanding=NUM_OUTSTANDING \
    max_read_burst_length=2  num_read_outstanding=1
#pragma HLS INTERFACE mode=s_axilite port=in1     bundle=control
#pragma HLS INTERFACE mode=s_axilite port=in2     bundle=control
#pragma HLS INTERFACE mode=s_axilite port=result bundle=control
#pragma HLS INTERFACE mode=s_axilite port=return      bundle=control
#pragma HLS INTERFACE mode=ap_ctrl_hs port=return

    static char seqA[ALEN], seqB[BLEN], alignedA[ALEN + BLEN], alignedB[ALEN + BLEN];
    static int M[(ALEN + 1) * (BLEN + 1)];
    static char ptr[(ALEN + 1) * (BLEN + 1)];

    uint256_t wa = 0;
read_seqA:
    for (int j = 0; j < NW_SEQ_BYTES; j++) {
#pragma HLS PIPELINE II=1
        if (j % 32 == 0) wa = in1[j / 32];
        seqA[j] = (char)wa.range(8 * (j % 32) + 7, 8 * (j % 32)).to_uint();
    }
    uint256_t wb = 0;
read_seqB:
    for (int j = 0; j < NW_SEQ_BYTES; j++) {
#pragma HLS PIPELINE II=1
        if (j % 32 == 0) wb = in2[j / 32];
        seqB[j] = (char)wb.range(8 * (j % 32) + 7, 8 * (j % 32)).to_uint();
    }

    needwun(seqA, seqB, alignedA, alignedB, M, ptr);   // MachSuite kernel, unchanged

    uint256_t wo = 0;
write_aligned:
    for (int j = 0; j < NW_OUT_BYTES; j++) {
#pragma HLS PIPELINE II=1
        char c = j < NW_ALN_BYTES ? alignedA[j] : alignedB[j - NW_ALN_BYTES];
        wo.range(8 * (j % 32) + 7, 8 * (j % 32)) = (unsigned)(unsigned char)c;
        if (j % 32 == 31) result[j / 32] = wo;
    }
}
