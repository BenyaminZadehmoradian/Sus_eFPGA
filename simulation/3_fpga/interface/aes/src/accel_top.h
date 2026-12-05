// study generic_names (flow/studies/generic_names/make_generic.py, do not edit): src/aes_top.cpp/tb/tb_aes.cpp with generic names.
// aes_top -> accel_top, gmem_rd -> read_port, gmem_wr -> write_port, arguments: k_in -> in1, buf_in -> in2, buf_out -> result
#pragma once
#include <ap_int.h>
#include <stdint.h>

typedef ap_uint<256> uint256_t;            // one AXI beat = 32 B

// MachSuite aes/aes is a byte algorithm (uint8_t key[32], buf[16]): the integer version is the upstream kernel
// itself, no type change. Every buffer is one full 64-B line = 2 beats (DSU-110 ACP line rule, report §3.1, H3).
#define AES_KEY_BYTES  32
#define AES_BUF_BYTES  16
#define AES_LINE_BEATS 2                   // k: 32 B + 32 B zero padding; buf in / out: 16 B + 48 B zero padding

// Mode A (constant AXI ID, serialised): 1.  Mode B (ID-remapping bridge): 32.  docs/report_fa.md §6.4
#ifndef NUM_OUTSTANDING
#define NUM_OUTSTANDING 1
#endif

void accel_top(const uint256_t *in1, const uint256_t *in2, uint256_t *result);
