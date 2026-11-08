/* COVERAGE version (owner 2026-11-08, study data_cover): same generator as ../int32_full/gen_data.c, but the inputs come
 * from fullrange.h fr_cover (no repeated value inside a set, both ends of the range in set 0, all sets together cover
 * the whole range when its size allows; env FR_SETS / FR_SET). Output folder: variants/int32_cover/set_<s>.
 */
/* int32 data for MachSuite viterbi over the WHOLE overflow-free range, exactly uniform (owner 2026-10-24, same method as
 * gemm_ncubed/variants/int32_full).
 * Inputs: transition, emission, init (all random in MachSuite generate.c) = values drawn from [-LIM, LIM];
 * obs = tokens drawn from [0, N_TOKENS-1] (a token is an index, its whole valid range). The kernel only adds and compares
 * (no multiplication): llike[0] = init + emission (<= 2 LIM), each time step adds one transition and one emission to a
 * llike of the step before (min over prev), so |llike[t]| <= 2 LIM (t+1) and the largest intermediate is
 * llike[138] + transition + emission <= 280 LIM at t = N_OBS-1 = 139 (backtrack: llike[t] + transition <= 279 LIM).
 * LIM = 7669584 = floor(INT32_MAX / 280): 280 LIM = 2147483520 for ANY input of the range; the all-LIM input reaches it
 * and the all-(LIM+1) input reaches 2147483800 > INT32_MAX (checked below with int64).
 * Negative values have no probability meaning (-log P >= 0), but the kernel computes them exactly like positive ones;
 * they are part of the int32 input range the owner asked for.
 * Draw: fullrange.h fr_draw (exactly uniform), MachSuite PRNG, seed 1, in the order of generate.c: transition,
 * emission, init, obs.
 * Outputs (this folder): input.data (obs, init, transition, emission), check.data (path of variants/int32/viterbi.c =
 * the unchanged kernel with TYPE int32_t), ref.data (path of the UNCHANGED upstream machsuite/viterbi.c, TYPE double,
 * same inputs), report.txt.
 * Build/run from benchmarks/viterbi:
 *   gcc -O2 -c -Imachsuite -Dviterbi=viterbi_ref machsuite/viterbi.c -o /tmp/ref.o && \
 *   gcc -O2 -fsanitize=undefined -fno-sanitize-recover -Ivariants/int32 -Imachsuite -I../../flow/data \
 *       variants/int32_full/gen_data.c variants/int32/viterbi.c machsuite/support.c /tmp/ref.o -lm -o /tmp/gen && \
 *   /tmp/gen variants/int32_full
 */
#include "viterbi.h"
#include "fullrange.h"

#define LIM 7669584

int viterbi_ref(tok_t obs[N_OBS], double init[N_STATES], double transition[N_STATES*N_STATES],
                double emission[N_STATES*N_TOKENS], state_t path[N_OBS]);

static int64_t upd(int64_t mx, int64_t v) { return llabs(v) > mx ? llabs(v) : mx; }

/* int64 copy of viterbi (same loops, same left-to-right additions): path and the largest |intermediate| */
static int64_t shadow(const tok_t *obs, const int64_t *init, const int64_t *tr, const int64_t *em, state_t *path,
                      int64_t *best) {
  static int64_t ll[N_OBS][N_STATES];
  int64_t mx = 0, min_p, p;
  int t, s, prev, curr, min_s;
  for (s = 0; s < N_STATES; s++) { ll[0][s] = init[s] + em[s * N_TOKENS + obs[0]]; mx = upd(mx, ll[0][s]); }
  for (t = 1; t < N_OBS; t++)
    for (curr = 0; curr < N_STATES; curr++) {
      for (prev = 0; prev < N_STATES; prev++) {
        int64_t a = ll[t - 1][prev] + tr[prev * N_STATES + curr];
        p = a + em[curr * N_TOKENS + obs[t]];
        mx = upd(mx, a); mx = upd(mx, p);
        if (prev == 0 || p < min_p) min_p = p;
      }
      ll[t][curr] = min_p;
    }
  min_s = 0; min_p = ll[N_OBS - 1][0];
  for (s = 1; s < N_STATES; s++) if (ll[N_OBS - 1][s] < min_p) { min_p = ll[N_OBS - 1][s]; min_s = s; }
  *best = min_p;
  path[N_OBS - 1] = min_s;
  for (t = N_OBS - 2; t >= 0; t--) {
    for (s = 0; s < N_STATES; s++) {
      p = ll[t][s] + tr[s * N_STATES + path[t + 1]];
      mx = upd(mx, p);
      if (s == 0 || p < min_p) { min_p = p; min_s = s; }
    }
    path[t] = min_s;
  }
  return mx;
}

