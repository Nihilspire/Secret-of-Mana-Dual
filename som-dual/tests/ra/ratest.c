/* ratest.c - RetroAchievements (softcore) on the Dual's own somcore, against a mock server: the feasibility test of
 * 2026-12-04 (tests/ra/ra.sh builds and runs it). A driver of its own, so drive.c and the Makefile stay as they are.
 * Line commands on stdin, as drive.c's (replies start with '='):
 *   run N [btns]     N frames, each followed by som_ra_frame() as the app would (U D L R A B X Y E T Q W)
 *   peek a [n] / poke a v [v...]   RetroAchievements addresses (0-1FFFF WRAM, 20000+ battery RAM)
 *   opt key value    a core option;  srmload f   the battery save from a file
 *   save f / load f  a state, with RA's progress beside it in f.ra (none written when no set is loaded; a load with
 *                    no f.ra starts every count again)
 *   rw N             REWIND's steps as the app makes them (a state back, then a frame), with RA looking at each frame
 *   time N           N frames: the mean and worst microseconds of som_run and of som_ra_frame
 *   ra init DIR      the client, softcore; requests answered from DIR (achievementsets_<hash>.json, <r>.json;
 *                    DIR/offline drops the connection); every request logged in DIR/requests.log
 *   ra login USER SECRET [token] | ra load | ra sync [MS] | ra events | ra game | ra user
 *   ra reset | ra unload | ra idle | ra logout | ra live 0|1 | ra offline 0|1
 *   echo text, frame, quit
 * Usage: ratest ROM [SRM]   (SOM_OPTS="key=value;..." before loading)
 */
#define _GNU_SOURCE
#include <pthread.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <unistd.h>
#include "somcore.h"
#include "ra.h"

void som_log(const char *m) { fprintf(stderr, "[core] %s\n", m); }

static long frames;
static unsigned pad;
static const char *rom_path;

static unsigned btns(const char *s) {
  unsigned m = 0;
  for (; s && *s; s++) switch (*s) {
    case 'B': m |= 1 << 0; break;  case 'Y': m |= 1 << 1; break;  case 'E': m |= 1 << 2; break;  case 'T': m |= 1 << 3; break;
    case 'U': m |= 1 << 4; break;  case 'D': m |= 1 << 5; break;  case 'L': m |= 1 << 6; break;  case 'R': m |= 1 << 7; break;
    case 'A': m |= 1 << 8; break;  case 'X': m |= 1 << 9; break;  case 'Q': m |= 1 << 10; break; case 'W': m |= 1 << 11; break;
  }
  return m;
}
static double now_us(void) { struct timespec t; clock_gettime(CLOCK_MONOTONIC, &t); return t.tv_sec * 1e6 + t.tv_nsec / 1e3; }
static void runf(long n) { for (long i = 0; i < n; i++) { som_set_pad(pad); som_run(); som_ra_frame(); frames++; } }
static void sleep_ms(int ms) { struct timespec t = { ms / 1000, (long)(ms % 1000) * 1000000L }; nanosleep(&t, NULL); }

static char *read_file(const char *path, size_t *len) {
  FILE *f = fopen(path, "rb"); if (!f) return NULL;
  fseek(f, 0, SEEK_END); long n = ftell(f); fseek(f, 0, SEEK_SET);
  char *b = (char *)malloc((size_t)n + 1);
  if (b && fread(b, 1, (size_t)n, f) != (size_t)n) { free(b); b = NULL; }
  fclose(f);
  if (b) { b[n] = 0; *len = (size_t)n; }
  return b;
}
static int write_file(const char *fn, const void *d, size_t n) {
  FILE *f = fopen(fn, "wb"); if (!f) return 0;
  int ok = fwrite(d, 1, n, f) == n; ok = fclose(f) == 0 && ok; return ok;
}

/* ---- the mock server (never RA's) ---- */
static char ra_dir[512];
static volatile int ra_open;

