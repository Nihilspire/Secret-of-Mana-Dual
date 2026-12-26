/* somjni.c - JNI bridge for Secret of Mana Dual (com.jack.somdual.Native), over somcore. From Soul Blazer Dual 0.11's sbjni.c
 * (River King Dual 0.17's gbjni.c), with its crash report. */
#include <jni.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
#include <signal.h>
#include <fcntl.h>
#include <unistd.h>
#include <dlfcn.h>
#include <sys/ucontext.h>
#include <android/log.h>
#include "somcore.h"
#include "ra.h"   /* RetroAchievements (0.33): the frame, the game's memory while live, progress beside the states */

#define J(name) Java_com_jack_somdual_Native_##name
#define EXPORT __attribute__((visibility("default")))

void som_log(const char *m) { __android_log_write(ANDROID_LOG_INFO, "SoMDual", m); }

static int16_t abuf[16384];

/* ---- crash report (River King Dual 0.6). A crash in this library writes what it was doing and where, as offsets into this
 * .so (out/android/libsomdual.debug.so turns them into lines), and Java shows it on the next start. Then Android's
 * own handler runs as before, so the system's tombstone is still written. Only async-signal-safe calls in the handler. */
static char crashPath[512], stageText[96] = "start";
static struct sigaction oldAct[NSIG];
static uintptr_t libBase;
static char *put(char *p, char *end, const char *s) { while (*s && p < end) *p++ = *s++; return p; }
static char *hex(char *p, char *end, uintptr_t v) {
  char t[16]; int n = 0;
  do { t[n++] = "0123456789abcdef"[v & 15]; v >>= 4; } while (v && n < 16);
  p = put(p, end, "0x");
  while (n && p < end) *p++ = t[--n];
  return p;
}
static char *dec(char *p, char *end, long v) {
  char t[24]; int n = 0; if (v < 0) { p = put(p, end, "-"); v = -v; }
  do { t[n++] = (char)('0' + v % 10); v /= 10; } while (v && n < 24);
  while (n && p < end) *p++ = t[--n];
  return p;
}
static char *where(char *p, char *end, uintptr_t a) {
  a &= 0x0000FFFFFFFFFFFFull;
  if (libBase && a >= libBase && a - libBase < 0x4000000) { p = put(p, end, "lib+"); return hex(p, end, a - libBase); }
  return hex(p, end, a);
}
static void onCrash(int sig, siginfo_t *si, void *ucv) {
  char b[1536], *p = b, *end = b + sizeof b - 2;
  p = put(p, end, "signal "); p = dec(p, end, sig); p = put(p, end, " code "); p = dec(p, end, si->si_code);
  p = put(p, end, " addr "); p = hex(p, end, (uintptr_t)si->si_addr); p = put(p, end, "\nwhile ");
  p = put(p, end, stageText); p = put(p, end, "\n");
#if defined(__aarch64__)
  ucontext_t *uc = (ucontext_t *)ucv;
  uintptr_t fp = (uintptr_t)uc->uc_mcontext.regs[29], sp = (uintptr_t)uc->uc_mcontext.sp;
  p = put(p, end, "pc "); p = where(p, end, (uintptr_t)uc->uc_mcontext.pc);
  p = put(p, end, "\nlr "); p = where(p, end, (uintptr_t)uc->uc_mcontext.regs[30]); p = put(p, end, "\n");
  for (int i = 0; i < 16; i++) {
    if (!fp || (fp & 15) || fp < sp || fp > sp + 0x100000) break;
    const uintptr_t *f = (const uintptr_t *)fp;
    if (!f[1]) break;
    p = put(p, end, "at "); p = where(p, end, f[1]); p = put(p, end, "\n");
    if (f[0] <= fp) break;
    fp = f[0];
  }
#else
  (void)ucv;
#endif
  int fd = open(crashPath, O_WRONLY | O_CREAT | O_TRUNC, 0644);
  if (fd >= 0) { (void)!write(fd, b, (size_t)(p - b)); close(fd); }
  sigaction(sig, &oldAct[sig], NULL);
  if (si->si_code <= 0) raise(sig);
}
EXPORT void J(crashSetup)(JNIEnv *e, jclass c, jstring path) {
  const char *s = (*e)->GetStringUTFChars(e, path, 0);
  snprintf(crashPath, sizeof crashPath, "%s", s);
  (*e)->ReleaseStringUTFChars(e, path, s);
  static int done;
  if (done) return;
  done = 1;
  Dl_info di; if (dladdr((void *)onCrash, &di)) libBase = (uintptr_t)di.dli_fbase;
  static const int SIGS[] = { SIGSEGV, SIGBUS, SIGFPE, SIGILL, SIGABRT, SIGTRAP };
  struct sigaction sa; memset(&sa, 0, sizeof sa);
  sa.sa_sigaction = onCrash; sa.sa_flags = SA_SIGINFO | SA_ONSTACK;
  sigemptyset(&sa.sa_mask);
  for (size_t i = 0; i < sizeof SIGS / sizeof *SIGS; i++) sigaction(SIGS[i], &sa, &oldAct[SIGS[i]]);
}
EXPORT void J(stage)(JNIEnv *e, jclass c, jstring what) {
  const char *s = (*e)->GetStringUTFChars(e, what, 0);
  size_t n = strlen(s); if (n > sizeof stageText - 1) n = sizeof stageText - 1;
  memcpy(stageText, s, n); stageText[n] = 0;
  (*e)->ReleaseStringUTFChars(e, what, s);
}

