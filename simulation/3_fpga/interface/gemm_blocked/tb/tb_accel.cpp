// study generic_names (flow/studies/generic_names/make_generic.py, do not edit): src/bbgemm_top.cpp/tb/tb_bbgemm.cpp with generic names.
// bbgemm_top -> accel_top, gmem_rd -> read_port, gmem_wr -> write_port, arguments: m1 -> in1, m2 -> in2, prod -> result
// Testbench: MachSuite-format input/check data -> 64B-aligned packed buffers -> accel_top -> compare.
// Works for both element types (double: EPSILON 1e-6 as MachSuite; int32: exact). One call per run (H1).
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <fcntl.h>
#include <unistd.h>
#include "../src/accel_top.h"
extern "C" {
#include "gemm.h"
}

static void pack(const TYPE *src, uint256_t *dst) {
    for (int i = 0; i < GEMM_BEATS; i++) {
        uint256_t w = 0;
        for (int k = 0; k < ELEMS_PER_BEAT; k++) {
            ap_uint<ELEM_BITS> bits;
#ifdef GEMM_INT32
            bits = (uint32_t)src[i * ELEMS_PER_BEAT + k];
#else
            unsigned long long u; std::memcpy(&u, &src[i * ELEMS_PER_BEAT + k], 8); bits = u;
#endif
            w.range(ELEM_BITS * k + ELEM_BITS - 1, ELEM_BITS * k) = bits;
        }
        dst[i] = w;
    }
}

static void unpack(const uint256_t *src, TYPE *dst) {
    for (int i = 0; i < GEMM_BEATS; i++)
        for (int k = 0; k < ELEMS_PER_BEAT; k++) {
            ap_uint<ELEM_BITS> bits = src[i].range(ELEM_BITS * k + ELEM_BITS - 1, ELEM_BITS * k);
#ifdef GEMM_INT32
            dst[i * ELEMS_PER_BEAT + k] = (int32_t)bits.to_uint();
#else
            unsigned long long u = bits.to_uint64(); std::memcpy(&dst[i * ELEMS_PER_BEAT + k], &u, 8);
#endif
        }
}

static void load(const char *file, int section, TYPE *dst) {
    int fd = open(file, O_RDONLY);
    if (fd < 0) { std::printf("cannot open %s\n", file); std::exit(2); }
    char *p = readfile(fd);
    char *s = find_section_start(p, section);
    STAC(parse_, TYPE, _array)(s, dst, GEMM_N);
    std::free(p); close(fd);
}

int main(int argc, char **argv) {
    const char *in_file  = argc > 1 ? argv[1] : "input.data";
    const char *chk_file = argc > 2 ? argv[2] : "check.data";
    static TYPE m1[GEMM_N], m2[GEMM_N], ref[GEMM_N], res[GEMM_N];
    load(in_file, 1, m1); load(in_file, 2, m2); load(chk_file, 1, ref);

    uint256_t *b1, *b2, *bp;                       // 64-byte aligned (DSU-110 ACP rule, report §3.1)
    if (posix_memalign((void **)&b1, 64, GEMM_BEATS * sizeof(uint256_t)) ||
        posix_memalign((void **)&b2, 64, GEMM_BEATS * sizeof(uint256_t)) ||
        posix_memalign((void **)&bp, 64, GEMM_BEATS * sizeof(uint256_t))) return 1;
    pack(m1, b1); pack(m2, b2);
    std::memset((void *)bp, 0, GEMM_BEATS * sizeof(uint256_t));

    accel_top(b1, b2, bp);

    unpack(bp, res);
#ifdef GEMM_INT32
    const double EPS = 0.0;
#else
    const double EPS = 1.0e-6;
#endif
    int err = 0;
    for (int i = 0; i < GEMM_N; i++) {
        double d = (double)res[i] - (double)ref[i];
        if (d < -EPS || d > EPS) err++;
    }
    std::printf("%s (%d / %d mismatches, %s)\n", err ? "FAIL" : "PASS", err, GEMM_N,
                ELEM_BITS == 32 ? "int32" : "double");
    std::free(b1); std::free(b2); std::free(bp);
    return err ? 1 : 0;
}