static void ra_param(const som_ra_request_t *r, const char *key, char *out, size_t size) {
  out[0] = 0;
  const char *srcs[2] = { r->post, strchr(r->url, '?') };
  for (int i = 0; i < 2; i++) {
    const char *s = srcs[i]; if (!s) continue; if (*s == '?') s++;
    size_t k = strlen(key);
    for (const char *p = s; p && *p; p = strchr(p, '&') ? strchr(p, '&') + 1 : NULL)
      if (!strncmp(p, key, k) && p[k] == '=') {
        size_t n = strcspn(p + k + 1, "&"); if (n >= size) n = size - 1;
        memcpy(out, p + k + 1, n); out[n] = 0; return;
      }
  }
}

static void *ra_mock_thread(void *arg) {
  (void)arg;
  for (;;) {
    som_ra_request_t r;
    if (!som_ra_next_request(&r, 200)) continue;
    __atomic_add_fetch(&ra_open, 1, __ATOMIC_SEQ_CST);
    char kind[64], hash[64], p[1100];
    ra_param(&r, "r", kind, sizeof kind);
    ra_param(&r, "m", hash, sizeof hash);
    snprintf(p, sizeof p, "%s/requests.log", ra_dir);
    FILE *log = fopen(p, "a");
    if (log) { fprintf(log, "%u %s | %s\n", r.id, r.url, r.post ? r.post : ""); fclose(log); }
    snprintf(p, sizeof p, "%s/offline", ra_dir);
    if (access(p, F_OK) == 0) { som_ra_reply(r.id, -2, NULL, 0); __atomic_sub_fetch(&ra_open, 1, __ATOMIC_SEQ_CST); continue; }
    size_t len = 0; char *body; int status = 200;
    if (!strcmp(kind, "achievementsets")) snprintf(p, sizeof p, "%s/achievementsets_%s.json", ra_dir, hash);
    else snprintf(p, sizeof p, "%s/%s.json", ra_dir, kind);
    body = read_file(p, &len);
    if (!body) {
      static const char nf[] = "{\"Success\":false,\"Error\":\"Unknown game\",\"Code\":\"not_found\",\"Status\":404}";
      body = strdup(nf); len = strlen(nf); status = 404;
    }
    char *at = strstr(body, "@A@");   /* the award's answer names the request's achievement */
    if (at) {
      char a[32], *nb = (char *)malloc(len + 32);
      ra_param(&r, "a", a, sizeof a);
      snprintf(nb, len + 32, "%.*s%s%s", (int)(at - body), body, a, at + 3);
      free(body); body = nb; len = strlen(nb);
    }
    som_ra_reply(r.id, status, body, len);
    free(body);
    __atomic_sub_fetch(&ra_open, 1, __ATOMIC_SEQ_CST);
  }
  return NULL;
}

static int same_head(const char *a, const char *b) {
  const char *x = strchr(a, 0x1f), *y = strchr(b, 0x1f);
  if (!x || !y || x - a != y - b || strncmp(a, b, (size_t)(x - a))) return 0;
  size_t n = strcspn(x + 1, "\x1f");
  return n == strcspn(y + 1, "\x1f") && !strncmp(x + 1, y + 1, n);
}

static void print_events(void) {
  char cur[600], next[600];
  int have = som_ra_poll_event(cur, sizeof cur);
  while (have) {
    int have_next = som_ra_poll_event(next, sizeof next);
    if (have_next && !strncmp(cur, "9\x1f", 2) && same_head(cur, next)) { memcpy(cur, next, sizeof cur); continue; }
    char *f[7] = { cur, 0, 0, 0, 0, 0, 0 };   /* 0.34: the badge's name, 7th */
    for (int i = 1; i < 7; i++) { f[i] = f[i - 1] ? strchr(f[i - 1], 0x1f) : NULL; if (f[i]) *f[i]++ = 0; }
    printf("raev %s %s %s %s | %s (ra frame %s) badge %s\n", f[0], f[1] ? f[1] : "", f[2] ? f[2] : "", f[3] ? f[3] : "",
           f[4] ? f[4] : "", f[5] ? f[5] : "", f[6] && f[6][0] ? f[6] : "-");
    if (!have_next) break;
    memcpy(cur, next, sizeof cur);
  }
}

