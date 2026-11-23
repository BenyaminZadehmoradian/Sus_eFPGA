/* int32 data for MachSuite spmv/ellpack over the WHOLE overflow-free range, exactly uniform (owner 2026-11-09, same
 * method as gemm_ncubed/variants/int32_full, M41).
 * Sparse structure kept: cols (N*L = 4940) and the position of the nonzeros are read unchanged from the upstream
 * machsuite/input.data (the IEEE 494-bus matrix, N = 494 rows, L = 10 slots per row, NNZ = 1666 nonzeros). In every
 * row the nonzeros fill the first slots (generate.c: "index = L*row + row_fill[row]"); the other slots are padding with
 * value 0 (generate.c: "value DOES matter (must be 0)") and column 0; asserted below. Values: the NNZ real nzval slots
 * and vec (N) = every integer in [-LIM, LIM] (in generate.c nzval comes from the matrix file, vec from the PRNG; here
 * both from the PRNG); padding stays 0.
 * Range: spmv.c (variants/int32) sums L products nzval * vec[cols] of one row in an int32 starting from out[i] = 0
 * (local_support.c memsets the arguments); padding products are 0 and the longest row has R = 10 nonzeros, so every
 * intermediate is <= R * LIM^2. LIM = 14654 = the largest x with 10 x^2 <= INT32_MAX (10 * 14654^2 = 2147397160,
 * 10 * 14655^2 = 2147690250 > 2147483647); checked below with an int64 copy of the kernel on the all-LIM /
 * all-(LIM+1) input of this structure (padding 0).
 * Draw: fullrange.h fr_draw (exactly uniform), MachSuite PRNG, seed 1, order of generate.c: the NNZ values in the
 * order generate.c stores them (rows ascending, slots ascending), then vec.
 * Outputs (this folder): input.data (nzval, cols, vec as local_support.c), check.data (out of the UNCHANGED MachSuite
 * spmv.c with TYPE = int32_t, spmv.h of variants/int32), ref.data (out of the UNCHANGED upstream machsuite/spmv.c,
 * TYPE double, same inputs), report.txt.
 * Build/run from benchmarks/spmv_ellpack (or bash flow/data/make_full_range.sh spmv_ellpack):
 *   gcc -O2 -c -Imachsuite -Dellpack=ellpack_ref machsuite/spmv.c -o /tmp/ref.o && \
 *   gcc -O2 -fsanitize=undefined -fno-sanitize-recover -Ivariants/int32 -Imachsuite -I../../flow/data \
 *       variants/int32_full/gen_data.c variants/int32/spmv.c machsuite/support.c /tmp/ref.o -lm -o /tmp/gen && \
 *   /tmp/gen machsuite variants/int32_full
 */
#include "spmv.h"
#include "fullrange.h"

#define LIM 14654

void ellpack_ref(double nzval[N * L], int32_t cols[N * L], double vec[N], double out[N]);

/* int64 copy of spmv.c (same loop order, out starts at 0): output and the largest |intermediate| */
static int64_t shadow(const int64_t *nzval, const int32_t *cols, const int64_t *vec, int64_t *out) {
  int64_t mx = 0;
  for (int i = 0; i < N; i++) {
    int64_t sum = 0;
    for (int j = 0; j < L; j++) {
      int64_t si = nzval[j + i * L] * vec[cols[j + i * L]];
      sum += si;
      if (llabs(si) > mx) mx = llabs(si);
      if (llabs(sum) > mx) mx = llabs(sum);
    }
    out[i] = sum;
  }
  return mx;
}