int main(int argc, char **argv) {
  const char *dir = argc > 1 ? argv[1] : ".";
  static struct bench_args_t a;
  static int64_t i64[N_STATES], t64[N_STATES * N_STATES], e64[N_STATES * N_TOKENS];
  static double di[N_STATES], dt[N_STATES * N_STATES], de[N_STATES * N_TOKENS], dpath[N_OBS];
  static state_t spath[N_OBS], rpath[N_OBS];
  struct prng_rand_t st;
  int64_t best, best1;
  int i, fd;

  for (i = 0; i < N_OBS; i++) a.obs[i] = 0;
  for (i = 0; i < N_STATES; i++) i64[i] = LIM;
  for (i = 0; i < N_STATES * N_STATES; i++) t64[i] = LIM;
  for (i = 0; i < N_STATES * N_TOKENS; i++) e64[i] = LIM;
  int64_t worst = shadow(a.obs, i64, t64, e64, spath, &best);
  for (i = 0; i < N_STATES; i++) i64[i] = LIM + 1;
  for (i = 0; i < N_STATES * N_STATES; i++) t64[i] = LIM + 1;
  for (i = 0; i < N_STATES * N_TOKENS; i++) e64[i] = LIM + 1;
  int64_t worst1 = shadow(a.obs, i64, t64, e64, spath, &best1);
  assert(worst <= INT32_MAX && worst1 > INT32_MAX);

  prng_srand(1, &st);
  fr_cover cv, co;
  fr_cover_init(&cv, &st, -LIM, LIM, N_STATES * N_STATES + N_STATES * N_TOKENS + N_STATES);
  fr_cover_init(&co, &st, 0, N_TOKENS - 1, N_OBS);
  for (i = 0; i < N_STATES * N_STATES; i++) a.transition[i] = (prob_t)fr_cover_next(&cv);
  for (i = 0; i < N_STATES * N_TOKENS; i++) a.emission[i] = (prob_t)fr_cover_next(&cv);
  for (i = 0; i < N_STATES; i++) a.init[i] = (prob_t)fr_cover_next(&cv);
  for (i = 0; i < N_OBS; i++) a.obs[i] = (tok_t)fr_cover_next(&co);

  for (i = 0; i < N_STATES; i++) { i64[i] = a.init[i]; di[i] = a.init[i]; }
  for (i = 0; i < N_STATES * N_STATES; i++) { t64[i] = a.transition[i]; dt[i] = a.transition[i]; }
  for (i = 0; i < N_STATES * N_TOKENS; i++) { e64[i] = a.emission[i]; de[i] = a.emission[i]; }
  int64_t seen = shadow(a.obs, i64, t64, e64, spath, &best);

  fd = fr_wopen(dir, "input.data");        /* written before the kernel call: obs is an input only */
  write_section_header(fd); write_uint8_t_array(fd, a.obs, N_OBS);
  write_section_header(fd); write_int32_t_array(fd, a.init, N_STATES);
  write_section_header(fd); write_int32_t_array(fd, a.transition, N_STATES * N_STATES);
  write_section_header(fd); write_int32_t_array(fd, a.emission, N_STATES * N_TOKENS);
  close(fd);

  viterbi(a.obs, a.init, a.transition, a.emission, a.path);
  viterbi_ref(a.obs, di, dt, de, rpath);

  struct fr_err e = {0};
  for (i = 0; i < N_OBS; i++) {
    assert(spath[i] == a.path[i]);                 /* int32 kernel == int64 copy: no overflow */
    dpath[i] = rpath[i];
    fr_err_add(&e, a.path[i], rpath[i]);
  }

  fd = fr_wopen(dir, "check.data");
  write_section_header(fd); write_uint8_t_array(fd, a.path, N_OBS);
  close(fd);
  fd = fr_wopen(dir, "ref.data");
  fr_write_ref(fd, dpath, N_OBS);
  close(fd);

  FILE *f = fr_fopen(dir, "report.txt");
  fprintf(f, "viterbi int32 full-range data (variants/int32_cover/gen_data.c, coverage sets)\n"
             "inputs                       init, transition, emission: values drawn from [%d, %d]; obs: tokens drawn from "
             "[0, %d]; exactly uniform (MachSuite PRNG, seed 1)\n"
             "range limit                  280 * LIM <= INT32_MAX; all-LIM input: max |intermediate| %lld <= %d, "
             "all-(LIM+1): %lld > INT32_MAX\n"
             "rejected raw draws           %llu\n"
             "largest |intermediate| seen  %lld; cost of the best path %lld\n"
             "check.data                   int32 kernel path == int64 copy of the kernel (no overflow)\n",
          -LIM, LIM, N_TOKENS - 1, (long long)worst, INT32_MAX, (long long)worst1, (unsigned long long)fr_rejected,
          (long long)seen, (long long)best);
  fr_cover_report(f, "coverage transition, emission, init", &cv);
  fr_cover_report(f, "coverage obs", &co);
  fr_err_print(f, "int32 path vs ref.data path", &e);
  fclose(f);
  return 0;
}
