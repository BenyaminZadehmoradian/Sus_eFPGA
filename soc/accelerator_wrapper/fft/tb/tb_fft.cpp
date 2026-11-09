// Testbench: MachSuite-format input/check data of the selected format (bench.conf FMT) -> 64B-aligned packed
// buffers -> fft_top -> compare. int32 / q: exact against the variant's own check.data; double: MachSuite EPSILON
// 1e-6 against upstream check.data. One call per run (H1); the output buffer is zeroed before the call.
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <fcntl.h>
#include <unistd.h>
#include "../src/fft_top.h"
extern "C" {
#include "fft.h"
}

#ifdef FMT_DOUBLE
typedef double ELEM;
#define PARSE parse_double_array
#define FMT_NAME "double"
static const double EPS = 1.0e-6;
#else
typedef TYPE ELEM;
#define PARSE parse_int32_t_array
#define FMT_NAME "int32"
static const double EPS = 0.0;
#endif

static ap_uint<ELEM_BITS> bits_of(ELEM v) {
#ifdef FMT_DOUBLE
    unsigned long long u; std::memcpy(&u, &v, 8); return ap_uint<ELEM_BITS>(u);
#else
    return ap_uint<ELEM_BITS>((uint32_t)v);
#endif
}
static ELEM elem_of(ap_uint<ELEM_BITS> b) {
#ifdef FMT_DOUBLE
    unsigned long long u = b.to_uint64(); double d; std::memcpy(&d, &u, 8); return d;
#else
    return (ELEM)(int32_t)b.to_uint();
#endif
}
static void pack(const ELEM *src, int n, uint256_t *dst) {
    for (int i = 0; i < n / ELEMS_PER_BEAT; i++) {
        uint256_t w = 0;
        for (int k = 0; k < ELEMS_PER_BEAT; k++)
            w.range(ELEM_BITS * k + ELEM_BITS - 1, ELEM_BITS * k) = bits_of(src[i * ELEMS_PER_BEAT + k]);
        dst[i] = w;
    }
}
static void load(const char *file, int section, ELEM *dst, int n) {
    int fd = open(file, O_RDONLY);
    if (fd < 0) { std::printf("cannot open %s\n", file); std::exit(2); }
    char *p = readfile(fd);
    PARSE(find_section_start(p, section), dst, n);
    std::free(p); close(fd);
}

int main(int argc, char **argv) {
    const char *in_file  = argc > 1 ? argv[1] : "input.data";
    const char *chk_file = argc > 2 ? argv[2] : "check.data";
    static ELEM re[FFT_N], im[FFT_N], rtw[FFT_TW], itw[FFT_TW], ref[2 * FFT_N];
    load(in_file, 1, re, FFT_N); load(in_file, 2, im, FFT_N); load(in_file, 3, rtw, FFT_TW); load(in_file, 4, itw, FFT_TW);
    load(chk_file, 1, ref, FFT_N); load(chk_file, 2, ref + FFT_N, FFT_N);

    uint256_t *br, *bi, *btr, *bti, *bo;           // 64-byte aligned (DSU-110 ACP rule, report §3.1)
    if (posix_memalign((void **)&br, 64, FFT_BEATS * sizeof(uint256_t)) ||
        posix_memalign((void **)&bi, 64, FFT_BEATS * sizeof(uint256_t)) ||
        posix_memalign((void **)&btr, 64, FFT_TW_BEATS * sizeof(uint256_t)) ||
        posix_memalign((void **)&bti, 64, FFT_TW_BEATS * sizeof(uint256_t)) ||
        posix_memalign((void **)&bo, 64, FFT_OUT_BEATS * sizeof(uint256_t))) return 1;
    pack(re, FFT_N, br); pack(im, FFT_N, bi); pack(rtw, FFT_TW, btr); pack(itw, FFT_TW, bti);
    std::memset((void *)bo, 0, FFT_OUT_BEATS * sizeof(uint256_t));

    fft_top(br, bi, btr, bti, bo);

    int err = 0;
    for (int i = 0; i < 2 * FFT_N; i++) {
        ELEM v = elem_of(bo[i / ELEMS_PER_BEAT].range(ELEM_BITS * (i % ELEMS_PER_BEAT) + ELEM_BITS - 1,
                                                     ELEM_BITS * (i % ELEMS_PER_BEAT)));
        double d = (double)v - (double)ref[i];
        if (d < -EPS || d > EPS) err++;
    }
    std::printf("%s (%d / %d mismatches, %s)\n", err ? "FAIL" : "PASS", err, 2 * FFT_N, FMT_NAME);
    std::free(br); std::free(bi); std::free(btr); std::free(bti); std::free(bo);
    return err ? 1 : 0;
}
