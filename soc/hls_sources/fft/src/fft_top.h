#pragma once
#include <ap_int.h>
#include <stdint.h>

typedef ap_uint<256> uint256_t;            // one AXI beat = 32 B

// Element type follows the fft.h on the include path (bench.conf FMT):
//   variants/int32/fft.h, variants/q/fft.h -> TYPE int32_t  (32-bit elements)
//   machsuite/fft.h                        -> double        (64-bit elements, define FMT_DOUBLE)
#ifdef FMT_DOUBLE
#define ELEM_BITS 64
#else
#define ELEM_BITS 32
#endif
#define ELEMS_PER_BEAT (256 / ELEM_BITS)                 // 8 (int32) or 4 (double)
#define FFT_N          1024
#define FFT_TW         (FFT_N / 2)
#define FFT_BEATS      (FFT_N / ELEMS_PER_BEAT)          // real_in, img_in
#define FFT_TW_BEATS   (FFT_TW / ELEMS_PER_BEAT)         // rtw_in, itw_in
#define FFT_OUT_BEATS  (2 * FFT_N / ELEMS_PER_BEAT)      // out = real (1024) then img (1024)

// Mode A (constant AXI ID, serialised): 1.  Mode B (ID-remapping bridge): 32.  docs/report_fa.md §6.4
#ifndef NUM_OUTSTANDING
#define NUM_OUTSTANDING 1
#endif

void fft_top(const uint256_t *real_in, const uint256_t *img_in, const uint256_t *rtw_in, const uint256_t *itw_in,
             uint256_t *out);