static void ra_command(const char *sub, const char *a2, const char *a3, const char *a4) {
  char b[600];
  if (!strcmp(sub, "init")) {
    snprintf(ra_dir, sizeof ra_dir, "%s", a2);
    int ok = som_ra_init();
    som_ra_set_host("http://mock.invalid");
    som_ra_frame_clock(1);
    som_ra_live(1);
    static pthread_t mt; static int started;
    if (!started) { pthread_create(&mt, NULL, ra_mock_thread, NULL); started = 1; }
    som_ra_user_agent_clause(b, sizeof b);
    printf("ra init %s (%s), mock %s\n", ok ? "ok" : "FAILED", b, ra_dir);
  } else if (!strcmp(sub, "login")) {
    som_ra_login(a2, a3, !strcmp(a4, "token"));
    printf("ra login %s (%s)\n", a2, !strcmp(a4, "token") ? "token" : "password");
  } else if (!strcmp(sub, "load")) {
    som_ra_load_game(rom_path);
    printf("ra load\n");
  } else if (!strcmp(sub, "sync")) {
    int ms = a2[0] ? atoi(a2) : 3000, i = 0, quiet = 0;
    for (; i < ms && quiet < 50; i++) {
      sleep_ms(1);
      quiet = (som_ra_pending() == 0 && __atomic_load_n(&ra_open, __ATOMIC_SEQ_CST) == 0) ? quiet + 1 : 0;
    }
    printf("ra sync %d ms\n", i);
  } else if (!strcmp(sub, "events")) print_events();
  else if (!strcmp(sub, "game") || !strcmp(sub, "user")) {
    if (sub[0] == 'g') som_ra_game(b, sizeof b); else som_ra_user(b, sizeof b);
    for (char *c = b; *c; c++) if (*c == 0x1f) *c = '|';
    printf("ra %s %s\n", sub, b[0] ? b : "(none)");
  } else if (!strcmp(sub, "list")) {   /* 0.33: the ACHIEVEMENTS page's list, a record a line */
    size_t n = 0; char *s = som_ra_list(&n);
    if (!s) printf("ra list (none)\n");
    else {
      for (size_t i = 0; i < n; i++) { if (s[i] == 0x1e) s[i] = '\n'; else if (s[i] == 0x1f) s[i] = '|'; }
      printf("ra list\n%s\nra list end\n", s);
      free(s);
    }
  } else if (!strcmp(sub, "reset")) { som_ra_reset(); printf("ra reset\n"); }
  else if (!strcmp(sub, "unload")) { som_ra_unload_game(); printf("ra unload\n"); }
  else if (!strcmp(sub, "idle")) som_ra_idle();
  else if (!strcmp(sub, "logout")) { som_ra_logout(); printf("ra logout\n"); }
  else if (!strcmp(sub, "live")) som_ra_live(atoi(a2));
  else if (!strcmp(sub, "offline")) {
    snprintf(b, sizeof b, "%s/offline", ra_dir);
    if (atoi(a2)) { FILE *o = fopen(b, "w"); if (o) fclose(o); } else unlink(b);
    printf("ra offline %d\n", atoi(a2));
  } else fprintf(stderr, "ratest: unknown ra command %s\n", sub);
}

