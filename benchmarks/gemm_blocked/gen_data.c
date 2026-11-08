/* COVERAGE version (owner 2026-11-08, study data_cover): same generator as ../int32_full/gen_data.c, but the inputs come
 * from fullrange.h fr_cover (no repeated value inside a set, both ends of the range in set 0, all sets together cover
 * the whole range when its size allows; env FR_SETS / FR_SET). Output folder: variants/int32_cover/set_<s>.
 */
/* int32 data for MachSuite gemm/blocked (bbgemm) over the WHOLE overflow-free range, exactly uniform (owner 2026-10-24,
 * same method as gemm_ncubed/variants/int32_full).
 * Range: values drawn from [-LIM, LIM] for m1 and m2 (both random in MachSuite generate.c), LIM = 5792 = the largest x
 * with 64 * x * x <= INT32_MAX: prod[i][j] is the int32 sum of 64 products m1 * m2; every partial sum of the blocked
 * order has at most 64 products, so |partial sum| <= 64 * LIM^2 = 2147024896 <= 2147483647 for ANY input of the range;
 * at LIM + 1 the all-(LIM+1) input reaches 64 * 5793^2 = 2147766336 > INT32_MAX (checked below with int64).
 * Draw: fullrange.h fr_draw (exactly uniform), MachSuite PRNG, seed 1, m1 and m2 interleaved as in generate.c.
 * Outputs (this folder): input.data (m1, m2), check.data (prod of variants/int32/gemm.c = the unchanged kernel with
 * TYPE int32_t), ref.data (prod of the UNCHANGED upstream machsuite/gemm.c, TYPE double, on the same inputs), report.txt.
 * Build/run from benchmarks/gemm_blocked:
 *   gcc -O2 -c -Imachsuite -Dbbgemm=bbgemm_ref machsuite/gemm.c -o /tmp/ref.o && \
 *   gcc -O2 -fsanitize=undefined -fno-sanitize-recover -Ivariants/int32 -Imachsuite -I../../flow/data \
 *       variants/int32_full/gen_data.c variants/int32/gemm.c machsuite/support.c /tmp/ref.o -lm -o /tmp/gen && \
 *   /tmp/gen variants/int32_full
 */
#include "gemm.h"
#include "fullrange.h"

#define LIM 5792

void bbgemm_ref(double m1[N], double m2[N], double prod[N]);

/* int64 copy of bbgemm (same loop order): output and the largest |intermediate| (product or partial sum) */
static int64_t shadow(const int64_t *m1, const int64_t *m2, int64_t *prod) {
  int64_t mx = 0;
  for (int i = 0; i < N; i++) prod[i] = 0;
  for (int jj = 0; jj < row_size; jj += block_size)
    for (int kk = 0; kk < row_size; kk += block_size)
      for (int i = 0; i < row_size; ++i)
        for (int k = 0; k < block_size; ++k)
          for (int j = 0; j < block_size; ++j) {
            int64_t mul = m1[i * row_size + k + kk] * m2[(k + kk) * row_size + j + jj];
            prod[i * row_size + j + jj] += mul;
            if (llabs(mul) > mx) mx = llabs(mul);
            if (llabs(prod[i * row_size + j + jj]) > mx) mx = llabs(prod[i * row_size + j + jj]);
          }
  return mx;
}

int main(int argc, char **argv) {
  const char *dir = argc > 1 ? argv[1] : ".";
  static TYPE m1[N], m2[N], prod[N];
  static int64_t a[N], b[N], p[N];
  static double dm1[N], dm2[N], dprod[N];
  struct prng_rand_t st;
  int i, fd;

  /* bound of the range: worst case = every input equal to +LIM (all products and partial sums at their maximum) */
  for (i = 0; i < N; i++) a[i] = b[i] = LIM;
  int64_t worst = shadow(a, b, p);
  for (i = 0; i < N; i++) a[i] = b[i] = LIM + 1;
  int64_t worst1 = shadow(a, b, p);
  assert(worst <= INT32_MAX && worst1 > INT32_MAX);

  prng_srand(1, &st);
  fr_cover cv; fr_cover_init(&cv, &st, -LIM, LIM, 2 * N);
  for (i = 0; i < N; i++) {
    m1[i] = (TYPE)fr_cover_next(&cv);
    m2[i] = (TYPE)fr_cover_next(&cv);
  }
  for (i = 0; i < N; i++) { a[i] = m1[i]; b[i] = m2[i]; dm1[i] = m1[i]; dm2[i] = m2[i]; prod[i] = 0; dprod[i] = 0; }
  int64_t seen = shadow(a, b, p);
  bbgemm(m1, m2, prod);
  bbgemm_ref(dm1, dm2, dprod);

  struct fr_err e = {0};
  int64_t lo = 0, hi = 0;
  for (i = 0; i < N; i++) {
    assert(p[i] == prod[i]);                       /* int32 kernel == int64 copy: no overflow */
    fr_err_add(&e, prod[i], dprod[i]);
    if (p[i] < lo) lo = p[i];
    if (p[i] > hi) hi = p[i];
  }

  fd = fr_wopen(dir, "input.data");
  write_section_header(fd); write_int32_t_array(fd, m1, N);
  write_section_header(fd); write_int32_t_array(fd, m2, N);
  close(fd);
  fd = fr_wopen(dir, "check.data");
  write_section_header(fd); write_int32_t_array(fd, prod, N);
  close(fd);
  fd = fr_wopen(dir, "ref.data");
  fr_write_ref(fd, dprod, N);
  close(fd);

  FILE *f = fr_fopen(dir, "report.txt");
  fprintf(f, "gemm/blocked int32 full-range data (variants/int32_cover/gen_data.c, coverage sets)\n"
             "inputs                       m1, m2: values drawn from [%d, %d], exactly uniform (MachSuite PRNG, seed 1)\n"
             "range limit                  64 * LIM^2 <= INT32_MAX; all-LIM input: max |intermediate| %lld <= %d, "
             "all-(LIM+1): %lld > INT32_MAX\n"
             "rejected raw draws           %llu\n"
             "largest |intermediate| seen  %lld; output range [%lld, %lld]\n"
             "check.data                   int32 kernel output == int64 copy of the kernel (no overflow)\n",
          -LIM, LIM, (long long)worst, INT32_MAX, (long long)worst1, (unsigned long long)fr_rejected,
          (long long)seen, (long long)lo, (long long)hi);
  fr_cover_report(f, "coverage m1, m2", &cv);
  fr_err_print(f, "int32 vs ref.data (double)", &e);
  fclose(f);
  return 0;
}
