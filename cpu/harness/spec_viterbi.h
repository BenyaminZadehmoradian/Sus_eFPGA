// viterbi: in obs (uint8), init, transition, emission (input.data 1..4); out path (uint8, check.data 1) = tb/tb_viterbi.cpp
#include "spec_common.h"
extern "C" {
#include "viterbi.h"
#include "support.h"
}
#define SPEC_NAME "viterbi"
static tok_t obs[N_OBS] ALIGN64;
static prob_t init[N_STATES] ALIGN64, tr[N_STATES * N_STATES] ALIGN64, em[N_STATES * N_TOKENS] ALIGN64;
static state_t path[N_OBS] ALIGN64, ref[N_OBS] ALIGN64;
static region SPEC_OUT[] = {{path, sizeof path}};
#define SPEC_NOUT 1
#define SPEC_NCHECK N_OBS
static void spec_load(char *pi, char *pc) {
    parse_uint8_t_array(find_section_start(pi, 1), obs, N_OBS); parse_int32_t_array(find_section_start(pi, 2), init, N_STATES);
    parse_int32_t_array(find_section_start(pi, 3), tr, N_STATES * N_STATES);
    parse_int32_t_array(find_section_start(pi, 4), em, N_STATES * N_TOKENS);
    parse_uint8_t_array(find_section_start(pc, 1), ref, N_OBS);
}
static void spec_zero_outputs(void) { memset(path, 0, sizeof path); }
static void spec_outputs_from_ref(void) { memcpy(path, ref, sizeof path); }
static void spec_run(void) { viterbi(obs, init, tr, em, path); }
static int spec_check(void) { int e = 0; for (int i = 0; i < N_OBS; i++) e += path[i] != ref[i]; return e; }
