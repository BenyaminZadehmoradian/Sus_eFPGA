// study generic_names (flow/studies/generic_names/make_generic.py, do not edit): src/nw_top.cpp/tb/tb_nw.cpp with generic names.
// nw_top -> accel_top, gmem_rd -> read_port, gmem_wr -> write_port, arguments: seqA_in -> in1, seqB_in -> in2, aligned_out -> result
// Testbench: MachSuite-format input/check data (bench.conf TB_DATA) -> 64B-aligned packed buffers -> accel_top -> exact
// compare of alignedA and alignedB (512 chars). One call per run (H1); the output buffer is zeroed before the call.
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <fcntl.h>
#include <unistd.h>
#include "../src/accel_top.h"
extern "C" {
#include "nw.h"
}

static char *slurp(const char *file) {
    int fd = open(file, O_RDONLY);
    if (fd < 0) { std::printf("cannot open %s\n", file); std::exit(2); }
    char *p = readfile(fd); close(fd); return p;
}
static void pack(const char *src, int n, uint256_t *dst, int beats) {   // n bytes into beats, rest zero
    for (int i = 0; i < beats; i++) dst[i] = 0;
    for (int j = 0; j < n; j++) dst[j / 32].range(8 * (j % 32) + 7, 8 * (j % 32)) = (unsigned)(unsigned char)src[j];
}

int main(int argc, char **argv) {
    const char *in_file  = argc > 1 ? argv[1] : "input.data";
    const char *chk_file = argc > 2 ? argv[2] : "check.data";
    static char a[ALEN], b[BLEN], ref[NW_OUT_BYTES];
    char *p = slurp(in_file);
    parse_string(find_section_start(p, 1), a, ALEN);
    parse_string(find_section_start(p, 2), b, BLEN);
    std::free(p);
    p = slurp(chk_file);
    parse_string(find_section_start(p, 1), ref, NW_ALN_BYTES);
    parse_string(find_section_start(p, 2), ref + NW_ALN_BYTES, NW_ALN_BYTES);
    std::free(p);

    uint256_t *ba, *bb, *bo;                       // 64-byte aligned (DSU-110 ACP rule, report §3.1)
    if (posix_memalign((void **)&ba, 64, NW_SEQ_BEATS * sizeof(uint256_t)) ||
        posix_memalign((void **)&bb, 64, NW_SEQ_BEATS * sizeof(uint256_t)) ||
        posix_memalign((void **)&bo, 64, NW_OUT_BEATS * sizeof(uint256_t))) return 1;
    pack(a, ALEN, ba, NW_SEQ_BEATS);
    pack(b, BLEN, bb, NW_SEQ_BEATS);
    std::memset((void *)bo, 0, NW_OUT_BEATS * sizeof(uint256_t));

    accel_top(ba, bb, bo);

    int err = 0;
    for (int j = 0; j < NW_OUT_BYTES; j++)
        if ((char)bo[j / 32].range(8 * (j % 32) + 7, 8 * (j % 32)).to_uint() != ref[j]) err++;
    std::printf("%s (%d / %d mismatches, char)\n", err ? "FAIL" : "PASS", err, NW_OUT_BYTES);
    std::free(ba); std::free(bb); std::free(bo);
    return err ? 1 : 0;
}
