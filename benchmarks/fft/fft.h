#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include "support.h"

#define FFT_SIZE 1024
#define twoPI 6.28318530717959
#define TYPE int32_t   /* int32 variant: the only change against machsuite/fft.h is double -> TYPE */

void fft(TYPE real[FFT_SIZE], TYPE img[FFT_SIZE], TYPE real_twid[FFT_SIZE/2], TYPE img_twid[FFT_SIZE/2]);


////////////////////////////////////////////////////////////////////////////////
// Test harness interface code.

struct bench_args_t {
        TYPE real[FFT_SIZE];
        TYPE img[FFT_SIZE];
        TYPE real_twid[FFT_SIZE/2];
        TYPE img_twid[FFT_SIZE/2];
};
