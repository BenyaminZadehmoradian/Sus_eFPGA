/* COVERAGE version (owner 2026-11-08, study data_cover): same generator as ../int32_full/gen_data.c, but the inputs come
 * from fullrange.h fr_cover (no repeated value inside a set, both ends of the range in set 0, all sets together cover
 * the whole range when its size allows; env FR_SETS / FR_SET). Output folder: variants/int32_cover/set_<s>.
 */
/* Integer data for MachSuite aes/aes over the WHOLE input range (owner 2026-11-01: "take the int version and the whole
 * input range"; same method as the other benchmarks' variants/int32_full, flow/data/fullrange.h).
 * The kernel is a byte algorithm: key k[32] and plaintext buf[16] are uint8_t, every operation is on uint8_t
 * (xor, shift, table lookup), so there is no overflow and the input range is every byte value [0, 255].
 * The folder keeps the project's name of the integer format (int32_full, bench.conf FMT=int32); the data are bytes.
 * Draw: fullrange.h fr_draw (exactly uniform), MachSuite PRNG, seed 1, in the order of generate.c: key, then text.
 * Outputs (this folder): input.data (key, text), check.data (ciphertext of the UNCHANGED machsuite/aes.c),
 * ref.data (ciphertext of an independent AES-256 implementation: `openssl enc -aes-256-ecb -nopad`, when openssl is
 * installed; else not written and report.txt says so), report.txt. The upstream data (machsuite/input.data, key
 * 00..1f, text 00112233..ff) is the FIPS-197 AES-256 example; the kernel must reproduce machsuite/check.data for it.
 * Build/run from benchmarks/aes:
 *   gcc -O2 -fsanitize=undefined -fno-sanitize-recover -Imachsuite -I../../flow/data \
 *       variants/int32_full/gen_data.c machsuite/aes.c machsuite/support.c -o /tmp/gen && /tmp/gen variants/int32_full
 */
#include <string.h>
#include "aes.h"
#include "fullrange.h"

static int openssl_ref(const uint8_t k[32], const uint8_t in[16], uint8_t out[16]) {
  char cmd[256], hex[65];
  for (int i = 0; i < 32; i++) sprintf(hex + 2 * i, "%02x", k[i]);
  snprintf(cmd, sizeof cmd, "openssl enc -aes-256-ecb -nopad -K %s 2>/dev/null > /tmp/aes_ref_out.bin", hex);
  FILE *p = popen(cmd, "w");
  if (!p) return 0;
  fwrite(in, 1, 16, p);
  if (pclose(p) != 0) return 0;
  FILE *f = fopen("/tmp/aes_ref_out.bin", "rb");
  if (!f) return 0;
  size_t n = fread(out, 1, 16, f);
  fclose(f); remove("/tmp/aes_ref_out.bin");
  return n == 16;
}

static int read_upstream(const char *file, int section, uint8_t *a, int n) {
  int fd = open(file, O_RDONLY);
  if (fd < 0) return 0;
  char *p = readfile(fd); close(fd);
  parse_uint8_t_array(find_section_start(p, section), a, n);
  free(p);
  return 1;
}

int main(int argc, char **argv) {
  const char *dir = argc > 1 ? argv[1] : ".";
  static struct bench_args_t a;
  uint8_t key[32], text[16], ref[16], up_ref[16];
  struct prng_rand_t st;
  int i, fd, have_ref, fips = -1;

  /* 1) upstream data = FIPS-197 AES-256 example: the unchanged kernel must give machsuite/check.data */
  if (read_upstream("machsuite/input.data", 1, a.k, 32) && read_upstream("machsuite/input.data", 2, a.buf, 16) &&
      read_upstream("machsuite/check.data", 1, up_ref, 16)) {
    memset(&a.ctx, 0, sizeof a.ctx);
    aes256_encrypt_ecb(&a.ctx, a.k, a.buf);
    fips = memcmp(a.buf, up_ref, 16) == 0;
    assert(fips == 1);
  }

  /* 2) full-range data */
  memset(&a, 0, sizeof a);
  prng_srand(1, &st);
  fr_cover cv; fr_cover_init(&cv, &st, 0, 255, 48);
  for (i = 0; i < 32; i++) a.k[i] = (uint8_t)fr_cover_next(&cv);
  for (i = 0; i < 16; i++) a.buf[i] = (uint8_t)fr_cover_next(&cv);
  memcpy(key, a.k, 32); memcpy(text, a.buf, 16);

  fd = fr_wopen(dir, "input.data");         /* written before the kernel call: buf is overwritten in place */
  write_section_header(fd); write_uint8_t_array(fd, a.k, 32);
  write_section_header(fd); write_uint8_t_array(fd, a.buf, 16);
  close(fd);

  aes256_encrypt_ecb(&a.ctx, a.k, a.buf);

  fd = fr_wopen(dir, "check.data");
  write_section_header(fd); write_uint8_t_array(fd, a.buf, 16);
  close(fd);

  have_ref = openssl_ref(key, text, ref);
  int mism = 0;
  if (have_ref) {
    for (i = 0; i < 16; i++) mism += ref[i] != a.buf[i];
    fd = fr_wopen(dir, "ref.data");
    write_section_header(fd); write_uint8_t_array(fd, ref, 16);
    close(fd);
  }

  int kmin = 255, kmax = 0, tmin = 255, tmax = 0;
  for (i = 0; i < 32; i++) { if (key[i] < kmin) kmin = key[i]; if (key[i] > kmax) kmax = key[i]; }
  for (i = 0; i < 16; i++) { if (text[i] < tmin) tmin = text[i]; if (text[i] > tmax) tmax = text[i]; }
  FILE *f = fr_fopen(dir, "report.txt");
  fprintf(f, "aes integer full-range data (variants/int32_cover/gen_data.c, coverage sets)\n"
             "inputs                       key (32 B), text (16 B): values drawn from [0, 255]; exactly uniform "
             "(MachSuite PRNG, seed 1)\n"
             "range limit                  byte algorithm (uint8_t xor / shift / table): no overflow for any input\n"
             "drawn min / max              key %d / %d, text %d / %d\n"
             "rejected raw draws           %llu\n"
             "upstream FIPS-197 example    %s\n"
             "check.data                   ciphertext of the unchanged machsuite/aes.c\n",
          kmin, kmax, tmin, tmax, (unsigned long long)fr_rejected,
          fips < 0 ? "not checked (machsuite/input.data not found)" :
                     "kernel output == machsuite/check.data (8ea2b7ca516745bfeafc49904b496089)");
  fr_cover_report(f, "coverage key, text", &cv);
  if (have_ref)
    fprintf(f, "kernel vs ref.data            n 16, not equal %d (ref.data = openssl enc -aes-256-ecb -nopad)\n", mism);
  else
    fprintf(f, "kernel vs ref.data            not made: openssl not found\n");
  fclose(f);
  return have_ref && mism ? 1 : 0;
}
