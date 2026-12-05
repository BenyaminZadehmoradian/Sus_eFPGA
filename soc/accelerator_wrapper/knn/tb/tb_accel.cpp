// study generic_names (flow/studies/generic_names/make_generic.py, do not edit): src/md_top.cpp/tb/tb_md.cpp with generic names.
// md_top -> accel_top, gmem_rd -> read_port, gmem_wr -> write_port, arguments: px_in -> in1, py_in -> in2, pz_in -> in3, nl_in -> in4, force_out -> result
// Testbench: MachSuite-format input/check data of the selected format (bench.conf FMT) -> 64B-aligned packed
// buffers -> accel_top -> compare. int32 / q: exact against the variant's own check.data; double: MachSuite EPSILON
// 1e-6 against upstream check.data. One call per run (H1); the output buffer is zeroed before the call.
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <fcntl.h>
#include <unistd.h>
#include "../src/accel_top.h"
extern "C" {
#include "md.h"
}

#ifdef FMT_DOUBLE
#define PARSE parse_double_array
#define FMT_NAME "double"
static const double EPS = 1.0e-6;
#else
#define PARSE parse_int32_t_array
#define FMT_NAME "int32"
static const double EPS = 0.0;
#endif

static ap_uint<ELEM_BITS> bits_of(TYPE v) {
#ifdef FMT_DOUBLE
    unsigned long long u; std::memcpy(&u, &v, 8); return ap_uint<ELEM_BITS>(u);
#else
    return ap_uint<ELEM_BITS>((uint32_t)v);
#endif
}
static TYPE elem_of(ap_uint<ELEM_BITS> b) {
#ifdef FMT_DOUBLE
    unsigned long long u = b.to_uint64(); double d; std::memcpy(&d, &u, 8); return d;
#else
    return (TYPE)(int32_t)b.to_uint();
#endif
}
static void pack(const TYPE *src, int n, uint256_t *dst) {
    for (int i = 0; i < n / ELEMS_PER_BEAT; i++) {
        uint256_t w = 0;
        for (int k = 0; k < ELEMS_PER_BEAT; k++)
            w.range(ELEM_BITS * k + ELEM_BITS - 1, ELEM_BITS * k) = bits_of(src[i * ELEMS_PER_BEAT + k]);
        dst[i] = w;
    }
}
static char *slurp(const char *file) {
    int fd = open(file, O_RDONLY);
    if (fd < 0) { std::printf("cannot open %s\n", file); std::exit(2); }
    char *p = readfile(fd); close(fd); return p;
}

int main(int argc, char **argv) {
    const char *in_file  = argc > 1 ? argv[1] : "input.data";
    const char *chk_file = argc > 2 ? argv[2] : "check.data";
    static TYPE pos[3][MD_ATOMS], ref[3 * MD_ATOMS];
    static int32_t nl[MD_NL];
    char *p = slurp(in_file);
    for (int s = 0; s < 3; s++) PARSE(find_section_start(p, s + 1), pos[s], MD_ATOMS);
    parse_int32_t_array(find_section_start(p, 4), nl, MD_NL);
    std::free(p);
    p = slurp(chk_file);
    for (int s = 0; s < 3; s++) PARSE(find_section_start(p, s + 1), ref + s * MD_ATOMS, MD_ATOMS);
    std::free(p);

    uint256_t *b[3], *bn, *bo;                     // 64-byte aligned (DSU-110 ACP rule, report §3.1)
    for (int s = 0; s < 3; s++) if (posix_memalign((void **)&b[s], 64, MD_POS_BEATS * sizeof(uint256_t))) return 1;
    if (posix_memalign((void **)&bn, 64, MD_NL_BEATS * sizeof(uint256_t)) ||
        posix_memalign((void **)&bo, 64, MD_OUT_BEATS * sizeof(uint256_t))) return 1;
    for (int s = 0; s < 3; s++) pack(pos[s], MD_ATOMS, b[s]);
    for (int i = 0; i < MD_NL_BEATS; i++) {
        uint256_t w = 0;
        for (int k = 0; k < 8; k++) w.range(32 * k + 31, 32 * k) = (uint32_t)nl[i * 8 + k];
        bn[i] = w;
    }
    std::memset((void *)bo, 0, MD_OUT_BEATS * sizeof(uint256_t));

    accel_top(b[0], b[1], b[2], bn, bo);

    int err = 0;
    for (int i = 0; i < 3 * MD_ATOMS; i++) {
        TYPE v = elem_of(bo[i / ELEMS_PER_BEAT].range(ELEM_BITS * (i % ELEMS_PER_BEAT) + ELEM_BITS - 1,
                                                     ELEM_BITS * (i % ELEMS_PER_BEAT)));
        double d = (double)v - (double)ref[i];
        if (d < -EPS || d > EPS) err++;
    }
    std::printf("%s (%d / %d mismatches, %s)\n", err ? "FAIL" : "PASS", err, 3 * MD_ATOMS, FMT_NAME);
    for (int s = 0; s < 3; s++) std::free(b[s]);
    std::free(bn); std::free(bo);
    return err ? 1 : 0;
}
