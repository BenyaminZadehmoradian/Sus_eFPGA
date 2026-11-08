// Testbench: MachSuite-format input/check data (bench.conf TB_DATA) -> 64B-aligned packed buffers -> aes_top -> exact
// compare of the 16-byte ciphertext. One call per run (H1); the output buffer is zeroed before the call.
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <fcntl.h>
#include <unistd.h>
#include "../src/aes_top.h"
extern "C" {
#include "aes.h"
}

static char *slurp(const char *file) {
    int fd = open(file, O_RDONLY);
    if (fd < 0) { std::printf("cannot open %s\n", file); std::exit(2); }
    char *p = readfile(fd); close(fd); return p;
}
static void pack(const uint8_t *src, int n, uint256_t *dst) {   // n bytes into AES_LINE_BEATS beats, rest zero
    for (int i = 0; i < AES_LINE_BEATS; i++) dst[i] = 0;
    for (int j = 0; j < n; j++) dst[j / 32].range(8 * (j % 32) + 7, 8 * (j % 32)) = src[j];
}

int main(int argc, char **argv) {
    const char *in_file  = argc > 1 ? argv[1] : "input.data";
    const char *chk_file = argc > 2 ? argv[2] : "check.data";
    static uint8_t k[AES_KEY_BYTES], buf[AES_BUF_BYTES], ref[AES_BUF_BYTES];
    char *p = slurp(in_file);
    parse_uint8_t_array(find_section_start(p, 1), k, AES_KEY_BYTES);
    parse_uint8_t_array(find_section_start(p, 2), buf, AES_BUF_BYTES);
    std::free(p);
    p = slurp(chk_file); parse_uint8_t_array(find_section_start(p, 1), ref, AES_BUF_BYTES); std::free(p);

    uint256_t *bk, *bb, *bo;                       // 64-byte aligned (DSU-110 ACP rule, report §3.1)
    if (posix_memalign((void **)&bk, 64, AES_LINE_BEATS * sizeof(uint256_t)) ||
        posix_memalign((void **)&bb, 64, AES_LINE_BEATS * sizeof(uint256_t)) ||
        posix_memalign((void **)&bo, 64, AES_LINE_BEATS * sizeof(uint256_t))) return 1;
    pack(k, AES_KEY_BYTES, bk);
    pack(buf, AES_BUF_BYTES, bb);
    std::memset((void *)bo, 0, AES_LINE_BEATS * sizeof(uint256_t));

    aes_top(bk, bb, bo);

    int err = 0;
    for (int j = 0; j < AES_BUF_BYTES; j++)
        if ((unsigned)bo[j / 32].range(8 * (j % 32) + 7, 8 * (j % 32)).to_uint() != ref[j]) err++;
    for (int j = AES_BUF_BYTES; j < AES_LINE_BEATS * 32; j++)   // the padding of the output line must stay zero
        if (bo[j / 32].range(8 * (j % 32) + 7, 8 * (j % 32)).to_uint() != 0) err++;
    std::printf("%s (%d / %d mismatches, uint8)\n", err ? "FAIL" : "PASS", err, AES_BUF_BYTES);
    std::free(bk); std::free(bb); std::free(bo);
    return err ? 1 : 0;
}
