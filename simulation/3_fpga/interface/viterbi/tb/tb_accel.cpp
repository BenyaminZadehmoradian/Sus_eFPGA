// study generic_names (flow/studies/generic_names/make_generic.py, do not edit): src/viterbi_top.cpp/tb/tb_viterbi.cpp with generic names.
// viterbi_top -> accel_top, gmem_rd -> read_port, gmem_wr -> write_port, arguments: obs_in -> in1, init_in -> in2, tr_in -> in3, em_in -> in4, path_out -> result
// Testbench: MachSuite-format input/check data of the selected format (bench.conf FMT) -> 64B-aligned packed
// buffers -> accel_top -> exact compare of the path (uint8, the same in every format). One call per run (H1);
// the output buffer is zeroed before the call.
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <fcntl.h>
#include <unistd.h>
#include "../src/accel_top.h"
extern "C" {
#include "viterbi.h"
}

#ifdef FMT_DOUBLE
#define PARSE parse_double_array
#define FMT_NAME "double"
#else
#define PARSE parse_int32_t_array
#define FMT_NAME "int32"
#endif

static ap_uint<ELEM_BITS> bits_of(prob_t v) {
#ifdef FMT_DOUBLE
    unsigned long long u; std::memcpy(&u, &v, 8); return ap_uint<ELEM_BITS>(u);
#else
    return ap_uint<ELEM_BITS>((uint32_t)v);
#endif
}
static void pack(const prob_t *src, int n, uint256_t *dst) {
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
    static uint8_t obs[V_OBS], ref[V_OBS];
    static prob_t init[V_STATES], tr[V_STATES * V_STATES], em[V_STATES * V_STATES];
    char *p = slurp(in_file);
    parse_uint8_t_array(find_section_start(p, 1), obs, V_OBS);
    PARSE(find_section_start(p, 2), init, V_STATES);
    PARSE(find_section_start(p, 3), tr, V_STATES * V_STATES);
    PARSE(find_section_start(p, 4), em, V_STATES * V_STATES);
    std::free(p);
    p = slurp(chk_file); parse_uint8_t_array(find_section_start(p, 1), ref, V_OBS); std::free(p);

    uint256_t *bo, *bi, *bt, *be, *bp;             // 64-byte aligned (DSU-110 ACP rule, report §3.1)
    if (posix_memalign((void **)&bo, 64, V_BYTE_BEATS * sizeof(uint256_t)) ||
        posix_memalign((void **)&bi, 64, V_INIT_BEATS * sizeof(uint256_t)) ||
        posix_memalign((void **)&bt, 64, V_MAT_BEATS * sizeof(uint256_t)) ||
        posix_memalign((void **)&be, 64, V_MAT_BEATS * sizeof(uint256_t)) ||
        posix_memalign((void **)&bp, 64, V_BYTE_BEATS * sizeof(uint256_t))) return 1;
    std::memset((void *)bo, 0, V_BYTE_BEATS * sizeof(uint256_t));
    for (int j = 0; j < V_OBS; j++) bo[j / 32].range(8 * (j % 32) + 7, 8 * (j % 32)) = obs[j];
    pack(init, V_STATES, bi); pack(tr, V_STATES * V_STATES, bt); pack(em, V_STATES * V_STATES, be);
    std::memset((void *)bp, 0, V_BYTE_BEATS * sizeof(uint256_t));

    accel_top(bo, bi, bt, be, bp);

    int err = 0;
    for (int j = 0; j < V_OBS; j++)
        if ((unsigned)bp[j / 32].range(8 * (j % 32) + 7, 8 * (j % 32)).to_uint() != ref[j]) err++;
    std::printf("%s (%d / %d mismatches, %s)\n", err ? "FAIL" : "PASS", err, V_OBS, FMT_NAME);
    std::free(bo); std::free(bi); std::free(bt); std::free(be); std::free(bp);
    return err ? 1 : 0;
}
