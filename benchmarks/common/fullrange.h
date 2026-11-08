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

#endif
