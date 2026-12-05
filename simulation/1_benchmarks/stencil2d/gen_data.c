/* COVERAGE version (owner 2026-11-08, study data_cover): same generator as ../int32_full/gen_data.c, but the inputs come
 * from fullrange.h fr_cover (no repeated value inside a set, both ends of the range in set 0, all sets together cover
 * the whole range when its size allows; env FR_SETS / FR_SET). Output folder: variants/int32_cover/set_<s>.
 */
/* int32 data for MachSuite stencil/stencil2d over the WHOLE overflow-free range, exactly uniform (owner 2026-10-24,
 * same method as gemm_ncubed/variants/int32_full).
 * Range: values drawn from [-LIM, LIM] for orig and filter (both random in MachSuite generate.c), LIM = 15446 = the
 * largest x with 9 * x * x <= INT32_MAX: every output is the int32 sum of 9 products filter * orig, so every partial
 * sum is <= 9 * LIM^2 = 2147210244 <= 2147483647 for ANY input of the range; at LIM + 1 the all-(LIM+1) input reaches
 * 9 * 15447^2 = 2147488281 > INT32_MAX (checked below with int64).
 * Draw: fullrange.h fr_draw (exactly uniform), MachSuite PRNG, seed 1, orig then filter as in generate.c.
 * Outputs (this folder): input.data (orig, filter), check.data (sol of the UNCHANGED machsuite/stencil.c, int32 upstream;
 * sol zeroed before the call as in tb/tb_stencil2d.cpp, so the last 2 rows / columns stay 0), ref.data (the exact
 * result: int64 copy of the kernel; upstream has no double kernel, every value < 2^53 is exact in double), report.txt.
 * Build/run from benchmarks/stencil2d:
 *   gcc -O2 -fsanitize=undefined -fno-sanitize-recover -Imachsuite -I../../flow/data \
 *       variants/int32_full/gen_data.c machsuite/stencil.c machsuite/support.c -lm -o /tmp/gen && \
 *   /tmp/gen variants/int32_full
 */
#include "stencil.h"
#include "fullrange.h"

#define LIM 15446
#define NN (row_size * col_size)

/* int64 copy of stencil (same loop order): output and the largest |intermediate| (product or partial sum) */
static int64_t shadow(const int64_t *orig, const int64_t *filter, int64_t *sol) {
  int64_t mx = 0;
  for (int i = 0; i < NN; i++) sol[i] = 0;
  for (int r = 0; r < row_size - 2; r++)
    for (int c = 0; c < col_size - 2; c++) {
      int64_t temp = 0;
      for (int k1 = 0; k1 < 3; k1++)
        for (int k2 = 0; k2 < 3; k2++) {
          int64_t mul = filter[k1 * 3 + k2] * orig[(r + k1) * col_size + c + k2];
          temp += mul;
          if (llabs(mul) > mx) mx = llabs(mul);
          if (llabs(temp) > mx) mx = llabs(temp);
        }
      sol[r * col_size + c] = temp;
    }
  return mx;
}

int main(int argc, char **argv) {
  const char *dir = argc > 1 ? argv[1] : ".";
  static TYPE orig[NN], filter[f_size], sol[NN];
  static int64_t o[NN], fl[f_size], s[NN];
  static double ref[NN];
  struct prng_rand_t st;
  int i, fd;

  for (i = 0; i < NN; i++) o[i] = LIM;
  for (i = 0; i < f_size; i++) fl[i] = LIM;
  int64_t worst = shadow(o, fl, s);
  for (i = 0; i < NN; i++) o[i] = LIM + 1;
  for (i = 0; i < f_size; i++) fl[i] = LIM + 1;
  int64_t worst1 = shadow(o, fl, s);
  assert(worst <= INT32_MAX && worst1 > INT32_MAX);

  prng_srand(1, &st);
  fr_cover cv; fr_cover_init(&cv, &st, -LIM, LIM, NN + f_size);
  for (i = 0; i < NN; i++) orig[i] = (TYPE)fr_cover_next(&cv);
  for (i = 0; i < f_size; i++) filter[i] = (TYPE)fr_cover_next(&cv);
  for (i = 0; i < NN; i++) { o[i] = orig[i]; sol[i] = 0; }
  for (i = 0; i < f_size; i++) fl[i] = filter[i];
  int64_t seen = shadow(o, fl, s);
  stencil(orig, sol, filter);

  struct fr_err e = {0};
  int64_t lo = 0, hi = 0;
  for (i = 0; i < NN; i++) {
    assert(s[i] == sol[i]);                        /* int32 kernel == int64 copy: no overflow */
    ref[i] = (double)s[i];
    fr_err_add(&e, sol[i], ref[i]);
    if (s[i] < lo) lo = s[i];
    if (s[i] > hi) hi = s[i];
  }

  fd = fr_wopen(dir, "input.data");
  write_section_header(fd); write_int32_t_array(fd, orig, NN);
  write_section_header(fd); write_int32_t_array(fd, filter, f_size);
  close(fd);
  fd = fr_wopen(dir, "check.data");
  write_section_header(fd); write_int32_t_array(fd, sol, NN);
  close(fd);
  fd = fr_wopen(dir, "ref.data");
  fr_write_ref(fd, ref, NN);
  close(fd);

  FILE *f = fr_fopen(dir, "report.txt");
  fprintf(f, "stencil/stencil2d int32 full-range data (variants/int32_cover/gen_data.c, coverage sets)\n"
             "inputs                       orig, filter: values drawn from [%d, %d], exactly uniform (MachSuite PRNG, seed 1)\n"
             "range limit                  9 * LIM^2 <= INT32_MAX; all-LIM input: max |intermediate| %lld <= %d, "
             "all-(LIM+1): %lld > INT32_MAX\n"
             "rejected raw draws           %llu\n"
             "largest |intermediate| seen  %lld; output range [%lld, %lld]\n"
             "check.data                   int32 kernel output == int64 copy of the kernel (no overflow)\n"
             "ref.data                     exact result (int64 copy; upstream stencil2d is int32, no double kernel)\n",
          -LIM, LIM, (long long)worst, INT32_MAX, (long long)worst1, (unsigned long long)fr_rejected,
          (long long)seen, (long long)lo, (long long)hi);
  fr_cover_report(f, "coverage orig, filter", &cv);
  fr_err_print(f, "int32 vs ref.data (exact)", &e);
  fclose(f);
  return 0;
}
