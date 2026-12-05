/* Fixed-point (Q) data for MachSuite md/knn over the WHOLE input range of MachSuite generate.c (study int_fix, owner
 * 2026-11-29 08:14, report 15.87). Kernel: variants/q/md.c (unchanged; positions Q18, forces Q26, int64 inside;
 * bounds in variants/q/md.h). variants/q/input.data = upstream's 256 positions rounded to Q18; this folder instead
 * draws new positions on the Q18 grid, so the reference (upstream double kernel) sees exactly the same values.
 * Inputs: nAtoms = 256 atoms, x, y, z every Q18 value of [0, domainEdge = 20] (generate.c: "domainEdge*(prng/
 * PRNG_RAND_MAX)", box closed at 20), exactly uniform (fullrange.h fr_draw), MachSuite PRNG seed 1, x, y, z per atom as
 * generate.c; an atom closer than 1.049 (van der Waals distance) to an earlier one is drawn again; NL = the 16 nearest
 * atoms by squared distance, self excluded, ties by the lower index (as variants/int32_full).
 * Outputs (this folder): input.data (x, y, z, NL), check.data (force x, y, z of variants/q/md.c, Q26), ref.data (forces
 * of the UNCHANGED upstream machsuite/md.c, TYPE double, on positions / 2^18 and the same NL), report.txt.
 * Checks: the q kernel equals an __int128 copy of it (no int64 overflow, every force fits int32); bound case = every
 * atom with 16 neighbours at exactly 1.05 on one side (largest one-sided force the generator rules allow, md.h).
 * Build/run from benchmarks/md_knn:
 *   gcc -O2 -c -Imachsuite -Dmd_kernel=md_kernel_ref machsuite/md.c -o /tmp/ref.o && \
 *   gcc -O2 -fsanitize=undefined -fno-sanitize-recover -Ivariants/q -Imachsuite -I../../flow/data \
 *       variants/q_full/gen_data.c variants/q/md.c machsuite/support.c /tmp/ref.o -lm -o /tmp/gen && /tmp/gen variants/q_full
 */
#include <stdlib.h>
#include "md.h"
#include "fullrange.h"

#define ONE ((int64_t)1 << POS_Q)
#define PMAX ((int64_t)20 * ONE)
typedef __int128 i128;

void md_kernel_ref(double fx[nAtoms], double fy[nAtoms], double fz[nAtoms], double px[nAtoms], double py[nAtoms],
                   double pz[nAtoms], int32_t NL[nAtoms*maxNeighbors]);
static i128 mx;
static void upd(i128 v) { if (v < 0) v = -v; if (v > mx) mx = v; }

/* __int128 copy of variants/q/md.c (same steps, same shifts); numerator 2^62 not counted in mx (constant, < 2^63) */
static void shadow(int64_t *const p[3], const int32_t *NL, i128 *const f[3]) {
  for (int i = 0; i < nAtoms; i++) {
    i128 fs[3] = {0, 0, 0};
    for (int j = 0; j < maxNeighbors; j++) {
      int jx = NL[i * maxNeighbors + j];
      i128 d[3], den = 0;
      for (int k = 0; k < 3; k++) { d[k] = p[k][i] - p[k][jx]; den += d[k] * d[k]; upd(d[k] * d[k]); }
      upd(den);
      if (den == 0) continue;
      i128 r2inv = ((i128)1 << (FRC_Q + 2 * POS_Q)) / den; upd(r2inv * r2inv);
      i128 r6inv = (((r2inv * r2inv) >> FRC_Q) * r2inv) >> FRC_Q; upd(((r2inv * r2inv) >> FRC_Q) * r2inv);
      i128 t = (lj1 * r6inv) >> FRC_Q; upd(lj1 * r6inv);
      i128 pot = (r6inv * (t - lj2)) >> FRC_Q; upd(r6inv * (t - lj2));
      i128 force = (r2inv * pot) >> FRC_Q; upd(r2inv * pot);
      for (int k = 0; k < 3; k++) { upd(d[k] * force); fs[k] += (d[k] * force) >> POS_Q; upd(fs[k]); }
    }
    for (int k = 0; k < 3; k++) { assert(fs[k] >= INT32_MIN && fs[k] <= INT32_MAX); f[k][i] = fs[k]; }
  }
}
static i128 gsq(int64_t *const p[3], int a, int b) {
  i128 s = 0;
  for (int k = 0; k < 3; k++) s += (i128)(p[k][a] - p[k][b]) * (p[k][a] - p[k][b]);
  return s;
}
static int too_close(int64_t *const p[3], int a, int b) {   /* generate.c: dist_sq < 1.049^2 = 1.100401 */
  return gsq(p, a, b) * 1000000 < (i128)1100401 << (2 * POS_Q);
}
struct nb { int index; i128 d; };
static int nb_cmp(const void *l, const void *r) {
  const struct nb *a = l, *b = r;
  if (a->d != b->d) return a->d < b->d ? -1 : 1;
  return a->index - b->index;
}

