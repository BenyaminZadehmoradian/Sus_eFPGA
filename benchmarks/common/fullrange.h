/* Shared helpers of the full-range int32 data generators (benchmarks/<b>/variants/int32_full/gen_data.c,
 * owner 2026-10-24: "every input value of the whole overflow-free range, positive and negative, exactly uniform, so
 * the error of a number-format change can be computed").
 *
 * fr_draw(): exactly uniform integer in [lo, hi] from the MachSuite PRNG (support.h prng_rand, the generator of every
 * MachSuite generate.c). K = hi - lo + 1 values, Q = floor(2^64 / K); a raw 64-bit draw u >= K*Q is rejected and drawn
 * again, else the value is lo + u / Q. Each of the K values then has exactly Q raw draws (exact uniformity); the
 * quotient uses the high bits of u, like the scaling of MachSuite generate.c, not the low bits.
 * fr_write_ref(): the reference output as text doubles with 17 significant digits (round-trip exact), one per line,
 * MachSuite section format; write_double_array of support.c prints "%.16f", which drops every digit of a value
 * below 1e-16 (md/knn forces at full range are far smaller).
 */
#ifndef FULLRANGE_H
#define FULLRANGE_H
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <math.h>
#include <fcntl.h>
#include <unistd.h>
#include <assert.h>
#include <sys/stat.h>
#include "support.h"

static uint64_t fr_rejected = 0;

static int64_t fr_draw(struct prng_rand_t *st, int64_t lo, int64_t hi) {
  const uint64_t k = (uint64_t)(hi - lo) + 1;
  const uint64_t q = UINT64_MAX / k + ((UINT64_MAX % k) == k - 1);   /* floor(2^64 / k) */
  for (;;) {
    uint64_t u = prng_rand(st);
    if (u / q < k) return lo + (int64_t)(u / q);                      /* u < k*q */
    fr_rejected++;
  }
}

static int fr_wopen(const char *dir, const char *name) {
  char path[512];
  snprintf(path, sizeof path, "%s/%s", dir, name);
  int fd = open(path, O_WRONLY | O_CREAT | O_TRUNC, S_IRUSR | S_IWUSR | S_IRGRP | S_IROTH);
  assert(fd > 0);
  return fd;
}

static FILE *fr_fopen(const char *dir, const char *name) {
  char path[512];
  snprintf(path, sizeof path, "%s/%s", dir, name);
  FILE *f = fopen(path, "w");
  assert(f);
  return f;
}

static void fr_write_ref(int fd, const double *a, int n) {
  write_section_header(fd);
  for (int i = 0; i < n; i++) dprintf(fd, "%.17g\n", a[i]);
}

/* error of an output (already converted to real numbers) against the reference */
struct fr_err { int n, mismatches; double max_abs, max_ref, se, sr; };

static void fr_err_add(struct fr_err *e, double out, double ref) {
  double d = fabs(out - ref);
  e->n++;
  if (out != ref) e->mismatches++;
  if (d > e->max_abs) e->max_abs = d;
  if (fabs(ref) > e->max_ref) e->max_ref = fabs(ref);
  e->se += d * d; e->sr += ref * ref;
}

static void fr_err_print(FILE *f, const char *what, const struct fr_err *e) {
  fprintf(f, "%-28s n %d, not equal %d, max abs err %.3e, max |ref| %.6g, err/max|ref| %.3e, rel L2 %.3e\n",
          what, e->n, e->mismatches, e->max_abs, e->max_ref, e->max_ref > 0 ? e->max_abs / e->max_ref : 0.0,
          e->sr > 0 ? sqrt(e->se / e->sr) : 0.0);
}

/* Coverage sampler (owner 2026-11-08 "as much of the whole input range as possible", generators of variants/int32_cover/).
 * One range [lo, hi] (K values) feeds n slots per data set (all the arrays of a benchmark that share the range, in the
 * generator's draw order); S data sets (env FR_SETS, default 1), this one is set s (env FR_SET, 0 = the main set).
 *  - n * S >= K: a random permutation P of all K values is laid out cyclically over the n * S slots (slot t gets
 *    P[t mod K]) and set s takes slots [s n, (s + 1) n). Every value of the range is in at least one set; inside one set
 *    the values are distinct when n <= K (a window of n <= K on the cycle), else every value occurs floor(n/K) or
 *    ceil(n/K) times. lo and hi are put at P[0] and P[1], so set 0 holds both ends of the range.
 *  - n * S < K (only S = 1 allowed): stratified sample: the range is cut into n strata of (almost) equal width, one
 *    exactly uniform value is drawn in each, the first stratum gives lo and the last gives hi. All values distinct.
 * Then the n values are shuffled (Fisher-Yates) so their position in the arrays is random. Random source: fr_draw on
 * the MachSuite PRNG (seed 1 at the call site). fr_cover_next() hands out the values in order. */
