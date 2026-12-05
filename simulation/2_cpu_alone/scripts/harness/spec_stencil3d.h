// stencil3d: in C (input.data 1), orig (input.data 2); out sol (check.data 1) = tb/tb_stencil3d.cpp
#include "spec_common.h"
extern "C" {
#include "stencil.h"
#include "support.h"
}
#define SPEC_NAME "stencil3d"
static TYPE coef[2] ALIGN64, orig[SIZE] ALIGN64, sol[SIZE] ALIGN64, ref[SIZE] ALIGN64;
static region SPEC_OUT[] = {{sol, sizeof sol}};
#define SPEC_NOUT 1
#define SPEC_NCHECK SIZE
static void spec_load(char *pi, char *pc) {
    parse_int32_t_array(find_section_start(pi, 1), coef, 2); parse_int32_t_array(find_section_start(pi, 2), orig, SIZE);
    parse_int32_t_array(find_section_start(pc, 1), ref, SIZE);
}
static void spec_zero_outputs(void) { memset(sol, 0, sizeof sol); }
static void spec_outputs_from_ref(void) { memcpy(sol, ref, sizeof sol); }
static void spec_run(void) { stencil3d(coef, orig, sol); }
static int spec_check(void) { int e = 0; for (int i = 0; i < SIZE; i++) e += sol[i] != ref[i]; return e; }
