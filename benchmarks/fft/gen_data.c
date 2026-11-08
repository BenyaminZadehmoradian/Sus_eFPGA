/* COVERAGE version (owner 2026-11-08, study data_cover): same generator as ../int32_full/gen_data.c, but the inputs come
 * from fullrange.h fr_cover (no repeated value inside a set, both ends of the range in set 0, all sets together cover
 * the whole range when its size allows; env FR_SETS / FR_SET). Output folder: variants/int32_cover/set_<s>.
 */
/* int32 data for MachSuite fft/strided over the WHOLE overflow-free range, exactly uniform (owner 2026-10-24, same
 * method as gemm_ncubed/variants/int32_full).
 * Inputs: real, img (random in MachSuite generate.c) = values drawn from [-LIM, LIM]; real_twid, img_twid = cos / -sin,
 * the constants of the problem (generate.c computes them, not random), kept as the int32 variant has them: upstream
 * machsuite/input.data rounded to the nearest integer (variants/int32/gen_data.c), i.e. -1, 0 or 1.
 * Range: with fixed twiddles every value the kernel computes (each sum, difference, product and result of every
 * butterfly) is a linear function sum_k c_k x_k of the 2048 inputs with integer coefficients, so over the box
 * |x_k| <= LIM its largest magnitude is exactly LIM * sum_k |c_k| (reached at x_k = LIM * sign(c_k)). This program
 * tracks the coefficient vector of every intermediate through the same loops as fft.c, takes the largest
 * M = sum_k |c_k| over all of them and sets LIM = floor(INT32_MAX / M): no input of the range can overflow, and the
 * input x_k = (LIM+1) * sign(c_k) of the worst intermediate does (both checked below with an int64 copy of fft.c).
 * Draw: fullrange.h fr_draw (exactly uniform), MachSuite PRNG, seed 1, real and img interleaved as generate.c.
 * Outputs (this folder): input.data (real, img, real_twid, img_twid), check.data (real, img of variants/int32/fft.c),
 * ref.data (real, img of the UNCHANGED upstream machsuite/fft.c, TYPE double, on the same signal with the EXACT
 * twiddles of machsuite/input.data: the rounding of the twiddles is part of the int32 format's error), report.txt.
 * Build/run from benchmarks/fft_strided:
 *   gcc -O2 -c -Imachsuite -Dfft=fft_ref machsuite/fft.c -o /tmp/ref.o && \
 *   gcc -O2 -fsanitize=undefined -fno-sanitize-recover -Ivariants/int32 -Imachsuite -I../../flow/data \
 *       variants/int32_full/gen_data.c variants/int32/fft.c machsuite/support.c /tmp/ref.o -lm -o /tmp/gen && \
 *   /tmp/gen machsuite variants/int32_full
 */
#include <stdlib.h>
#include <string.h>
#include "fft.h"
#include "fullrange.h"

#define NIN (2 * FFT_SIZE)              /* inputs: real[0..1023] = x_0..x_1023, img[0..1023] = x_1024..x_2047 */

void fft_ref(double real[FFT_SIZE], double img[FFT_SIZE], double real_twid[FFT_SIZE/2], double img_twid[FFT_SIZE/2]);

static int64_t (*cr)[NIN], (*ci)[NIN];  /* coefficient vectors of real[i], img[i] */
static int64_t worst_vec[NIN], best_m = -1;

static void track(const int64_t *v) {   /* one intermediate: its L1 norm */
  int64_t m = 0;
  for (int k = 0; k < NIN; k++) m += llabs(v[k]);
  if (m > best_m) { best_m = m; memcpy(worst_vec, v, sizeof worst_vec); }
}

