/* COVERAGE version (owner 2026-11-08, study data_cover): same generator as ../int32_full/gen_data.c, but the inputs come
 * from fullrange.h fr_cover (no repeated value inside a set, both ends of the range in set 0, all sets together cover
 * the whole range when its size allows; env FR_SETS / FR_SET). Output folder: variants/int32_cover/set_<s>.
 */
/* int32 data for MachSuite md/knn over the WHOLE overflow-free range, exactly uniform (owner 2026-10-24, same method as
 * gemm_ncubed/variants/int32_full).
 * Inputs: positions x, y, z (random in MachSuite generate.c) = values drawn from [-LIM, LIM]; lj1, lj2 are constants of
 * the problem (md.h), kept. The int32 operations of md.c (variants/int32): del = i - j (<= 2 LIM), r2 = delx^2 +
 * dely^2 + delz^2 (<= 12 LIM^2); r2inv = 1 / r2 (integer division, owner 2026-11-07) is 0 for r2 >= 2 and 1 for
 * r2 = 1, r6inv = r2inv^3 <= 1, potential = r6inv * (lj1 r6inv - lj2) with lj1 = 1, lj2 = 2, force = r2inv potential,
 * fx += del * force. The largest intermediate is r2 <= 12 LIM^2.
 * LIM = 13377 = the largest x with 12 x^2 <= INT32_MAX (12 * 13377^2 = 2147329548): two atoms at opposite corners
 * (+LIM, +LIM, +LIM) and (-LIM, -LIM, -LIM) that are neighbours reach it, at LIM + 1 they reach 2147650608 > INT32_MAX
 * (checked below with int64, any neighbour list).
 * Atoms: as generate.c, a new atom closer than the van der Waals distance 1.049 to an earlier one is rejected and drawn
 * again (for integers: squared distance <= 1); the neighbour list is computed as in generate.c (16 nearest by squared
 * distance, self excluded), ties broken by the lower index (generate.c's comparator returns 0 on a tie and qsort does
 * not fix the order of equal elements).
 * Draw: fullrange.h fr_draw (exactly uniform per coordinate), MachSuite PRNG, seed 1, x, y, z per atom as generate.c.
 * Outputs (this folder): input.data (x, y, z, NL), check.data (force x, y, z of variants/int32/md.c), ref.data (forces
 * of the UNCHANGED upstream machsuite/md.c, TYPE double, on the same positions and neighbour list), report.txt.
 * Build/run from benchmarks/md_knn:
 *   gcc -O2 -c -Imachsuite -Dmd_kernel=md_kernel_ref machsuite/md.c -o /tmp/ref.o && \
 *   gcc -O2 -fsanitize=undefined -fno-sanitize-recover -Ivariants/int32 -Imachsuite -I../../flow/data \
 *       variants/int32_full/gen_data.c variants/int32/md.c machsuite/support.c /tmp/ref.o -lm -o /tmp/gen && \
 *   /tmp/gen variants/int32_full
 */
#include <stdlib.h>
#include "md.h"
#include "fullrange.h"

#define LIM 13377

void md_kernel_ref(double fx[nAtoms], double fy[nAtoms], double fz[nAtoms], double px[nAtoms], double py[nAtoms],
                   double pz[nAtoms], int32_t NL[nAtoms*maxNeighbors]);

static int64_t upd(int64_t mx, int64_t v) { return llabs(v) > mx ? llabs(v) : mx; }

/* int64 copy of variants/int32/md.c (same steps, same truncations to int): forces and the largest |intermediate| */
static int64_t shadow(int64_t *const p[3], const int32_t *NL, int64_t *const f[3]) {
  int64_t mx = 0;
  for (int i = 0; i < nAtoms; i++) {
    int64_t fs[3] = {0, 0, 0};
    for (int j = 0; j < maxNeighbors; j++) {
      int jx = NL[i * maxNeighbors + j];
      int64_t d[3], r2 = 0;
      for (int k = 0; k < 3; k++) { d[k] = p[k][i] - p[k][jx]; mx = upd(mx, d[k]); }
      for (int k = 0; k < 3; k++) { r2 += d[k] * d[k]; mx = upd(mx, d[k] * d[k]); mx = upd(mx, r2); }
      if (r2 == 0) continue;
      int64_t r2inv = 1 / r2;
      int64_t r6inv = r2inv * r2inv * r2inv;
      int64_t potential = r6inv * (lj1 * r6inv - lj2);
      int64_t force = r2inv * potential;
      mx = upd(mx, r6inv); mx = upd(mx, potential); mx = upd(mx, force);
      for (int k = 0; k < 3; k++) { fs[k] += d[k] * force; mx = upd(mx, d[k] * force); mx = upd(mx, fs[k]); }
    }
    for (int k = 0; k < 3; k++) f[k][i] = fs[k];
  }
  return mx;
}

static int64_t gsq(int64_t *const p[3], int a, int b) {
  int64_t s = 0;
  for (int k = 0; k < 3; k++) s += (p[k][a] - p[k][b]) * (p[k][a] - p[k][b]);
  return s;
}

struct nb { int index; int64_t d; };
static int nb_cmp(const void *l, const void *r) {
  const struct nb *a = l, *b = r;
  if (a->d != b->d) return a->d < b->d ? -1 : 1;
  return a->index - b->index;
}

