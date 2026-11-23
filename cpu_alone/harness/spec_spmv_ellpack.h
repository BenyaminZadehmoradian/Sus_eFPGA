// spmv/ellpack: in nzval, cols, vec (input.data 1..3); out (check.data 1) = tb/tb_spmv_ellpack.cpp
// ellpack() starts every row from out[i] (upstream local_support.c zeroes it): out is a static array (starts at 0), so
// k_warm (outputs not touched before the ROI) gives the upstream result too; k_warm_prod / k_cold_in zero it again.
#include "spec_common.h"
extern "C" {
#include "spmv.h"
#include "support.h"
}
#define SPEC_NAME "spmv_ellpack"
static TYPE nzval[N * L] ALIGN64, vec[N] ALIGN64, out[N] ALIGN64, ref[N] ALIGN64;
static int32_t cols[N * L] ALIGN64;
static region SPEC_OUT[] = {{out, sizeof out}};
#define SPEC_NOUT 1
#define SPEC_NCHECK N
static void spec_load(char *pi, char *pc) {
    parse_int32_t_array(find_section_start(pi, 1), nzval, N * L); parse_int32_t_array(find_section_start(pi, 2), cols, N * L);
    parse_int32_t_array(find_section_start(pi, 3), vec, N);
    parse_int32_t_array(find_section_start(pc, 1), ref, N);
}
static void spec_zero_outputs(void) { memset(out, 0, sizeof out); }
static void spec_outputs_from_ref(void) { memcpy(out, ref, sizeof out); }
static void spec_run(void) { ellpack(nzval, cols, vec, out); }
static int spec_check(void) { int e = 0; for (int i = 0; i < N; i++) e += out[i] != ref[i]; return e; }
