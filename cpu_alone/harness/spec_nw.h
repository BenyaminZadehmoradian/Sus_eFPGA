// nw/nw: in SEQA, SEQB (input.data 1..2, strings); out alignedA, alignedB (check.data 1..2) = tb/tb_nw.cpp.
// M (int, 129 x 129) and ptr (char, 129 x 129) are work memory of the kernel: not inputs, not checked outputs
// (local_support.c check_data); static = zero at start like MachSuite's memset, and ptr row 0 / column 0 are never
// written by the kernel (see benchmarks/nw/src/nw_top.cpp), so the state is the same at the call as on the FPGA.
#include "spec_common.h"
extern "C" {
#include "nw.h"
#include "support.h"
}
#define SPEC_NAME "nw"
static char seqA[ALEN] ALIGN64, seqB[BLEN] ALIGN64, alignedA[ALEN + BLEN] ALIGN64, alignedB[ALEN + BLEN] ALIGN64;
static char refA[ALEN + BLEN] ALIGN64, refB[ALEN + BLEN] ALIGN64;
static int M[(ALEN + 1) * (BLEN + 1)] ALIGN64;
static char ptr[(ALEN + 1) * (BLEN + 1)] ALIGN64;
static region SPEC_OUT[] = {{alignedA, sizeof alignedA}, {alignedB, sizeof alignedB}};
#define SPEC_NOUT 2
#define SPEC_NCHECK (2 * (ALEN + BLEN))
static void spec_load(char *pi, char *pc) {
    parse_string(find_section_start(pi, 1), seqA, ALEN); parse_string(find_section_start(pi, 2), seqB, BLEN);
    parse_string(find_section_start(pc, 1), refA, ALEN + BLEN); parse_string(find_section_start(pc, 2), refB, ALEN + BLEN);
}
static void spec_zero_outputs(void) { memset(alignedA, 0, sizeof alignedA); memset(alignedB, 0, sizeof alignedB); }
static void spec_outputs_from_ref(void) { memcpy(alignedA, refA, sizeof alignedA); memcpy(alignedB, refB, sizeof alignedB); }
static void spec_run(void) { needwun(seqA, seqB, alignedA, alignedB, M, ptr); }
static int spec_check(void) {
    int e = 0; for (int i = 0; i < ALEN + BLEN; i++) e += (alignedA[i] != refA[i]) + (alignedB[i] != refB[i]); return e;
}
