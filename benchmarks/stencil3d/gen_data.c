/* COVERAGE version (owner 2026-11-08, study data_cover): same generator as ../int32_full/gen_data.c, but the inputs come
 * from fullrange.h fr_cover (no repeated value inside a set, both ends of the range in set 0, all sets together cover
 * the whole range when its size allows; env FR_SETS / FR_SET). Output folder: variants/int32_cover/set_<s>.
 */
/* int32 data for MachSuite stencil/stencil3d over the WHOLE overflow-free range, exactly uniform (owner 2026-10-24,
 * same method as gemm_ncubed/variants/int32_full).
 * Inputs: C = {6, -1}, the constants of the problem (MachSuite generate.c: "3D discrete Laplacian", C[0] = 6,
 * C[1] = -1, not random), kept; orig (random in generate.c) = values drawn from [-LIM, LIM], LIM = 178956970 = the
 * largest x with 12 * x <= INT32_MAX: sum1 = 6 neighbours (<= 6 LIM), mul0 = 6 * orig (<= 6 LIM), mul1 = -sum1
 * (<= 6 LIM), sol = mul0 + mul1 (<= 12 LIM = 2147483640) for ANY orig of the range; the checkerboard input (+LIM where
 * i+j+k is even, -LIM where odd) reaches 12 LIM, and at LIM + 1 it reaches 2147483652 > INT32_MAX (checked below).
 * Draw: fullrange.h fr_draw (exactly uniform), MachSuite PRNG, seed 1, orig in index order as in generate.c.
 * Outputs (this folder): input.data (C, orig), check.data (sol of the UNCHANGED machsuite/stencil.c, int32 upstream),
 * ref.data (the exact result: int64 copy of the kernel; upstream has no double kernel, every value < 2^53 is exact in
 * double), report.txt.
 * Build/run from benchmarks/stencil3d:
 *   gcc -O2 -fsanitize=undefined -fno-sanitize-recover -Imachsuite -I../../flow/data \
 *       variants/int32_full/gen_data.c machsuite/stencil.c machsuite/support.c -lm -o /tmp/gen && \
 *   /tmp/gen variants/int32_full
 */
#include "stencil.h"
#include "fullrange.h"

#define LIM 178956970
#define X(k, j, i) INDX(row_size, col_size, k, j, i)

static int64_t upd(int64_t mx, int64_t v) { return llabs(v) > mx ? llabs(v) : mx; }

/* int64 copy of stencil3d (same loops): output and the largest |intermediate| */
static int64_t shadow(const int64_t *C, const int64_t *orig, int64_t *sol) {
  int64_t mx = 0;
  int i, j, k;
  for (j = 0; j < col_size; j++)
    for (k = 0; k < row_size; k++) {
      sol[X(k, j, 0)] = orig[X(k, j, 0)];
      sol[X(k, j, height_size - 1)] = orig[X(k, j, height_size - 1)];
    }
  for (i = 1; i < height_size - 1; i++)
    for (k = 0; k < row_size; k++) {
      sol[X(k, 0, i)] = orig[X(k, 0, i)];
      sol[X(k, col_size - 1, i)] = orig[X(k, col_size - 1, i)];
    }
  for (i = 1; i < height_size - 1; i++)
    for (j = 1; j < col_size - 1; j++) {
      sol[X(0, j, i)] = orig[X(0, j, i)];
      sol[X(row_size - 1, j, i)] = orig[X(row_size - 1, j, i)];
    }
  for (i = 1; i < height_size - 1; i++)
    for (j = 1; j < col_size - 1; j++)
      for (k = 1; k < row_size - 1; k++) {
        int64_t sum0 = orig[X(k, j, i)], sum1 = 0;
        const int64_t nb[6] = {orig[X(k, j, i + 1)], orig[X(k, j, i - 1)], orig[X(k, j + 1, i)],
                               orig[X(k, j - 1, i)], orig[X(k + 1, j, i)], orig[X(k - 1, j, i)]};
        for (int n = 0; n < 6; n++) { sum1 += nb[n]; mx = upd(mx, sum1); }   /* left-to-right partial sums */
        int64_t mul0 = sum0 * C[0], mul1 = sum1 * C[1];
        mx = upd(mx, sum0); mx = upd(mx, mul0); mx = upd(mx, mul1); mx = upd(mx, mul0 + mul1);
        sol[X(k, j, i)] = mul0 + mul1;
      }
  return mx;
}