/* the loops of fft.c on coefficient vectors */
static void coeff_fft(const TYPE *rt, const TYPE *it) {
  static int64_t t[NIN], pa[NIN], pb[NIN], nr[NIN], ni[NIN];
  int even, odd, span, log = 0, root, k;
  for (span = FFT_SIZE >> 1; span; span >>= 1, log++)
    for (odd = span; odd < FFT_SIZE; odd++) {
      odd |= span;
      even = odd ^ span;
      for (k = 0; k < NIN; k++) { t[k] = cr[even][k] + cr[odd][k]; cr[odd][k] = cr[even][k] - cr[odd][k]; }
      memcpy(cr[even], t, sizeof t); track(cr[even]); track(cr[odd]);
      for (k = 0; k < NIN; k++) { t[k] = ci[even][k] + ci[odd][k]; ci[odd][k] = ci[even][k] - ci[odd][k]; }
      memcpy(ci[even], t, sizeof t); track(ci[even]); track(ci[odd]);
      root = (even << log) & (FFT_SIZE - 1);
      if (root) {
        for (k = 0; k < NIN; k++) { pa[k] = rt[root] * cr[odd][k]; pb[k] = it[root] * ci[odd][k]; nr[k] = pa[k] - pb[k]; }
        track(pa); track(pb); track(nr);
        for (k = 0; k < NIN; k++) { pa[k] = rt[root] * ci[odd][k]; pb[k] = it[root] * cr[odd][k]; ni[k] = pa[k] + pb[k]; }
        track(pa); track(pb); track(ni);
        memcpy(ci[odd], ni, sizeof ni); memcpy(cr[odd], nr, sizeof nr);
      }
    }
}

static int64_t upd(int64_t mx, int64_t v) { return llabs(v) > mx ? llabs(v) : mx; }

/* int64 copy of fft.c: the largest |intermediate| */
static int64_t shadow(int64_t *re, int64_t *im, const TYPE *rt, const TYPE *it) {
  int64_t mx = 0, temp;
  int even, odd, span, log = 0, root;
  for (span = FFT_SIZE >> 1; span; span >>= 1, log++)
    for (odd = span; odd < FFT_SIZE; odd++) {
      odd |= span;
      even = odd ^ span;
      temp = re[even] + re[odd]; re[odd] = re[even] - re[odd]; re[even] = temp;
      temp = im[even] + im[odd]; im[odd] = im[even] - im[odd]; im[even] = temp;
      mx = upd(mx, re[even]); mx = upd(mx, re[odd]); mx = upd(mx, im[even]); mx = upd(mx, im[odd]);
      root = (even << log) & (FFT_SIZE - 1);
      if (root) {
        int64_t a = rt[root] * re[odd], b = it[root] * im[odd], c = rt[root] * im[odd], d = it[root] * re[odd];
        temp = a - b; im[odd] = c + d; re[odd] = temp;
        mx = upd(mx, a); mx = upd(mx, b); mx = upd(mx, c); mx = upd(mx, d); mx = upd(mx, temp); mx = upd(mx, im[odd]);
      }
    }
  return mx;
}