int main(int argc, char **argv) {
  const char *up = argc > 1 ? argv[1] : "machsuite", *dir = argc > 2 ? argv[2] : ".";
  static TYPE nzval[N * L], vec[N], out[N];
  static int32_t cols[N * L], fill[N];
  static double up_nz[N * L], dnz[N * L], dvec[N], dout[N];
  static int64_t a[N * L], b[N], p[N];
  struct prng_rand_t st;
  int i, j, fd, rmax = 0, nnz = 0;
  char path[512];

  snprintf(path, sizeof path, "%s/input.data", up);
  fd = open(path, O_RDONLY); assert(fd >= 0);
  char *s = readfile(fd); close(fd);
  parse_double_array(find_section_start(s, 1), up_nz, N * L);
  parse_int32_t_array(find_section_start(s, 2), cols, N * L);
  free(s);
  for (i = 0; i < N; i++) {          /* real slots = a prefix of each row, padding value 0 and column 0 */
    fill[i] = 0;
    while (fill[i] < L && up_nz[i * L + fill[i]] != 0.0) fill[i]++;
    for (j = fill[i]; j < L; j++) assert(up_nz[i * L + j] == 0.0 && cols[i * L + j] == 0);
    for (j = 0; j < L; j++) assert(cols[i * L + j] >= 0 && cols[i * L + j] < N);
    nnz += fill[i];
    if (fill[i] > rmax) rmax = fill[i];
  }
  assert(nnz == NNZ && rmax == 10);

  for (i = 0; i < N; i++) for (j = 0; j < L; j++) a[i * L + j] = j < fill[i] ? LIM : 0;
  for (i = 0; i < N; i++) b[i] = LIM;
  int64_t worst = shadow(a, cols, b, p);
  for (i = 0; i < N; i++) for (j = 0; j < L; j++) a[i * L + j] = j < fill[i] ? LIM + 1 : 0;
  for (i = 0; i < N; i++) b[i] = LIM + 1;
  int64_t worst1 = shadow(a, cols, b, p);
  assert(worst <= INT32_MAX && worst1 > INT32_MAX);

  prng_srand(1, &st);
  for (i = 0; i < N; i++) for (j = 0; j < L; j++) nzval[i * L + j] = j < fill[i] ? (TYPE)fr_draw(&st, -LIM, LIM) : 0;
  for (i = 0; i < N; i++) vec[i] = (TYPE)fr_draw(&st, -LIM, LIM);
  for (i = 0; i < N * L; i++) { a[i] = nzval[i]; dnz[i] = nzval[i]; }
  for (i = 0; i < N; i++) { b[i] = vec[i]; dvec[i] = vec[i]; out[i] = 0; dout[i] = 0; }   /* local_support.c memsets */
  int64_t seen = shadow(a, cols, b, p);
  ellpack(nzval, cols, vec, out);
  ellpack_ref(dnz, cols, dvec, dout);

  struct fr_err e = {0};
  int64_t lo = 0, hi = 0;
  for (i = 0; i < N; i++) {
    assert(p[i] == out[i]);                        /* int32 kernel == int64 copy: no overflow */
    fr_err_add(&e, out[i], dout[i]);
    if (p[i] < lo) lo = p[i];
    if (p[i] > hi) hi = p[i];
  }

  fd = fr_wopen(dir, "input.data");
  write_section_header(fd); write_int32_t_array(fd, nzval, N * L);
  write_section_header(fd); write_int32_t_array(fd, cols, N * L);
  write_section_header(fd); write_int32_t_array(fd, vec, N);
  close(fd);
  fd = fr_wopen(dir, "check.data");
  write_section_header(fd); write_int32_t_array(fd, out, N);
  close(fd);
  fd = fr_wopen(dir, "ref.data");
  fr_write_ref(fd, dout, N);
  close(fd);

  FILE *f = fr_fopen(dir, "report.txt");
  fprintf(f, "spmv/ellpack int32 full-range data (variants/int32_full/gen_data.c)\n"
             "inputs                       nzval (the %d real slots), vec: every integer in [%d, %d], exactly uniform "
             "(MachSuite PRNG, seed 1); padding slots 0; cols: upstream input.data (494-bus matrix, L %d)\n"
             "range limit                  R * LIM^2 <= INT32_MAX, R = longest row = %d; all-LIM input: max |intermediate| "
             "%lld <= %d, all-(LIM+1): %lld > INT32_MAX\n"
             "rejected raw draws           %llu\n"
             "largest |intermediate| seen  %lld; output range [%lld, %lld]\n"
             "check.data                   int32 kernel output == int64 copy of the kernel (no overflow)\n",
          NNZ, -LIM, LIM, L, rmax, (long long)worst, INT32_MAX, (long long)worst1, (unsigned long long)fr_rejected,
          (long long)seen, (long long)lo, (long long)hi);
  fr_err_print(f, "int32 vs ref.data (double)", &e);
  fclose(f);
  return 0;
}