int main(int argc, char **argv) {
  const char *dir = argc > 1 ? argv[1] : ".";
  static TYPE C[2] = {6, -1}, orig[SIZE], sol[SIZE];
  static int64_t c64[2] = {6, -1}, o[SIZE], s[SIZE];
  static double ref[SIZE];
  struct prng_rand_t st;
  int i, j, k, fd;

  for (i = 0; i < height_size; i++)
    for (j = 0; j < col_size; j++)
      for (k = 0; k < row_size; k++) o[X(k, j, i)] = ((i + j + k) % 2 ? -1 : 1) * (int64_t)LIM;
  int64_t worst = shadow(c64, o, s);
  for (i = 0; i < SIZE; i++) o[i] = o[i] > 0 ? LIM + 1 : -(LIM + 1);
  int64_t worst1 = shadow(c64, o, s);
  assert(worst <= INT32_MAX && worst1 > INT32_MAX);

  prng_srand(1, &st);
  fr_cover cv; fr_cover_init(&cv, &st, -LIM, LIM, SIZE);
  for (i = 0; i < SIZE; i++) orig[i] = (TYPE)fr_cover_next(&cv);
  for (i = 0; i < SIZE; i++) { o[i] = orig[i]; sol[i] = 0; }
  int64_t seen = shadow(c64, o, s);
  stencil3d(C, orig, sol);

  struct fr_err e = {0};
  int64_t lo = 0, hi = 0;
  for (i = 0; i < SIZE; i++) {
    assert(s[i] == sol[i]);                        /* int32 kernel == int64 copy: no overflow */
    ref[i] = (double)s[i];
    fr_err_add(&e, sol[i], ref[i]);
    if (s[i] < lo) lo = s[i];
    if (s[i] > hi) hi = s[i];
  }

  fd = fr_wopen(dir, "input.data");
  write_section_header(fd); write_int32_t_array(fd, C, 2);
  write_section_header(fd); write_int32_t_array(fd, orig, SIZE);
  close(fd);
  fd = fr_wopen(dir, "check.data");
  write_section_header(fd); write_int32_t_array(fd, sol, SIZE);
  close(fd);
  fd = fr_wopen(dir, "ref.data");
  fr_write_ref(fd, ref, SIZE);
  close(fd);

  FILE *f = fr_fopen(dir, "report.txt");
  fprintf(f, "stencil/stencil3d int32 full-range data (variants/int32_cover/gen_data.c, coverage sets)\n"
             "inputs                       C = {6, -1} (problem constants of generate.c, kept); orig: values drawn from "
             "[%d, %d], exactly uniform (MachSuite PRNG, seed 1)\n"
             "range limit                  12 * LIM <= INT32_MAX; checkerboard +-LIM: max |intermediate| %lld <= %d, "
             "+-(LIM+1): %lld > INT32_MAX\n"
             "rejected raw draws           %llu\n"
             "largest |intermediate| seen  %lld; output range [%lld, %lld]\n"
             "check.data                   int32 kernel output == int64 copy of the kernel (no overflow)\n"
             "ref.data                     exact result (int64 copy; upstream stencil3d is int32, no double kernel)\n",
          -LIM, LIM, (long long)worst, INT32_MAX, (long long)worst1, (unsigned long long)fr_rejected,
          (long long)seen, (long long)lo, (long long)hi);
  fr_cover_report(f, "coverage orig", &cv);
  fr_err_print(f, "int32 vs ref.data (exact)", &e);
  fclose(f);
  return 0;
}