typedef struct { int64_t lo, hi; uint64_t K; int n, S, s, pos, mode; int64_t *v; } fr_cover;

static int fr_env_int(const char *name, int dflt) { const char *e = getenv(name); return e && *e ? atoi(e) : dflt; }

static void fr_cover_init(fr_cover *c, struct prng_rand_t *st, int64_t lo, int64_t hi, int n) {
  c->lo = lo; c->hi = hi; c->K = (uint64_t)(hi - lo) + 1; c->n = n; c->pos = 0;
  c->S = fr_env_int("FR_SETS", 1); c->s = fr_env_int("FR_SET", 0);
  assert(c->S >= 1 && c->s >= 0 && c->s < c->S && n >= 2 && c->K >= 2);
  c->v = malloc(sizeof(int64_t) * (size_t)n); assert(c->v);
  if ((uint64_t)n * (uint64_t)c->S >= c->K) {
    c->mode = 1;
    int64_t *P = malloc(sizeof(int64_t) * c->K); assert(P);
    for (uint64_t i = 0; i < c->K; i++) P[i] = lo + (int64_t)i;
    for (uint64_t i = c->K - 1; i > 0; i--) { uint64_t j = (uint64_t)fr_draw(st, 0, (int64_t)i); int64_t t = P[i]; P[i] = P[j]; P[j] = t; }
    for (uint64_t i = 0; i < c->K; i++) if (P[i] == lo) { P[i] = P[0]; P[0] = lo; break; }
    for (uint64_t i = 1; i < c->K; i++) if (P[i] == hi) { P[i] = P[1]; P[1] = hi; break; }
    for (int i = 0; i < n; i++) c->v[i] = P[((uint64_t)c->s * (uint64_t)n + (uint64_t)i) % c->K];
    free(P);
  } else {
    assert(c->S == 1);   /* the range cannot be covered: one data set, spread as evenly as possible */
    c->mode = 2;
    for (int i = 0; i < n; i++) {
      int64_t a = lo + (int64_t)((c->K * (uint64_t)i) / (uint64_t)n), b = lo + (int64_t)((c->K * (uint64_t)(i + 1)) / (uint64_t)n) - 1;
      c->v[i] = i == 0 ? lo : i == n - 1 ? hi : fr_draw(st, a, b);
    }
  }
  for (int i = n - 1; i > 0; i--) { int j = (int)fr_draw(st, 0, i); int64_t t = c->v[i]; c->v[i] = c->v[j]; c->v[j] = t; }
}

static int64_t fr_cover_next(fr_cover *c) { assert(c->pos < c->n); return c->v[c->pos++]; }

/* report line: what this set holds of the range */
static void fr_cover_report(FILE *f, const char *what, const fr_cover *c) {
  int64_t *u = malloc(sizeof(int64_t) * (size_t)c->n); assert(u);
  for (int i = 0; i < c->n; i++) u[i] = c->v[i];
  for (int i = 1; i < c->n; i++) { int64_t x = u[i]; int j = i - 1; while (j >= 0 && u[j] > x) { u[j + 1] = u[j]; j--; } u[j + 1] = x; }
  int d = 1, has_lo = u[0] == c->lo, has_hi = u[c->n - 1] == c->hi;
  for (int i = 1; i < c->n; i++) d += u[i] != u[i - 1];
  fprintf(f, "%-28s range [%lld, %lld] (%llu values), set %d of %d (%s): %d slots, %d distinct = %.4f %% of the range, "
             "lo %s, hi %s; all %d sets together cover %s of the range\n",
          what, (long long)c->lo, (long long)c->hi, (unsigned long long)c->K, c->s, c->S,
          c->mode == 1 ? "cyclic permutation" : "stratified", c->n, d, 100.0 * d / (double)c->K,
          has_lo ? "in" : "NOT in", has_hi ? "in" : "NOT in", c->S,
          (uint64_t)c->n * (uint64_t)c->S >= c->K ? "100 %" : "only this set");
  free(u);
}

#endif