int main(int argc, char **argv) {
  if (argc < 2) { fprintf(stderr, "ratest ROM [SRM]\n"); return 1; }
  rom_path = argv[1];
  som_init(".", ".");
  const char *eo = getenv("SOM_OPTS");
  if (eo) {
    char buf[4096]; snprintf(buf, sizeof buf, "%s", eo);
    for (char *t = strtok(buf, ";"); t; t = strtok(NULL, ";")) { char *e = strchr(t, '='); if (e) { *e = 0; som_set_option(t, e + 1); } }
  }
  if (som_load(rom_path) != 0) { fprintf(stderr, "load failed\n"); return 1; }
  if (argc > 2) fprintf(stderr, "srm load: %d\n", som_sram_load(argv[2]));
  setvbuf(stdout, NULL, _IOLBF, 0);
  char line[4096];
  while (fgets(line, sizeof line, stdin)) {
    char c[64] = "", a1[1024] = "", a2[1024] = "", a3[256] = "", a4[256] = "";
    int n = sscanf(line, "%63s %1023s %1023s %255s %255s", c, a1, a2, a3, a4);
    if (n < 1) continue;
    if (!strcmp(c, "save") || !strcmp(c, "load") || !strcmp(c, "srmload")) {   /* the rest of the line is the path */
      char *p = line + strlen(c); while (*p == ' ') p++;
      size_t L = strlen(p); while (L && (p[L - 1] == '\n' || p[L - 1] == '\r')) p[--L] = 0;
      snprintf(a1, sizeof a1, "%s", p);
    }
    char side[1100]; snprintf(side, sizeof side, "%s.ra", a1);
    if (!strcmp(c, "run")) { pad = btns(n > 2 ? a2 : ""); runf(atol(a1)); pad = 0; }
    else if (!strcmp(c, "peek")) {
      long a = strtol(a1, NULL, 16), k = n > 2 ? strtol(a2, NULL, 10) : 1;
      printf("="); for (long i = 0; i < k; i++) printf("%02x", som_peek((unsigned)(a + i))); printf("\n");
    }
    else if (!strcmp(c, "poke")) {
      long a = strtol(a1, NULL, 16);
      char *p = line + strlen(c); while (*p == ' ') p++; p += strlen(a1);
      char *e; long v;
      while ((v = strtol(p, &e, 16)), e != p) { som_poke((unsigned)a++, (unsigned)v); p = e; }
    }
    else if (!strcmp(c, "opt")) {
      char *p = line + 3; while (*p == ' ') p++; p += strlen(a1); while (*p == ' ') p++;
      size_t L = strlen(p); while (L && (p[L - 1] == '\n' || p[L - 1] == '\r')) p[--L] = 0;
      som_set_option(a1, p);
    }
    else if (!strcmp(c, "srmload")) printf("=%d\n", som_sram_load(a1));
    else if (!strcmp(c, "save")) {
      size_t sz = som_state_size(); void *b = malloc(sz ? sz : 1);
      if (sz && som_state_save(b, sz) && write_file(a1, b, sz)) {
        size_t pn = som_ra_progress_size();
        uint8_t *pb = pn ? (uint8_t *)malloc(pn) : NULL;
        if (pb && som_ra_progress_save(pb, pn) && write_file(side, pb, pn)) printf("=saved, progress %zu bytes\n", pn);
        else { unlink(side); printf("=saved, no progress\n"); }
        free(pb);
      } else printf("=save failed\n");
      free(b);
    }
    else if (!strcmp(c, "load")) {
      size_t sz; void *b = read_file(a1, &sz);
      if (!b || !som_state_load(b, sz)) printf("=load failed\n");
      else {
        size_t pn = 0; uint8_t *pb = (uint8_t *)read_file(side, &pn);
        int ok = som_ra_progress_load(pb, pn);
        printf("=loaded, progress %s (%d)\n", pb ? "restored" : "none, started again", ok);
        free(pb);
      }
      free(b);
    }
    else if (!strcmp(c, "rw")) {
      long k = n > 1 ? atol(a1) : 1; int r = -1, back = 0;
      for (long i = 0; i < k; i++) { r = som_rewind_step(); if (r < 0) break; if (r > 0) back++; som_set_pad(0); som_run(); som_ra_frame(); frames++; }
      printf("=%d %d\n", r, back);
    }
    else if (!strcmp(c, "time")) {
      long k = atol(a1); double run = 0, ra = 0, runmax = 0, ramax = 0;
      for (long i = 0; i < k; i++) {
        double t0 = now_us(); som_set_pad(0); som_run(); double t1 = now_us(); som_ra_frame(); double t2 = now_us(); frames++;
        run += t1 - t0; ra += t2 - t1; if (t1 - t0 > runmax) runmax = t1 - t0; if (t2 - t1 > ramax) ramax = t2 - t1;
      }
      printf("=som_run mean %.1f us worst %.1f; som_ra_frame mean %.2f us worst %.1f\n", run / k, runmax, ra / k, ramax);
    }
    else if (!strcmp(c, "ra")) ra_command(a1, a2, a3, a4);
    else if (!strcmp(c, "frame")) printf("=%ld\n", frames);
    else if (!strcmp(c, "echo")) printf("=%s", line + 5);
    else if (!strcmp(c, "quit")) break;
    fflush(stdout);
  }
  som_ra_live(0);
  som_unload();
  return 0;
}
