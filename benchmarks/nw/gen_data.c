/* Integer data for MachSuite nw/nw over the WHOLE input range (owner 2026-11-09 19:29: "make them int like the
 * benchmarks we already tested"; same method as the other benchmarks' variants/int32_full, flow/data/fullrange.h).
 * The kernel is a char algorithm: SEQA[128], SEQB[128] are chars compared only for equality (match +1, mismatch -1,
 * gap -1, int scores bounded by |score| <= ALEN + BLEN = 256: no overflow for any input). The "whole input range" of a
 * sequence is its alphabet: MachSuite generate.c writes two fixed DNA strings over {a, c, g, t} (no PRNG there); the
 * output alphabet adds '-' (gap) and '_' (padding), so an input may not use those. Each character here is drawn from
 * {a, c, g, t}, exactly uniform (fr_draw), MachSuite PRNG, seed 1, in the order of generate.c: SEQA, then SEQB.
 * The folder keeps the project's name of the integer format (int32_full, bench.conf FMT=int32); the data are chars.
 * Outputs (this folder): input.data (SEQA, SEQB; same section layout as local_support.c data_to_input), check.data
 * (alignedA, alignedB of the UNCHANGED machsuite/nw.c; layout of data_to_output), ref.data (alignedA, alignedB of an
 * independent textbook Needleman-Wunsch below: full score matrix with explicit boundary pointers, same scores and the
 * same tie order as the MachSuite definition: left, then up, then diagonal), check_u8.data (check.data as uint8
 * numbers, for the AXI output checks of the flow: bench.conf GOLDEN), report.txt.
 * Also checked: the unchanged kernel reproduces machsuite/check.data for machsuite/input.data.
 * Build/run from benchmarks/nw:
 *   gcc -O2 -fsanitize=undefined -fno-sanitize-recover -Imachsuite -I../../flow/data \
 *       variants/int32_full/gen_data.c machsuite/nw.c machsuite/support.c -o /tmp/gen && /tmp/gen variants/int32_full
 */
#include <string.h>
#include "nw.h"
#include "fullrange.h"

#define N_OUT (ALEN + BLEN)
static const char ALPHA[4] = {'a', 'c', 'g', 't'};

static struct bench_args_t a;                 /* zeroed like local_support.c input_to_data (memset) */

/* independent reference: textbook global alignment with explicit boundary conditions */
static int ref_nw(const char *A, const char *B, char *outA, char *outB, int *score, int *steps, int *hits_row0) {
  static int S[BLEN + 1][ALEN + 1];
  static char P[BLEN + 1][ALEN + 1];          /* 'L' left (gap in B), 'U' up (gap in A), 'D' diagonal */
  for (int i = 0; i <= ALEN; i++) { S[0][i] = -i; P[0][i] = 'L'; }
  for (int j = 0; j <= BLEN; j++) { S[j][0] = -j; P[j][0] = 'U'; }
  for (int j = 1; j <= BLEN; j++)
    for (int i = 1; i <= ALEN; i++) {
      int d = S[j - 1][i - 1] + (A[i - 1] == B[j - 1] ? 1 : -1), u = S[j - 1][i] - 1, l = S[j][i - 1] - 1;
      int m = d > u ? d : u; m = m > l ? m : l;
      S[j][i] = m;
      P[j][i] = m == l ? 'L' : m == u ? 'U' : 'D';
    }
  *score = S[BLEN][ALEN];
  int i = ALEN, j = BLEN, k = 0;
  *hits_row0 = 0;
  while (i > 0 || j > 0) {
    if (j == 0 && i > 0) *hits_row0 = 1;      /* the kernel never writes ptr row 0: it would go wrong here */
    char c = P[j][i];
    if (c == 'D') { outA[k] = A[i - 1]; outB[k] = B[j - 1]; i--; j--; }
    else if (c == 'L') { outA[k] = A[i - 1]; outB[k] = '-'; i--; }
    else { outA[k] = '-'; outB[k] = B[j - 1]; j--; }
    k++;
  }
  *steps = k;
  for (int t = k; t < N_OUT; t++) outA[t] = outB[t] = '_';
  return 0;
}

static void write_pair(const char *dir, const char *name, char *x, char *y) {
  int fd = fr_wopen(dir, name);
  write_section_header(fd); write_string(fd, x, N_OUT);
  write_section_header(fd); write_string(fd, y, N_OUT);
  write_section_header(fd);
  close(fd);
}