int main(int argc, char **argv) {
  const char *up = argc > 1 ? argv[1] : "machsuite", *dir = argc > 2 ? argv[2] : ".";
  static struct bench_args_t a;
  static double drt[FFT_SIZE/2], dit[FFT_SIZE/2], dre[FFT_SIZE], dim[FFT_SIZE];
  static int64_t sre[FFT_SIZE], sim[FFT_SIZE], ore[FFT_SIZE], oim[FFT_SIZE];
  struct prng_rand_t st;
  int i, fd;

  char path[512];
  snprintf(path, sizeof path, "%s/input.data", up);
  fd = open(path, O_RDONLY); assert(fd > 0);
  char *p = readfile(fd); close(fd);
  parse_double_array(find_section_start(p, 3), drt, FFT_SIZE/2);
  parse_double_array(find_section_start(p, 4), dit, FFT_SIZE/2);
  free(p);
  for (i = 0; i < FFT_SIZE/2; i++) { a.real_twid[i] = (TYPE)nearbyint(drt[i]); a.img_twid[i] = (TYPE)nearbyint(dit[i]); }

  cr = calloc(FFT_SIZE, sizeof *cr); ci = calloc(FFT_SIZE, sizeof *ci); assert(cr && ci);
  for (i = 0; i < FFT_SIZE; i++) { cr[i][i] = 1; ci[i][FFT_SIZE + i] = 1; track(cr[i]); }
  coeff_fft(a.real_twid, a.img_twid);
  const int64_t M = best_m, LIM = INT32_MAX / M;

  for (i = 0; i < FFT_SIZE; i++) {
    sre[i] = (worst_vec[i] > 0) - (worst_vec[i] < 0); sim[i] = (worst_vec[FFT_SIZE + i] > 0) - (worst_vec[FFT_SIZE + i] < 0);
    ore[i] = sre[i] * (LIM + 1); oim[i] = sim[i] * (LIM + 1); sre[i] *= LIM; sim[i] *= LIM;
  }
  int64_t worst = shadow(sre, sim, a.real_twid, a.img_twid), worst1 = shadow(ore, oim, a.real_twid, a.img_twid);
  assert(worst == LIM * M && worst <= INT32_MAX && worst1 > INT32_MAX);

  prng_srand(1, &st);
  fr_cover cv; fr_cover_init(&cv, &st, -LIM, LIM, 2 * FFT_SIZE);
  for (i = 0; i < FFT_SIZE; i++) {
    a.real[i] = (TYPE)fr_cover_next(&cv);
    a.img[i] = (TYPE)fr_cover_next(&cv);
  }
  for (i = 0; i < FFT_SIZE; i++) { sre[i] = a.real[i]; sim[i] = a.img[i]; dre[i] = a.real[i]; dim[i] = a.img[i]; }

  fd = fr_wopen(dir, "input.data");
  write_section_header(fd); write_int32_t_array(fd, a.real, FFT_SIZE);
  write_section_header(fd); write_int32_t_array(fd, a.img, FFT_SIZE);
  write_section_header(fd); write_int32_t_array(fd, a.real_twid, FFT_SIZE/2);
  write_section_header(fd); write_int32_t_array(fd, a.img_twid, FFT_SIZE/2);
  close(fd);

  int64_t seen = shadow(sre, sim, a.real_twid, a.img_twid);
  fft(a.real, a.img, a.real_twid, a.img_twid);
  fft_ref(dre, dim, drt, dit);

  struct fr_err e = {0}, eb = {0};
  for (i = 0; i < FFT_SIZE; i++) {
    assert(sre[i] == a.real[i] && sim[i] == a.img[i]);   /* int32 kernel == int64 copy: no overflow */
    fr_err_add(&e, a.real[i], dre[i]); fr_err_add(&e, a.img[i], dim[i]);
    fr_err_add(&eb, hypot(a.real[i] - dre[i], a.img[i] - dim[i]) + hypot(dre[i], dim[i]), hypot(dre[i], dim[i]));
  }

  fd = fr_wopen(dir, "check.data");
  write_section_header(fd); write_int32_t_array(fd, a.real, FFT_SIZE);
  write_section_header(fd); write_int32_t_array(fd, a.img, FFT_SIZE);
  close(fd);
  fd = fr_wopen(dir, "ref.data");
  fr_write_ref(fd, dre, FFT_SIZE); fr_write_ref(fd, dim, FFT_SIZE);
  close(fd);

  FILE *f = fr_fopen(dir, "report.txt");
  fprintf(f, "fft/strided int32 full-range data (variants/int32_cover/gen_data.c, coverage sets)\n"
             "inputs                       real, img: values drawn from [%lld, %lld], exactly uniform (MachSuite PRNG, "
             "seed 1); twiddles = upstream rounded to integers (-1, 0, 1), kept\n"
             "range limit                  largest sum |c_k| over every intermediate M = %lld, LIM = floor(INT32_MAX / M); "
             "worst input at LIM: %lld <= %d, at LIM+1: %lld > INT32_MAX\n"
             "rejected raw draws           %llu\n"
             "largest |intermediate| seen  %lld\n"
             "check.data                   int32 kernel output == int64 copy of the kernel (no overflow)\n"
             "ref.data                     upstream double fft.c, same signal, exact twiddles\n",
          (long long)-LIM, (long long)LIM, (long long)M, (long long)worst, INT32_MAX, (long long)worst1,
          (unsigned long long)fr_rejected, (long long)seen);
  fr_cover_report(f, "coverage real, img", &cv);
  fr_err_print(f, "int32 vs ref.data (components)", &e);
  fr_err_print(f, "int32 vs ref.data (complex/bin)", &eb);   /* abs err = |X_int - X_ref| per bin */
  fclose(f);
  return 0;
}