static int inited;
EXPORT jint J(init)(JNIEnv *e, jclass c, jstring sys, jstring save) {
  if (inited) return 0;                                        /* once a process */
  inited = 1;
  const char *a = (*e)->GetStringUTFChars(e, sys, 0), *b = (*e)->GetStringUTFChars(e, save, 0);
  int r = som_init(a, b);
  (*e)->ReleaseStringUTFChars(e, sys, a); (*e)->ReleaseStringUTFChars(e, save, b);
  return r;
}
EXPORT jint J(load)(JNIEnv *e, jclass c, jstring path) {
  const char *p = (*e)->GetStringUTFChars(e, path, 0);
  if (!p) return -1;
  int r = som_load(p);
  (*e)->ReleaseStringUTFChars(e, path, p);
  if (r == 0) som_ra_live(1);   /* RetroAchievements may read the game's memory from the next frame */
  return r;
}
EXPORT void J(unload)(JNIEnv *e, jclass c) { som_ra_live(0); som_unload(); }
/* RESET: the achievements' progress starts again too, as RetroArch does at a reset */
EXPORT void J(reset)(JNIEnv *e, jclass c) { som_reset(); som_ra_reset(); }
EXPORT jdouble J(fps)(JNIEnv *e, jclass c) { return som_fps(); }
EXPORT jdouble J(rate)(JNIEnv *e, jclass c) { return som_rate(); }
EXPORT void J(setOption)(JNIEnv *e, jclass c, jstring k, jstring v) {
  const char *a = (*e)->GetStringUTFChars(e, k, 0), *b = (*e)->GetStringUTFChars(e, v, 0);
  som_set_option(a, b);
  (*e)->ReleaseStringUTFChars(e, k, a); (*e)->ReleaseStringUTFChars(e, v, b);
}
/* Runs one frame with the given pad bits. Copies the picture into dst (direct buffer, RGB565).
 * Returns (w << 16 | h) when a new picture was produced, else 0. */