int main(int argc, char **argv) {
  const char *dir = argc > 1 ? argv[1] : ".";
  static struct bench_args_t a;
  static int64_t px[nAtoms], py[nAtoms], pz[nAtoms], gx[nAtoms], gy[nAtoms], gz[nAtoms];
  int64_t *p[3] = {px, py, pz}, *g[3] = {gx, gy, gz};
  static double dp[3][nAtoms], df[3][nAtoms];
  TYPE *pos[3] = {a.position_x, a.position_y, a.position_z}, *frc[3] = {a.force_x, a.force_y, a.force_z};
  static struct nb list[nAtoms];
  struct prng_rand_t st;
  int i, j, k, fd, rejected_atoms = 0;

  /* bound: even atoms at (+LIM,+LIM,+LIM), odd atoms at (-LIM,-LIM,-LIM), every neighbour of opposite parity */
  for (i = 0; i < nAtoms; i++) {
    for (k = 0; k < 3; k++) p[k][i] = (i % 2 ? -1 : 1) * (int64_t)LIM;
    for (j = 0; j < maxNeighbors; j++) a.NL[i * maxNeighbors + j] = (i + 1 + 2 * j) % nAtoms;
  }
  int64_t worst = shadow(p, a.NL, g);
  for (i = 0; i < nAtoms; i++) for (k = 0; k < 3; k++) p[k][i] = (i % 2 ? -1 : 1) * (int64_t)(LIM + 1);
  int64_t worst1 = shadow(p, a.NL, g);
  assert(worst <= INT32_MAX && worst1 > INT32_MAX);

  prng_srand(1, &st);
  i = 0;
  fr_cover cv; fr_cover_init(&cv, &st, -LIM, LIM, 3 * nAtoms);
  while (i < nAtoms) {
    for (k = 0; k < 3; k++) p[k][i] = fr_cover_next(&cv);
    int reject = 0;
    for (j = 0; j < i; j++) if (gsq(p, i, j) <= 1) { reject = 1; break; }   /* 1.049^2 = 1.100401 */
    if (reject) {   /* coverage: no new values; put this atom's 3 values back, swapped with 3 random later ones */
      rejected_atoms++; cv.pos -= 3;
      assert(cv.pos + 3 < cv.n);
      for (k = 0; k < 3; k++) {
        int r = (int)fr_draw(&st, cv.pos + 3, cv.n - 1); int64_t t = cv.v[cv.pos + k]; cv.v[cv.pos + k] = cv.v[r]; cv.v[r] = t;
      }
    } else i++;
  }
  for (i = 0; i < nAtoms; i++) {
    for (j = 0; j < nAtoms; j++) { list[j].index = j; list[j].d = i == j ? INT64_MAX : gsq(p, i, j); }
    qsort(list, nAtoms, sizeof list[0], nb_cmp);
    for (j = 0; j < maxNeighbors; j++) a.NL[i * maxNeighbors + j] = list[j].index;
  }
  for (k = 0; k < 3; k++) for (i = 0; i < nAtoms; i++) { pos[k][i] = (TYPE)p[k][i]; dp[k][i] = (double)p[k][i]; }

  fd = fr_wopen(dir, "input.data");
  for (k = 0; k < 3; k++) { write_section_header(fd); write_int32_t_array(fd, pos[k], nAtoms); }
  write_section_header(fd); write_int32_t_array(fd, a.NL, nAtoms * maxNeighbors);
  close(fd);

  int64_t seen = shadow(p, a.NL, g);
  md_kernel(a.force_x, a.force_y, a.force_z, a.position_x, a.position_y, a.position_z, a.NL);
  md_kernel_ref(df[0], df[1], df[2], dp[0], dp[1], dp[2], a.NL);

  struct fr_err e = {0};
  int64_t dmin = INT64_MAX;
  for (i = 0; i < nAtoms; i++)
    for (j = 0; j < maxNeighbors; j++) { int64_t d = gsq(p, i, a.NL[i * maxNeighbors + j]); if (d < dmin) dmin = d; }
  for (k = 0; k < 3; k++)
    for (i = 0; i < nAtoms; i++) {
      assert(g[k][i] == frc[k][i]);                /* int32 kernel == int64 copy: no overflow */
      fr_err_add(&e, frc[k][i], df[k][i]);
    }

  fd = fr_wopen(dir, "check.data");
  for (k = 0; k < 3; k++) { write_section_header(fd); write_int32_t_array(fd, frc[k], nAtoms); }
  close(fd);
  fd = fr_wopen(dir, "ref.data");
  for (k = 0; k < 3; k++) fr_write_ref(fd, df[k], nAtoms);
  close(fd);

  FILE *f = fr_fopen(dir, "report.txt");
  fprintf(f, "md/knn int32 full-range data (variants/int32_cover/gen_data.c, coverage sets)\n"
             "inputs                       x, y, z: values drawn from [%d, %d], exactly uniform per coordinate (MachSuite "
             "PRNG, seed 1); NL = 16 nearest (generate.c rule)\n"
             "range limit                  12 * LIM^2 <= INT32_MAX; opposite corners: max |intermediate| %lld <= %d, "
             "at LIM+1: %lld > INT32_MAX\n"
             "rejected raw draws           %llu; rejected atoms (closer than 1.049 to an earlier one) %d\n"
             "largest |intermediate| seen  %lld; smallest neighbour squared distance %lld\n"
             "check.data                   int32 kernel output == int64 copy of the kernel (no overflow); every int32 "
             "force is 0 (r2inv = 1/r2 = 0 for r2 >= 2)\n",
          -LIM, LIM, (long long)worst, INT32_MAX, (long long)worst1, (unsigned long long)fr_rejected, rejected_atoms,
          (long long)seen, (long long)dmin);
  fr_cover_report(f, "coverage x, y, z", &cv);
  fr_err_print(f, "int32 vs ref.data (double)", &e);
  fclose(f);
  return 0;
}
