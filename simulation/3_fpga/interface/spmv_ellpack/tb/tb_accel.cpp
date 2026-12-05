// study generic_names (flow/studies/generic_names/make_generic.py, do not edit): src/spmv_ellpack_top.cpp/tb/tb_spmv_ellpack.cpp with generic names.
// spmv_ellpack_top -> accel_top, gmem_rd -> read_port, gmem_wr -> write_port, arguments: nzval_in -> in1, cols_in -> in2, vec_in -> in3, y_out -> result
// Testbench: MachSuite-format input/check data (bench.conf TB_DATA, variants/int32_full) -> 64B-aligned packed buffers
// (whole lines, padding zero) -> accel_top -> exact compare of out (494 x int32) and of the zero padding of the
// last output line. One call per run (H1); the output buffer is zeroed before the call.
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <fcntl.h>
#include <unistd.h>
#include "../src/accel_top.h"
extern "C" {
#include "spmv.h"
}

static char *slurp(const char *file) {
    int fd = open(file, O_RDONLY);
    if (fd < 0) { std::printf("cannot open %s\n", file); std::exit(2); }
    char *p = readfile(fd); close(fd); return p;
}
static uint256_t *pack(const int32_t *src, int n, int beats) {   // n int32 into beats x 256 bit, rest zero, 64B-aligned
    uint256_t *d;
    if (posix_memalign((void **)&d, 64, beats * sizeof(uint256_t))) std::exit(1);   // DSU-110 ACP rule, report §3.1
    for (int i = 0; i < beats; i++) {
        uint256_t w = 0;
        for (int k = 0; k < ELEMS_PER_BEAT; k++)
            if (i * ELEMS_PER_BEAT + k < n) w.range(32 * k + 31, 32 * k) = (uint32_t)src[i * ELEMS_PER_BEAT + k];
        d[i] = w;
    }
    return d;
}

int main(int argc, char **argv) {
    const char *in_file  = argc > 1 ? argv[1] : "input.data";
    const char *chk_file = argc > 2 ? argv[2] : "check.data";
    static int32_t nzval[N * L], cols[N * L], vec[N], ref[N];
    char *p = slurp(in_file);
    parse_int32_t_array(find_section_start(p, 1), nzval, N * L);
    parse_int32_t_array(find_section_start(p, 2), cols, N * L);
    parse_int32_t_array(find_section_start(p, 3), vec, N);
    std::free(p);
    p = slurp(chk_file); parse_int32_t_array(find_section_start(p, 1), ref, N); std::free(p);

    uint256_t *bn = pack(nzval, N * L, SPMV_NZ_BEATS), *bc = pack(cols, N * L, SPMV_NZ_BEATS);
    uint256_t *bx = pack(vec, N, SPMV_VEC_BEATS), *bo;
    if (posix_memalign((void **)&bo, 64, SPMV_VEC_BEATS * sizeof(uint256_t))) return 1;
    std::memset((void *)bo, 0, SPMV_VEC_BEATS * sizeof(uint256_t));

    accel_top(bn, bc, bx, bo);

    int err = 0;
    for (int i = 0; i < SPMV_VEC_BEATS * ELEMS_PER_BEAT; i++) {
        int32_t v = (int32_t)bo[i / ELEMS_PER_BEAT].range(32 * (i % ELEMS_PER_BEAT) + 31, 32 * (i % ELEMS_PER_BEAT)).to_uint();
        if (v != (i < N ? ref[i] : 0)) err++;   // padding of the last line must stay zero
    }
    std::printf("%s (%d / %d mismatches, int32)\n", err ? "FAIL" : "PASS", err, N);
    std::free(bn); std::free(bc); std::free(bx); std::free(bo);
    return err ? 1 : 0;
}
