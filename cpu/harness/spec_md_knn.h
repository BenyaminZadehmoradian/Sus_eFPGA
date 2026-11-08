// md/knn: in position_x/y/z, NL (input.data 1..4); out force_x/y/z (check.data 1..3) = tb/tb_md.cpp
#include "spec_common.h"
extern "C" {
#include "md.h"
#include "support.h"
}
#define SPEC_NAME "md_knn"
static TYPE px[nAtoms] ALIGN64, py[nAtoms] ALIGN64, pz[nAtoms] ALIGN64, fx[nAtoms] ALIGN64, fy[nAtoms] ALIGN64, fz[nAtoms] ALIGN64;
static int32_t nl[nAtoms * maxNeighbors] ALIGN64;
static TYPE ref[3 * nAtoms] ALIGN64;
static region SPEC_OUT[] = {{fx, sizeof fx}, {fy, sizeof fy}, {fz, sizeof fz}};
#define SPEC_NOUT 3
#define SPEC_NCHECK (3 * nAtoms)
static void spec_load(char *pi, char *pc) {
    parse_int32_t_array(find_section_start(pi, 1), px, nAtoms); parse_int32_t_array(find_section_start(pi, 2), py, nAtoms);
    parse_int32_t_array(find_section_start(pi, 3), pz, nAtoms); parse_int32_t_array(find_section_start(pi, 4), nl, nAtoms * maxNeighbors);
    for (int s = 0; s < 3; s++) parse_int32_t_array(find_section_start(pc, s + 1), ref + s * nAtoms, nAtoms);
}
static void spec_zero_outputs(void) { memset(fx, 0, sizeof fx); memset(fy, 0, sizeof fy); memset(fz, 0, sizeof fz); }
static void spec_outputs_from_ref(void) { memcpy(fx, ref, sizeof fx); memcpy(fy, ref + nAtoms, sizeof fy); memcpy(fz, ref + 2 * nAtoms, sizeof fz); }
static void spec_run(void) { md_kernel(fx, fy, fz, px, py, pz, nl); }
static int spec_check(void) {
    int e = 0; for (int i = 0; i < nAtoms; i++) e += (fx[i] != ref[i]) + (fy[i] != ref[nAtoms + i]) + (fz[i] != ref[2 * nAtoms + i]); return e;
}
