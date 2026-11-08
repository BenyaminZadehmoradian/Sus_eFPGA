// Generic CPU harness for the Sniper runs of every benchmark (owner 2026-10-25). The benchmark-specific part (arrays,
// sections of input.data/check.data, kernel call, check) is one spec header, compiled in with g++ -include spec_<b>.h;
// the kernel is the UNCHANGED SRC_KERNEL of bench.conf, the data the same TB_DATA files as the FPGA testbench.
//   cpu_harness input.data check.data MODE
// MODE = cache state built BEFORE the ROI, and what is inside the ROI (run_cpu.sh case in brackets):
//   k_warm_prod  inputs read (cached), output-only arrays zeroed (cached)   ROI = kernel  (warm_prod)   R-EM + W-full-EM
//   k_warm       inputs read (cached), outputs not touched                   ROI = kernel  (warm; with
//                --no-cache-warming: cold, nothing cached)                                 R-EM + W-full-U / R-U + W-full-U
//   k_cold_in    inputs evicted by READING 4 MiB of other data (Sniper does not model CLFLUSH), then output-only
//                arrays zeroed                                               ROI = kernel  (cold_in)     R-U + W-full-EM
//   c_cached     outputs = reference result written by the CPU (cached)     ROI = consumer (consume_cached)
//   c_dram       as c_cached, then evicted by reading 4 MiB                  ROI = consumer (consume_dram: after the FPGA)
// Consumer = one read of every 32-bit word of every output array (the least work any user of the result does).
// Marked region (H6, owner 2026-10-26): the measured work (kernel or consumer) sits between SimMarker(1, r) and
// SimMarker(2, r) inside the ROI (Sniper wiki "Multiple regions of interest"; run with -s markers:stats), so its
// numbers exclude the fixed cost at the ROI boundaries (switch to detailed mode: cpiUnknown, imbalance-start / -end),
// which a short ROI cannot hide. flow/analysis/sniper_regions.py reads the regions; region 0 is the result.
// Optional 4th argument N (consumer modes only, a check): the consumer runs N times, region r = repetition r; c_dram
// evicts the outputs again before every repetition, OUTSIDE the marked region (same start state every region).
// An in-place kernel (SPEC_INPLACE: outputs are inputs, fft) has no k_warm / k_cold_in (run_cpu.sh skips them).
#include <fcntl.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include "sim_api.h"
#define BARRIER() __asm__ __volatile__("" ::: "memory")
#ifndef SPEC_NAME
#error "compile with -include spec_<benchmark>.h"
#endif

static volatile char big[4 << 20] __attribute__((aligned(64)));   // 4 MiB > L1 + L2 of the config (64 KiB + 512 KiB)
static unsigned evict_by_reading(void) {
    unsigned s = 0;
    for (size_t o = 0; o < sizeof big; o += 64) s += big[o];
    return s;
}
static char *slurp(const char *file) {
    int fd = open(file, O_RDONLY);
    if (fd < 0) { printf("cannot open %s\n", file); exit(2); }
    char *p = readfile(fd); close(fd); return p;
}

int main(int argc, char **argv) {
    if (argc < 4) { printf("usage: cpu_harness input.data check.data MODE [N]\n"); return 2; }
    const char *m = argv[3];
    const int nrep = argc > 4 ? atoi(argv[4]) : 1;
    char *pi = slurp(argv[1]), *pc = slurp(argv[2]);
    spec_load(pi, pc); free(pi); free(pc);
    unsigned junk = 0; uint32_t sum = 0;
    const int kernel = !strncmp(m, "k_", 2);
    if (!strcmp(m, "k_warm_prod")) spec_zero_outputs();
    else if (!strcmp(m, "k_warm")) ;
    else if (!strcmp(m, "k_cold_in")) { junk = evict_by_reading(); spec_zero_outputs(); }
    else if (!strcmp(m, "c_cached")) spec_outputs_from_ref();
    else if (!strcmp(m, "c_dram")) { spec_outputs_from_ref(); junk = evict_by_reading(); }
    else { printf("unknown MODE %s\n", m); return 2; }
    // EFPGA_PRE_ROI_SPIN=N (diagnosis, owner 2026-11-01, aes): N empty iterations BEFORE the ROI, no memory touched, so
    // the time before the ROI grows; nothing inside the ROI changes. Default 0 = as before.
    const char *spin = getenv("EFPGA_PRE_ROI_SPIN");
    for (volatile long i = 0, n = spin ? atol(spin) : 0; i < n; i++) { }
    BARRIER(); SimRoiStart(); BARRIER();
    if (kernel) {
        if (nrep != 1) { printf("N > 1 only for the consumer modes\n"); return 2; }
        BARRIER(); SimMarker(1, 0); BARRIER();
        spec_run();
        BARRIER(); SimMarker(2, 0); BARRIER();
    } else for (int rep = 0; rep < nrep; rep++) {
        if (nrep > 1 && rep > 0 && !strcmp(m, "c_dram")) junk += evict_by_reading();   // same start state every region
        BARRIER(); SimMarker(1, rep); BARRIER();
        for (int r = 0; r < SPEC_NOUT; r++) {
            const volatile uint32_t *w = (const volatile uint32_t *)SPEC_OUT[r].p;
            for (size_t i = 0; i < SPEC_OUT[r].bytes / 4; i++) sum += w[i];
        }
        BARRIER(); SimMarker(2, rep); BARRIER();
    }
    BARRIER(); SimRoiEnd(); BARRIER();
    int err = spec_check();
    printf("%s (%d / %d mismatches, int32) %s mode %s sum %u junk %u\n", err ? "FAIL" : "PASS", err, SPEC_NCHECK, SPEC_NAME, m,
           sum, junk & 1);
    return err ? 1 : 0;
}
