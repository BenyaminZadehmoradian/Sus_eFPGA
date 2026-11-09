// Testbench: MachSuite-format input/check data -> 64B-aligned packed buffers -> stencil2d_top -> exact compare
// (int32). One call per run (H1). The output buffer is zeroed before the call, like tb/tb_gemm.cpp.
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <fcntl.h>
#include <unistd.h>
#include "../src/stencil2d_top.h"
extern "C" {
#include "stencil.h"
}

static void pack(const TYPE *src, int n, uint256_t *dst, int beats) {
    for (int i = 0; i < beats; i++) {
        uint256_t w = 0;
        for (int k = 0; k < ELEMS_PER_BEAT; k++) {
            int j = i * ELEMS_PER_BEAT + k;
            w.range(ELEM_BITS * k + ELEM_BITS - 1, ELEM_BITS * k) = (uint32_t)(j < n ? src[j] : 0);
        }
        dst[i] = w;
    }
}

static void load(const char *file, int section, TYPE *dst, int n) {
    int fd = open(file, O_RDONLY);
    if (fd < 0) { std::printf("cannot open %s\n", file); std::exit(2); }
    char *p = readfile(fd);
    char *s = find_section_start(p, section);
    STAC(parse_, TYPE, _array)(s, dst, n);
    std::free(p); close(fd);
}

int main(int argc, char **argv) {
    const char *in_file  = argc > 1 ? argv[1] : "input.data";
    const char *chk_file = argc > 2 ? argv[2] : "check.data";
    static TYPE orig[S2D_N], filter[S2D_F], ref[S2D_N];
    load(in_file, 1, orig, S2D_N); load(in_file, 2, filter, S2D_F); load(chk_file, 1, ref, S2D_N);

    uint256_t *bo, *bf, *bs;                       // 64-byte aligned (DSU-110 ACP rule, report §3.1)
    if (posix_memalign((void **)&bo, 64, S2D_BEATS * sizeof(uint256_t)) ||
        posix_memalign((void **)&bf, 64, S2D_F_BEATS * sizeof(uint256_t)) ||
        posix_memalign((void **)&bs, 64, S2D_BEATS * sizeof(uint256_t))) return 1;
    pack(orig, S2D_N, bo, S2D_BEATS); pack(filter, S2D_F, bf, S2D_F_BEATS);
    std::memset((void *)bs, 0, S2D_BEATS * sizeof(uint256_t));

    stencil2d_top(bo, bf, bs);

    int err = 0;
    for (int i = 0; i < S2D_N; i++) {
        int32_t v = (int32_t)bs[i / ELEMS_PER_BEAT].range(ELEM_BITS * (i % ELEMS_PER_BEAT) + ELEM_BITS - 1,
                                                          ELEM_BITS * (i % ELEMS_PER_BEAT)).to_uint();
        if (v != ref[i]) err++;
    }
    std::printf("%s (%d / %d mismatches, int32)\n", err ? "FAIL" : "PASS", err, S2D_N);
    std::free(bo); std::free(bf); std::free(bs);
    return err ? 1 : 0;
}