EXPORT jint J(runFrame)(JNIEnv *e, jclass c, jint pad, jobject dst) {
  som_set_pad((unsigned)pad);
  som_run();
  som_ra_frame();   /* every frame run (REWIND's and fast-forward's too); nothing unless a set is loaded */
  int w, h, fresh; const uint16_t *fb = som_frame(&w, &h, &fresh);
  if (!fresh || !dst || w <= 0) return 0;
  void *d = (*e)->GetDirectBufferAddress(e, dst); jlong cap = (*e)->GetDirectBufferCapacity(e, dst);
  if (!d || cap < (jlong)w * h * 2) return 0;
  memcpy(d, fb, (size_t)w * h * 2);
  return (w << 16) | h;
}
/* GRAPHICS (somgfx.inc): the last picture's packet for the effects. */
EXPORT jint J(gfx)(JNIEnv *e, jclass c, jobject out) {
  void *d = out ? (*e)->GetDirectBufferAddress(e, out) : 0; jlong cap = d ? (*e)->GetDirectBufferCapacity(e, out) : 0;
  return d && cap > 0 ? som_gfx((uint8_t *)d, (size_t)cap) : 0;
}
/* REWIND (somrewind.inc): one state back, loaded; then runFrame with no buttons draws it. */
EXPORT jint J(rewindStep)(JNIEnv *e, jclass c) { return som_rewind_step(); }
EXPORT jint J(audio)(JNIEnv *e, jclass c, jshortArray out) {
  int max = (*e)->GetArrayLength(e, out); if (max > 16384) max = 16384;
  int n = som_audio(abuf, max);
  if (n > 0) (*e)->SetShortArrayRegion(e, out, 0, n, abuf);
  return n;
}
EXPORT jint J(peek)(JNIEnv *e, jclass c, jint a) { return som_peek((unsigned)a); }
/* The game's video memory (the Link page's map): read without the core lock, as the page's RAM reads are. */
EXPORT jint J(vram)(JNIEnv *e, jclass c, jint off, jbyteArray out) {
  const uint8_t *v = som_vram();
  jsize n = (*e)->GetArrayLength(e, out);
  if (!v || off < 0 || n <= 0 || off + n > 0x10000) return 0;
  (*e)->SetByteArrayRegion(e, out, 0, n, (const jbyte *)(v + off));
  return n;
}
/* The screens and colour maths as line y was drawn (the Link page's MAP composes the layers as the PPU does): six numbers. */
EXPORT jstring J(lineIo)(JNIEnv *e, jclass c, jint y) {
  unsigned o[6]; char s[96];
  som_line_io(y, o);
  snprintf(s, sizeof s, "%u %u %u %u %u %u", o[0], o[1], o[2], o[3], o[4], o[5]);
  return (*e)->NewStringUTF(e, s);
}
EXPORT void J(poke)(JNIEnv *e, jclass c, jint a, jint v) { som_poke((unsigned)a, (unsigned)v); }
/* The page's reads: "addr:len,..." -> hex per block, comma-separated (the Link's RetroArch.read format). */
EXPORT jstring J(read)(JNIEnv *e, jclass c, jstring spec) {
  static char out[1 << 18];
  const char *s = (*e)->GetStringUTFChars(e, spec, 0);
  som_read_hex(s, out, sizeof out);
  (*e)->ReleaseStringUTFChars(e, spec, s);
  return (*e)->NewStringUTF(e, out);                          /* hex and commas only: always valid UTF-8 */
}
EXPORT jint J(wide)(JNIEnv *e, jclass c) { return som_wide(); }
/* SHOW MISSES (somfix.inc): the hits that did nothing in the last 'within' frames, 4 ints each (seq, k, kind, frames ago). */
/* The AI grid from the page (somfix.inc): made at the next frame end in the player's hands; 1 = taken. */
EXPORT jint J(aiSet)(JNIEnv *e, jclass c, jint k, jint cell) { return som_ai_set(k, cell); }
/* TAP TO CAST (somfix.inc, 0.35): the page's tap on a target, made by presses from the next frame; 1 = taken. */
EXPORT jint J(castSpell)(JNIEnv *e, jclass c, jint k, jint flag, jint place, jint rec) { return som_cast_start(k, flag, place, rec); }
EXPORT jint J(castState)(JNIEnv *e, jclass c) { return som_cast_state(); }
EXPORT jint J(misses)(JNIEnv *e, jclass c, jintArray out, jint within) {
  int o[64], max = (*e)->GetArrayLength(e, out) / 4;
  if (max > 16) max = 16;
  int n = som_misses(o, max, within);
  if (n > 0) (*e)->SetIntArrayRegion(e, out, 0, n * 4, o);
  return n;
}
/* ENEMY HP (somfix.inc, 0.43): the last frame's state, then 8 ints a monster (k, kind, HP, max, x, y, flags, 0). */
EXPORT jint J(hpBars)(JNIEnv *e, jclass c, jintArray out) {
  int o[1 + 12 * 8], max = ((*e)->GetArrayLength(e, out) - 1) / 8;
  if (max > 12) max = 12;
  if (max < 0) return 0;
  int n = som_hp_bars(o, max);
  (*e)->SetIntArrayRegion(e, out, 0, 1 + n * 8, o);
  return n;
}
/* CHARGE METER (somfix.inc, 0.56): 8 ints a hero a person plays (k, gauge, its most, count, level, highest, x, top). */
EXPORT jint J(charge)(JNIEnv *e, jclass c, jintArray out) {
  int o[3 * 8], max = (*e)->GetArrayLength(e, out) / 8;
  int n = som_charge(o, max > 3 ? 3 : max);
  if (n > 0) (*e)->SetIntArrayRegion(e, out, 0, n * 8, o);
  return n;
}
/* The last frame's sprite shift at a map's edge: sprites are drawn x - this (SHOW MISSES' MISS and ENEMY HP's bars). */
EXPORT jint J(spriteShift)(JNIEnv *e, jclass c) { return som_sprite_shift(); }
/* Players 2-4 (the game's multitap play): the multitap goes on with the first second player. */
EXPORT void J(setPads)(JNIEnv *e, jclass c, jint p2, jint p3, jint p4) {
  static int tap;
  if (!tap && (p2 | p3 | p4)) { tap = 1; som_set_multitap(1); }
  som_set_pads(1, (unsigned)p2); som_set_pads(2, (unsigned)p3); som_set_pads(3, (unsigned)p4);
}
/* RetroAchievements' progress beside a state (0.33): "<state>.ra", rcheevos' own bytes (each achievement's hit counts and
 * measured values). Written with every state; with no set loaded there's nothing to keep and an old one goes, so a state
 * never takes another's progress. Loaded with every state; a state with none starts every count again. */
