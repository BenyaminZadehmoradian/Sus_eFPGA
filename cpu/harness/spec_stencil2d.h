// stencil2d: in orig, filter (input.data 1, 2); out sol (check.data 1) = tb/tb_stencil2d.cpp
#include "spec_common.h"
extern "C" {
#include "stencil.h"
#include "support.h"
}
#define SPEC_NAME "stencil2d"
#define S2D_N (row_size * col_size)
static TYPE orig[S2D_N] ALIGN64, sol[S2D_N] ALIGN64, filter[f_size] ALIGN64, ref[S2D_N] ALIGN64;
static region SPEC_OUT[] = {{sol, sizeof sol}};
#define SPEC_NOUT 1
#define SPEC_NCHECK S2D_N
static void spec_load(char *pi, char *pc) {
    parse_int32_t_array(find_section_start(pi, 1), orig, S2D_N); parse_int32_t_array(find_section_start(pi, 2), filter, f_size);
    parse_int32_t_array(find_section_start(pc, 1), ref, S2D_N);
}
static void spec_zero_outputs(void) { memset(sol, 0, sizeof sol); }
static void spec_outputs_from_ref(void) { memcpy(sol, ref, sizeof sol); }
static void spec_run(void) { stencil(orig, sol, filter); }
static int spec_check(void) { int e = 0; for (int i = 0; i < S2D_N; i++) e += sol[i] != ref[i]; return e; }