int main(int argc, char **argv) {
  const char *dir = argc > 1 ? argv[1] : ".";
  static struct bench_args_t a;
  static int64_t px[nAtoms], py[nAtoms], pz[nAtoms];
  static i128 gx[nAtoms], gy[nAtoms], gz[nAtoms];
  int64_t *p[3] = {px, py, pz}; i128 *g[3] = {gx, gy, gz};
  static double dp[3][nAtoms], df[3][nAtoms];
  TYPE *pos[3] = {a.position_x, a.position_y, a.position_z}, *frc[3] = {a.force_x, a.force_y, a.force_z};
  static struct nb list[nAtoms];
  struct prng_rand_t st;
  int i, j, k, fd, rejected_atoms = 0;

  /* bound case: atom 0 at x = 5, its 16 neighbours all at x = 5 + 1.05 (same point: the kernel only needs NL; the
   * generator could not place them so, so this is an upper bound): every intermediate and the force at their largest */
  for (i = 0; i < nAtoms; i++) { px[i] = 5 * ONE + (i ? ONE * 105 / 100 : 0); py[i] = pz[i] = 5 * ONE;
    for (j = 0; j < maxNeighbors; j++) a.NL[i * maxNeighbors + j] = i ? 0 : 1 + j; }
  mx = 0; shadow(p, a.NL, g);
  i128 bound_mx = mx; double bound_f = (double)gx[0] / ((int64_t)1 << FRC_Q);

  prng_srand(1, &st);
  i = 0;
  while (i < nAtoms) {
    for (k = 0; k < 3; k++) p[k][i] = fr_draw(&st, 0, PMAX);
    int reject = 0;
    for (j = 0; j < i; j++) if (too_close(p, i, j)) { reject = 1; break; }
    if (reject) rejected_atoms++; else i++;
  }
  for (i = 0; i < nAtoms; i++) {
    for (j = 0; j < nAtoms; j++) { list[j].index = j; list[j].d = i == j ? ((i128)1 << 120) : gsq(p, i, j); }
    qsort(list, nAtoms, sizeof list[0], nb_cmp);
    for (j = 0; j < maxNeighbors; j++) a.NL[i * maxNeighbors + j] = list[j].index;
  }
  for (k = 0; k < 3; k++) for (i = 0; i < nAtoms; i++) { pos[k][i] = (TYPE)p[k][i]; dp[k][i] = (double)p[k][i] / ONE; }

  fd = fr_wopen(dir, "input.data");
  for (k = 0; k < 3; k++) { write_section_header(fd); write_int32_t_array(fd, pos[k], nAtoms); }
  write_section_header(fd); write_int32_t_array(fd, a.NL, nAtoms * maxNeighbors);
  close(fd);

  mx = 0; shadow(p, a.NL, g);
  md_kernel(a.force_x, a.force_y, a.force_z, a.position_x, a.position_y, a.position_z, a.NL);
  md_kernel_ref(df[0], df[1], df[2], dp[0], dp[1], dp[2], a.NL);

  struct fr_err e = {0};
  int nonzero = 0, nref = 0;
  for (k = 0; k < 3; k++) for (i = 0; i < nAtoms; i++) {
    assert(g[k][i] == frc[k][i]);
    fr_err_add(&e, (double)frc[k][i] / ((int64_t)1 << FRC_Q), df[k][i]);
    nonzero += frc[k][i] != 0; nref += df[k][i] != 0;
  }
  fd = fr_wopen(dir, "check.data");
  for (k = 0; k < 3; k++) { write_section_header(fd); write_int32_t_array(fd, frc[k], nAtoms); }
  close(fd);
  fd = fr_wopen(dir, "ref.data");
  for (k = 0; k < 3; k++) fr_write_ref(fd, df[k], nAtoms);
  close(fd);

  FILE *f = fr_fopen(dir, "report.txt");
  fprintf(f, "md/knn fixed-point data (variants/q_full/gen_data.c, kernel variants/q/md.c)\n"
             "formats                      positions Q%d, forces and intermediates Q%d (int64), force output int32\n"
             "inputs                       x, y, z every Q%d value of [0, 20] (0 .. %lld), exactly uniform, MachSuite PRNG "
             "seed 1, generate.c rules (distance >= 1.049); NL = 16 nearest\n"
             "rejected raw draws           %llu; rejected atoms (closer than 1.049) %d\n"
             "largest |intermediate|       data %.4g (2^%.2f), bound case %.4g (2^%.2f); int64 limit 2^63; "
             "numerator 2^62\n"
             "bound case force             %.4f (int32 limit at Q%d: %.0f)\n"
             "check.data                   q kernel == __int128 copy (no overflow), every force fits int32; nonzero %d of "
             "%d (ref nonzero %d)\n"
             "one LSB of force             %.3e\n",
          POS_Q, FRC_Q, POS_Q, (long long)PMAX, (unsigned long long)fr_rejected, rejected_atoms, (double)mx,
          log2((double)mx), (double)bound_mx, log2((double)bound_mx), bound_f, FRC_Q, ldexp(1.0, 31 - FRC_Q), nonzero,
          3 * nAtoms, nref, ldexp(1.0, -FRC_Q));
  fr_err_print(f, "q (as double) vs ref.data", &e);
  fprintf(f, "upstream check EPSILON 1e-6 absolute: %s\n", e.max_abs <= 1e-6 ? "within" : "NOT within");
  fclose(f);
  return 0;
}
