// gemm/ncubed: in m1, m2 (input.data sections 1, 2); out prod (check.data section 1) = tb/tb_gemm.cpp
#include "spec_common.h"
extern "C" {
#include "gemm.h"
#include "support.h"
}
#define SPEC_NAME "gemm_ncubed"
static TYPE m1[N] ALIGN64, m2[N] ALIGN64, prod[N] ALIGN64, ref[N] ALIGN64;
static region SPEC_OUT[] = {{prod, sizeof prod}};
#define SPEC_NOUT 1
#define SPEC_NCHECK N
static void spec_load(char *pi, char *pc) {
    parse_int32_t_array(find_section_start(pi, 1), m1, N); parse_int32_t_array(find_section_start(pi, 2), m2, N);
    parse_int32_t_array(find_section_start(pc, 1), ref, N);
}
static void spec_zero_outputs(void) { memset(prod, 0, sizeof prod); }
static void spec_outputs_from_ref(void) { memcpy(prod, ref, sizeof prod); }
static void spec_run(void) { gemm(m1, m2, prod); }
static int spec_check(void) { int e = 0; for (int i = 0; i < N; i++) e += prod[i] != ref[i]; return e; }
