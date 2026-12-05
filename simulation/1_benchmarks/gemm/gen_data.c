/* COVERAGE version (owner 2026-11-08, study data_cover): same generator as ../int32_full/gen_data.c, but the inputs come
 * from fullrange.h fr_cover (no repeated value inside a set, both ends of the range in set 0, all sets together cover
 * the whole range when its size allows; env FR_SETS / FR_SET). Output folder: variants/int32_cover/set_<s>.
 */
/* int32 data for MachSuite gemm/ncubed over the WHOLE overflow-free range, exactly uniform (owner 2026-10-24).
 * Range: values drawn from [-LIM, LIM] for m1 and m2, LIM = 5792 = the largest x with 64 * x * x <= INT32_MAX (64
 * products are summed in an int32: 64 * 5792^2 = 2147024896 <= 2147483647, 64 * 5793^2 = 2147766336 > 2147483647),
 * so no input of this range can overflow the int32 sum (all-LIM / all-(LIM+1) inputs checked below with int64).
 * Draw: fullrange.h fr_draw (exactly uniform; flow/data/fullrange.h), same PRNG and seed as MachSuite generate.c
 * (prng_srand(1), m1 and m2 interleaved).
 * Outputs (this folder): input.data (m1, m2), check.data (prod of the UNCHANGED MachSuite gemm.c with TYPE=int32_t,
 * gemm.h of variants/int32), ref.data (prod of the UNCHANGED upstream machsuite/gemm.c, TYPE double, same inputs),
 * report.txt. input.data and check.data are byte-identical to the first version of this generator (2026-10-24).
 * Build/run from benchmarks/gemm_ncubed:
 *   gcc -O2 -c -Imachsuite -Dgemm=gemm_ref machsuite/gemm.c -o /tmp/ref.o && \
 *   gcc -O2 -fsanitize=undefined -fno-sanitize-recover -Ivariants/int32 -Imachsuite -I../../flow/data \
 *       variants/int32_full/gen_data.c variants/int32/gemm.c machsuite/support.c /tmp/ref.o -lm -o /tmp/gen && \
 *   /tmp/gen variants/int32_full
 */
#include "gemm.h"
#include "fullrange.h"

#define LIM 5792

void gemm_ref(double m1[N], double m2[N], double prod[N]);

/* int64 copy of gemm.c (same loop order): output and the largest |intermediate| (product or partial sum) */
static int64_t shadow(const int64_t *m1, const int64_t *m2, int64_t *prod) {
  int64_t mx = 0;
  for (int i = 0; i < row_size; i++)
    for (int j = 0; j < col_size; j++) {
      int64_t sum = 0;
      for (int k = 0; k < row_size; k++) {
        int64_t mult = m1[i * col_size + k] * m2[k * col_size + j];
        sum += mult;
        if (llabs(mult) > mx) mx = llabs(mult);
        if (llabs(sum) > mx) mx = llabs(sum);
      }
      prod[i * col_size + j] = sum;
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
  for (i = 0; i < N; i++) { a[i] = m1[i]; b[i] = m2[i]; dm1[i] = m1[i]; dm2[i] = m2[i]; }
  int64_t seen = shadow(a, b, p);
  gemm(m1, m2, prod);
  gemm_ref(dm1, dm2, dprod);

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
  fprintf(f, "gemm/ncubed int32 full-range data (variants/int32_cover/gen_data.c, coverage sets)\n"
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
