// fft/strided: IN-PLACE kernel (upstream): real, img are input AND output; in real_twid, img_twid
// (input.data 1..4; check.data 1 = real, 2 = img) = tb/tb_fft.cpp. No output-only array: SPEC_INPLACE.
#include "spec_common.h"
extern "C" {
#include "fft.h"
#include "support.h"
}
#define SPEC_NAME "fft_strided"
#define SPEC_INPLACE 1
static TYPE re[FFT_SIZE] ALIGN64, im[FFT_SIZE] ALIGN64, rtw[FFT_SIZE / 2] ALIGN64, itw[FFT_SIZE / 2] ALIGN64;
static TYPE ref[2 * FFT_SIZE] ALIGN64;
static region SPEC_OUT[] = {{re, sizeof re}, {im, sizeof im}};
#define SPEC_NOUT 2
#define SPEC_NCHECK (2 * FFT_SIZE)
static void spec_load(char *pi, char *pc) {
    parse_int32_t_array(find_section_start(pi, 1), re, FFT_SIZE); parse_int32_t_array(find_section_start(pi, 2), im, FFT_SIZE);
    parse_int32_t_array(find_section_start(pi, 3), rtw, FFT_SIZE / 2); parse_int32_t_array(find_section_start(pi, 4), itw, FFT_SIZE / 2);
    parse_int32_t_array(find_section_start(pc, 1), ref, FFT_SIZE); parse_int32_t_array(find_section_start(pc, 2), ref + FFT_SIZE, FFT_SIZE);
}
static void spec_zero_outputs(void) { }   // outputs are the inputs
static void spec_outputs_from_ref(void) { memcpy(re, ref, sizeof re); memcpy(im, ref + FFT_SIZE, sizeof im); }
static void spec_run(void) { fft(re, im, rtw, itw); }
static int spec_check(void) {
    int e = 0; for (int i = 0; i < FFT_SIZE; i++) e += (re[i] != ref[i]) + (im[i] != ref[FFT_SIZE + i]); return e;
}