static void ra_progress_write(const char *state) {
  char p[600], tmp[610];
  snprintf(p, sizeof p, "%s.ra", state); snprintf(tmp, sizeof tmp, "%s.tmp", p);
  size_t n = som_ra_progress_size();
  uint8_t *b = n ? (uint8_t *)malloc(n) : NULL;
  if (!b || !som_ra_progress_save(b, n)) { free(b); remove(p); return; }
  FILE *f = fopen(tmp, "wb"); int ok = 0;
  if (f) { ok = fwrite(b, 1, n, f) == n; if (fclose(f)) ok = 0; }
  if (ok) ok = rename(tmp, p) == 0;
  if (!ok) { remove(tmp); remove(p); }
  free(b);
}
static void ra_progress_read(const char *state) {
  char p[600]; snprintf(p, sizeof p, "%s.ra", state);
  FILE *f = fopen(p, "rb");
  if (!f) { som_ra_progress_load(NULL, 0); return; }
  fseek(f, 0, SEEK_END); long n = ftell(f); fseek(f, 0, SEEK_SET);
  uint8_t *b = n > 0 && n < (1 << 24) ? (uint8_t *)malloc((size_t)n) : NULL;
  if (b && fread(b, 1, (size_t)n, f) == (size_t)n) som_ra_progress_load(b, (size_t)n); else som_ra_progress_load(NULL, 0);
  fclose(f); free(b);
}
EXPORT jint J(stateSave)(JNIEnv *e, jclass c, jstring path) {
  size_t n = som_state_size(); if (!n) return -1;
  void *buf = malloc(n);
  if (!buf) return -2;
  const char *p = (*e)->GetStringUTFChars(e, path, 0);
  if (!p) { free(buf); return -2; }
  char tmp[600];
  int len = snprintf(tmp, sizeof tmp, "%s.tmp", p);
  int r = -2;
  if (len > 0 && (size_t)len < sizeof tmp && som_state_save(buf, n)) {
    FILE *f = fopen(tmp, "wb");
    if (f) {
      int ok = fwrite(buf, 1, n, f) == n;
      if (fclose(f)) ok = 0;
      r = !ok ? -3 : rename(tmp, p) == 0 ? 0 : -4;
      if (r) remove(tmp);
      else ra_progress_write(p);
    }
  }
  (*e)->ReleaseStringUTFChars(e, path, p);
  free(buf);
  return r;
}

/* The core may modify RAM even on a failed restore. Keep a copy independent
 * of the on-disk file and reacquire the RAM pointer after deserialization. */
static int restore_state(FILE *f, int preserve) {
  if (fseek(f, 0, SEEK_END)) return -2;
  long n = ftell(f);
  if (n <= 0 || n > (64L << 20) || fseek(f, 0, SEEK_SET)) return -2;
  size_t size;
  uint8_t *ram = som_sram(&size);
  if (!ram || !size || size > 0x10000) return -2;
  uint8_t *buf = (uint8_t *)malloc((size_t)n + size);
  if (!buf) return -2;
  int r = -2;
  if (fread(buf, 1, n, f) == (size_t)n) {
    memcpy(buf + n, ram, size);
    r = som_state_load(buf, n) ? 0 : -3;
    if (preserve || r) {
      size_t after;
      ram = som_sram(&after);
      if (ram && after == size) memcpy(ram, buf + n, size);
      else r = -4;
    }
  }
  free(buf);
  return r;
}

EXPORT jint J(restoreState)(JNIEnv *e, jclass c, jstring path, jboolean preserve) {
  const char *p = (*e)->GetStringUTFChars(e, path, 0);
  if (!p) return -2;
  FILE *f = fopen(p, "rb");
  int r = -1;
  if (f) {
    r = restore_state(f, preserve);
    fclose(f);
    if (!r) ra_progress_read(p);
  }
  (*e)->ReleaseStringUTFChars(e, path, p);
  return r;
}
EXPORT jint J(sramLoad)(JNIEnv *e, jclass c, jstring path) {
  const char *p = (*e)->GetStringUTFChars(e, path, 0); if (!p) return -2;
  int r = som_sram_load(p);
  (*e)->ReleaseStringUTFChars(e, path, p); return r;
}
EXPORT jint J(sramSave)(JNIEnv *e, jclass c, jstring path, jboolean force) {
  const char *p = (*e)->GetStringUTFChars(e, path, 0); if (!p) return -2;
  int r = som_sram_save(p, force);
  (*e)->ReleaseStringUTFChars(e, path, p); return r;
}