int main(int argc, char **argv) {
  const char *dir = argc > 1 ? argv[1] : ".";
  struct prng_rand_t st;
  int i, fd, up = -1;

  /* 1) upstream data: the unchanged kernel must give machsuite/check.data */
  fd = open("machsuite/input.data", O_RDONLY);
  if (fd >= 0) {
    char *p = readfile(fd); close(fd);
    memset(&a, 0, sizeof a);
    parse_string(find_section_start(p, 1), a.seqA, ALEN); parse_string(find_section_start(p, 2), a.seqB, BLEN);
    free(p);
    needwun(a.seqA, a.seqB, a.alignedA, a.alignedB, a.M, a.ptr);
    static char rA[N_OUT], rB[N_OUT];
    fd = open("machsuite/check.data", O_RDONLY); assert(fd >= 0);
    p = readfile(fd); close(fd);
    parse_string(find_section_start(p, 1), rA, N_OUT); parse_string(find_section_start(p, 2), rB, N_OUT);
    free(p);
    up = !memcmp(rA, a.alignedA, N_OUT) && !memcmp(rB, a.alignedB, N_OUT);
    assert(up == 1);
  }

  /* 2) full-range data: every character of the alphabet, exactly uniform */
  memset(&a, 0, sizeof a);
  prng_srand(1, &st);
  for (i = 0; i < ALEN; i++) a.seqA[i] = ALPHA[fr_draw(&st, 0, 3)];
  for (i = 0; i < BLEN; i++) a.seqB[i] = ALPHA[fr_draw(&st, 0, 3)];

  fd = fr_wopen(dir, "input.data");
  write_section_header(fd); write_string(fd, a.seqA, ALEN);
  write_section_header(fd); write_string(fd, a.seqB, BLEN);
  write_section_header(fd);
  close(fd);

  needwun(a.seqA, a.seqB, a.alignedA, a.alignedB, a.M, a.ptr);
  write_pair(dir, "check.data", a.alignedA, a.alignedB);
  /* the same golden output as numbers (one uint8 per line, sections 1 = alignedA, 2 = alignedB) for the AXI output
     checks (flow/analysis/axi_write_check.py, flow/acp/mem_io.py: numeric types only, no string type) */
  fd = fr_wopen(dir, "check_u8.data");
  write_section_header(fd); write_uint8_t_array(fd, (uint8_t *)a.alignedA, N_OUT);
  write_section_header(fd); write_uint8_t_array(fd, (uint8_t *)a.alignedB, N_OUT);
  close(fd);

  static char fA[N_OUT], fB[N_OUT];
  int score, steps, row0;
  ref_nw(a.seqA, a.seqB, fA, fB, &score, &steps, &row0);
  write_pair(dir, "ref.data", fA, fB);
  int mism = 0;
  for (i = 0; i < N_OUT; i++) mism += (fA[i] != a.alignedA[i]) + (fB[i] != a.alignedB[i]);

  int cnt[2][4] = {{0}};
  for (i = 0; i < ALEN; i++) for (int c = 0; c < 4; c++) cnt[0][c] += a.seqA[i] == ALPHA[c];
  for (i = 0; i < BLEN; i++) for (int c = 0; c < 4; c++) cnt[1][c] += a.seqB[i] == ALPHA[c];
  FILE *f = fr_fopen(dir, "report.txt");
  fprintf(f, "nw integer full-range data (variants/int32_full/gen_data.c)\n"
             "inputs                       SEQA (%d chars), SEQB (%d chars) over the alphabet of MachSuite generate.c "
             "{a, c, g, t}; exactly uniform (MachSuite PRNG, seed 1)\n"
             "range limit                  chars compared for equality only; int scores |M| <= %d: no overflow\n"
             "counts a/c/g/t               SEQA %d/%d/%d/%d, SEQB %d/%d/%d/%d\n"
             "rejected raw draws           %llu\n"
             "upstream data                %s\n"
             "check.data                   alignedA, alignedB of the unchanged machsuite/nw.c\n"
             "alignment                    score %d, traceback steps %d (kernel trip count of 'trace': data dependent, "
             "%d..%d)\n"
             "traceback reaches row 0 with a_idx > 0 (kernel ptr row 0 never written): %s\n",
          ALEN, BLEN, ALEN + BLEN, cnt[0][0], cnt[0][1], cnt[0][2], cnt[0][3], cnt[1][0], cnt[1][1], cnt[1][2],
          cnt[1][3], (unsigned long long)fr_rejected,
          up < 0 ? "not checked (machsuite/input.data not found)" : "kernel output == machsuite/check.data",
          score, steps, ALEN > BLEN ? ALEN : BLEN, ALEN + BLEN, row0 ? "YES (kernel output not valid)" : "no");
  fprintf(f, "kernel vs ref.data            n %d, not equal %d (ref.data = textbook Needleman-Wunsch, gen_data.c)\n",
          2 * N_OUT, mism);
  fclose(f);
  return mism || row0 ? 1 : 0;
}
