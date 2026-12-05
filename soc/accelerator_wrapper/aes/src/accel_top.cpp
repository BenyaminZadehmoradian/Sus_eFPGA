// study generic_names (flow/studies/generic_names/make_generic.py, do not edit): src/aes_top.cpp/tb/tb_aes.cpp with generic names.
// aes_top -> accel_top, gmem_rd -> read_port, gmem_wr -> write_port, arguments: k_in -> in1, buf_in -> in2, buf_out -> result
// Interface wrapper for MachSuite aes/aes (AES-256 ECB, one 16-byte block), integer version = upstream code.
// The kernel machsuite/aes.c is called unchanged on on-chip arrays.
//   read phase : key (32 B) and plaintext (16 B), one full 64-B line each, from the ACP into on-chip arrays, once
//                (no H1 re-reads). ctx (key schedule, 96 B) is filled by the kernel before it is read (aes.c ecb1:
//                "ctx->enckey[i] = ctx->deckey[i] = k[i];"), so it is NOT transferred (report §15.2).
//   compute    : aes256_encrypt_ecb() (in place on buf)
//   write phase: the ciphertext (16 B) to a SEPARATE output buffer (no H2 in-place output), padded with zeros to one
//                full 64-B line (no H3 partial write)
// Bytes are copied one per loop iteration (a beat every 32 iterations), so the copy loops keep II = 1 with any storage
// of the on-chip arrays (same scheme as benchmarks/viterbi/src/viterbi_top.cpp).
// Interface pragmas = verified template of docs/report_fa.md §6 (same interface as every wrapper).
#include "accel_top.h"
extern "C" {
#include "aes.h"
}

void accel_top(const uint256_t *in1, const uint256_t *in2, uint256_t *result) {
#pragma HLS INTERFACE mode=m_axi port=in1    bundle=read_port offset=slave depth=AES_LINE_BEATS \
    max_read_burst_length=2  num_read_outstanding=NUM_OUTSTANDING \
    max_write_burst_length=2 num_write_outstanding=1
#pragma HLS INTERFACE mode=m_axi port=in2  bundle=read_port offset=slave depth=AES_LINE_BEATS \
    max_read_burst_length=2  num_read_outstanding=NUM_OUTSTANDING \
    max_write_burst_length=2 num_write_outstanding=1
#pragma HLS INTERFACE mode=m_axi port=result bundle=write_port offset=slave depth=AES_LINE_BEATS \
    max_write_burst_length=2 num_write_outstanding=NUM_OUTSTANDING \
    max_read_burst_length=2  num_read_outstanding=1
#pragma HLS INTERFACE mode=s_axilite port=in1    bundle=control
#pragma HLS INTERFACE mode=s_axilite port=in2  bundle=control
#pragma HLS INTERFACE mode=s_axilite port=result bundle=control
#pragma HLS INTERFACE mode=s_axilite port=return  bundle=control
#pragma HLS INTERFACE mode=ap_ctrl_hs port=return

    static aes256_context ctx;
    static uint8_t k[AES_KEY_BYTES], buf[AES_BUF_BYTES];

    uint256_t wk = 0;
read_k:
    for (int j = 0; j < AES_LINE_BEATS * 32; j++) {
#pragma HLS PIPELINE II=1
        if (j % 32 == 0) wk = in1[j / 32];
        if (j < AES_KEY_BYTES) k[j] = (uint8_t)wk.range(8 * (j % 32) + 7, 8 * (j % 32)).to_uint();
    }
    uint256_t wb = 0;
read_buf:
    for (int j = 0; j < AES_LINE_BEATS * 32; j++) {
#pragma HLS PIPELINE II=1
        if (j % 32 == 0) wb = in2[j / 32];
        if (j < AES_BUF_BYTES) buf[j] = (uint8_t)wb.range(8 * (j % 32) + 7, 8 * (j % 32)).to_uint();
    }

    aes256_encrypt_ecb(&ctx, k, buf);   // MachSuite kernel, unchanged

    uint256_t wo = 0;
write_buf:
    for (int j = 0; j < AES_LINE_BEATS * 32; j++) {
#pragma HLS PIPELINE II=1
        wo.range(8 * (j % 32) + 7, 8 * (j % 32)) = j < AES_BUF_BYTES ? (unsigned)buf[j] : 0u;
        if (j % 32 == 31) result[j / 32] = wo;
    }
}
