// aes/aes: IN-PLACE kernel (upstream): buf (16 B) is input AND output; in k (32 B) (input.data 1..2; check.data 1 = buf)
// = tb/tb_aes.cpp. ctx (key schedule, 96 B) is work memory the kernel fills before reading it, not an input or output.
// No output-only array: SPEC_INPLACE (as fft).
#include "spec_common.h"
extern "C" {
#include "aes.h"
#include "support.h"
}
#define SPEC_NAME "aes"
#define SPEC_INPLACE 1
static aes256_context ctx ALIGN64;
static uint8_t k[32] ALIGN64, buf[16] ALIGN64, ref[16] ALIGN64;
static region SPEC_OUT[] = {{buf, sizeof buf}};
#define SPEC_NOUT 1
#define SPEC_NCHECK 16
static void spec_load(char *pi, char *pc) {
    parse_uint8_t_array(find_section_start(pi, 1), k, 32); parse_uint8_t_array(find_section_start(pi, 2), buf, 16);
    parse_uint8_t_array(find_section_start(pc, 1), ref, 16);
}
static void spec_zero_outputs(void) { }   // the output is the input
static void spec_outputs_from_ref(void) { memcpy(buf, ref, sizeof buf); }
static void spec_run(void) { aes256_encrypt_ecb(&ctx, k, buf); }
static int spec_check(void) { int e = 0; for (int i = 0; i < 16; i++) e += buf[i] != ref[i]; return e; }
