/* somcore.cpp - Secret of Mana Dual's frontend over bsnes-hd (DerKoun/bsnes-hd @ fc26b25 with native/bsnes-dual.patch),
 * linked in statically and driven through its own libretro API. Shared by the Android library and the desktop driver.
 * Forked from Soul Blazer Dual 0.11's sbcore.cpp.
 *
 * What it adds to the core:
 * - core options answered from a table (no libretro option UI), changed at run time through GET_VARIABLE_UPDATE;
 * - pictures as RGB565. The game draws all its text in hires (mode 5); bsnes-hd's HD renderer, which widescreen needs,
 *   drops every other column of it at 1x, so the patched core outputs every row twice as wide (dual_hx): hires lines
 *   with their 512 columns, the rest doubled. The drawing itself stays at 1x;
 * - widescreen for the field (docs/widescreen.md): the bands' tiles put in from the game's own maps for the drawing only,
 *   the picture stopped at the map's edge, sprites in the bands, and the game's own window art where a side has
 *   nothing to show;
 * - the battery save handled here (the family's rule: load after the game, write a .tmp and rename, only when it
 *   changed). bsnes-hd's own .srm goes to a scratch folder;
 * - the page's memory reads in the Link's format, from WRAM directly;
 * - up to three players: the game's own multitap play (port 2 a multitap when a second pad is in use);
 * - the PPU's lines drawn on several threads (dual_parallel, called from the patched ppu-fast/line.cpp): upstream does
 *   it with OpenMP, which the Android build hasn't, and drawing is over half a frame's work in a busy field.
 */
#include "somcore.h"
#include "libretro.h"
#include <stdio.h>
#include <errno.h>
#include <stdlib.h>
#include <string.h>
#include <stdarg.h>
#include <unistd.h>
#include <sys/stat.h>
#include <sys/resource.h>
#include <dirent.h>
#include <pthread.h>
#include <sched.h>
#include <atomic>

namespace SuperFamicom {
auto dualWram() -> void*;
auto dualVram() -> void*;
auto dualSram() -> void*;
auto dualSramSize() -> unsigned;
auto dualBg(unsigned, unsigned*) -> void;
auto dualIo(unsigned*) -> void;
auto dualLine(unsigned, unsigned*) -> void;
auto dualObj(unsigned, unsigned*) -> void;
auto dualObjPut(unsigned, const unsigned*) -> void;
auto dualRom(unsigned*) -> uint8_t*;
auto dualPc() -> unsigned;
auto dualCgram() -> uint16_t*;
auto dualLineBg(unsigned, unsigned*) -> void;
auto dualLineIo(unsigned, unsigned*) -> void;
auto dualLight(unsigned) -> const uint32_t*;
auto dualLineBg3(unsigned, unsigned*) -> void;
auto dualLineCg(unsigned) -> const uint16_t*;
auto dualLineSolid(unsigned) -> void;
auto dualWs() -> unsigned;
}

extern "C" {
int dual_hx = 1;                        /* the core's rows twice as wide: hires text whole (bsnes-dual.patch) */
int dual_shift[4];                      /* how far the picture is moved for the drawing: BG1, BG2, sprites and windows */
unsigned char dual_wideline[240];       /* per line, bit 0: BG3 over the width, field windows stretched (somwide.inc logLines); bit 1: BG3 drawn here (flamIn) */
}

/* ------------------------------------------------------------------ options */
struct Opt { const char *key; char val[48]; };
static Opt opts[] = {
  { "bsnes_mode7_scale", "1x" },            /* widescreen needs the HD renderer on; 1x keeps the picture SNES-sized */
  { "bsnes_mode7_widescreen", "16:9" },
  { "bsnes_mode7_wsMode", "none" },         /* "all" while dual_wide is on */
  { "bsnes_mode7_wsbg1", "on" },            /* the field's layers */
  { "bsnes_mode7_wsbg2", "on" },
  { "bsnes_mode7_wsbg3", "off" },           /* the HUD and windows: a 32-wide map that would repeat in the bands */
  { "bsnes_mode7_wsbg4", "off" },
  { "bsnes_mode7_wsobj", "unsafe" },        /* sprites in the bands */
  { "bsnes_mode7_wsBgCol", "auto" },
  { "bsnes_mode7_wsMarker", "none" },
  { "bsnes_mode7_igwin", "none" },          /* windows as the hardware has them */
  { "bsnes_mode7_perspective", "off" },
  { "bsnes_mode7_supersample", "none" },
  { "bsnes_mode7_mosaic", "1x scale" },
  { "bsnes_ppu_show_overscan", "ON" },      /* 224 lines, the whole picture */
  { "bsnes_ppu_no_sprite_limit", "OFF" },   /* ON while dual_wide is on */
  { "bsnes_ppu_fast", "ON" },
  { "bsnes_cpu_overclock", "100" },         /* 200 with NO SLOWDOWN */
  { "bsnes_aspect_correction", "OFF" },
  { "bsnes_video_aspectcorrection", "OFF" },
  { "bsnes_run_ahead_frames", "OFF" },
  { "bsnes_hotfixes", "OFF" },
  { "bsnes_blur_emulation", "OFF" },
  { "bsnes_entropy", "Low" },
};
static int optsDirty = 1;
static int wantWide, wantOc;

static Opt *findOpt(const char *k) {
  for (auto &o : opts) if (!strcmp(o.key, k)) return &o;
  return nullptr;
}
static void setOpt(const char *k, const char *v) {
  Opt *o = findOpt(k);
  if (o && strcmp(o->val, v)) { snprintf(o->val, sizeof o->val, "%s", v); optsDirty = 1; }
}
/* NO SLOWDOWN in the field only (0.3). At 200% the game's attract loop breaks after the title (a screen of garbage, then the
 * boot again with its palettes wrong: seen on the Retroid Pocket Duo, then on the PC with the overclock alone), so the
 * overclock is on only where the slowdown is: a map other than 0 (the title, the attract loop, the select screens) and 8 (the
 * intro's black screens), a character the player leads, the boy in the party, not Mode 7 (Flammie). bsnes reads the setting
 * once a frame. */
static int ocNow = -1;
static bool ocField() {
  if (!wantOc) return false;
  const uint8_t *r = (const uint8_t *)SuperFamicom::dualWram();
  if (!r) return false;
  unsigned map = r[0xDC] | r[0xDD] << 8;
  if (map == 0 || map == 8 || !(r[0xD9] & 7) || r[0xE000] != 1) return false;
  unsigned io[6]; SuperFamicom::dualIo(io);
  return (io[5] & 7) != 7;
}
static void ocSync() {
  int want = ocField() ? 1 : 0;
  if (want != ocNow) { ocNow = want; setOpt("bsnes_cpu_overclock", want ? "200" : "100"); }
}
static void applyDual() {
  setOpt("bsnes_mode7_wsMode", wantWide ? "all" : "none");
  setOpt("bsnes_ppu_no_sprite_limit", wantWide ? "ON" : "OFF");
  ocNow = -1;
  setOpt("bsnes_cpu_overclock", "100");                  /* som_run turns it on in the field (ocSync) */
}

/* ------------------------------------------------------------------ state */
static char sysDir[512] = ".", saveDir[512] = ".", scratchDir[600] = ".";
static bool loaded;
static unsigned pads[4];                /* players 1-4 as the game gets them (2-4 through the multitap on port 2) */
static unsigned padIn[4];               /* as the host gives them */
static int multitap;                    /* port 2 is a multitap */
static uint16_t fb[SOM_MAX_W * SOM_MAX_H];
static int fbW, fbH, fbFresh;
static int16_t abuf[32768];
static int an;
static uint8_t sramCopy[0x10000];
static size_t sramCopyN;
static int curWide;                     /* game pixels each side in the last picture */
static int curHx;                       /* the last picture's columns per game pixel (1, or 2 with dual_hx) */

/* ------------------------------------------------------------------ line threads */
/* The PPU hands over a batch of lines (normally the whole picture at line 240); this thread and the workers take lines
 * off a shared counter until none are left. A new batch waits until every worker has left the last one, so a late
 * worker never takes a line of the next. Workers keep to the faster cores (the big cluster on a phone). */
namespace lp {
static pthread_mutex_t m = PTHREAD_MUTEX_INITIALIZER;
static pthread_cond_t wake = PTHREAD_COND_INITIALIZER, idle = PTHREAD_COND_INITIALIZER;
static std::atomic<unsigned> gen{0}, next{0}, done{0};
static unsigned total, busy;
static void (*fn)(void *, unsigned);
static void *ctx;
static int want = -1;                   /* workers asked for (dual_threads), -1 = by the cores */
static int have;                        /* workers running */
static cpu_set_t fast;                  /* the cores they keep to */
static int nfast;
static inline void relax() {
#if defined(__aarch64__)
  __asm__ __volatile__("yield");
#elif defined(__x86_64__)
  __builtin_ia32_pause();
#endif
}
static long readNum(const char *fmt, int cpu) {
  char p[128]; snprintf(p, sizeof p, fmt, cpu);
  FILE *f = fopen(p, "r");
  if (!f) return -1;
  long v = -1;
  if (fscanf(f, "%ld", &v) != 1) v = -1;
  fclose(f);
  return v;
}
/* The faster cores: those above the slowest cluster's capacity (or, without it, top frequency); all if they're equal. */
static void findFast() {
  int n = (int)sysconf(_SC_NPROCESSORS_CONF);
  if (n < 1) n = 1;
  if (n > 64) n = 64;
  long cap[64], lo = -1;
  bool byCap = readNum("/sys/devices/system/cpu/cpu%d/cpu_capacity", 0) > 0;
  for (int i = 0; i < n; i++) {
    cap[i] = readNum(byCap ? "/sys/devices/system/cpu/cpu%d/cpu_capacity" : "/sys/devices/system/cpu/cpu%d/cpufreq/cpuinfo_max_freq", i);
    if (cap[i] > 0 && (lo < 0 || cap[i] < lo)) lo = cap[i];
  }
  CPU_ZERO(&fast); nfast = 0;
  for (int i = 0; i < n; i++) if (cap[i] > lo) { CPU_SET(i, &fast); nfast++; }
  if (!nfast) { for (int i = 0; i < n; i++) CPU_SET(i, &fast); nfast = n; }
}
static int limit;                       /* workers taking part in this batch */
static void *worker(void *arg) {
  int k = (int)(intptr_t)arg;
  if (nfast) sched_setaffinity(0, sizeof fast, &fast);
  setpriority(PRIO_PROCESS, gettid(), -4);   /* as Android's THREAD_PRIORITY_DISPLAY; refused quietly where not allowed */
  pthread_mutex_lock(&m);
  unsigned seen = gen.load();
  for (;;) {
    while (gen.load() == seen) pthread_cond_wait(&wake, &m);
    seen = gen.load();
    if (k >= limit) continue;
    busy++;
    unsigned n = total; void (*f)(void *, unsigned) = fn; void *c = ctx;
    pthread_mutex_unlock(&m);
    for (unsigned i; (i = next.fetch_add(1, std::memory_order_relaxed)) < n; ) {
      f(c, i);
      done.fetch_add(1, std::memory_order_release);
    }
    pthread_mutex_lock(&m);
    if (--busy == 0) pthread_cond_signal(&idle);
  }
  return nullptr;
}
/* Starts workers up to the number wanted (they're never stopped; a smaller number later just leaves some idle). */
static void start() {
  static bool probed;
  if (!probed) { probed = true; findFast(); }
  int w = want >= 0 ? want : nfast - 1;
  if (w > 3) w = 3;
  while (have < w) {
    pthread_t t;
    if (pthread_create(&t, nullptr, worker, (void *)(intptr_t)have)) break;
    pthread_detach(t);
    have++;
  }
}
static int active() { int w = want >= 0 ? want : have; return w < have ? w : have; }
}

extern "C" bool dual_parallel(unsigned n, void (*f)(void *, unsigned), void *c) {
  using namespace lp;
  int a = active();
  if (n < 16 || a <= 0) return false;
  pthread_mutex_lock(&m);
  while (busy) pthread_cond_wait(&idle, &m);
  total = n; fn = f; ctx = c; limit = a;
  next.store(0, std::memory_order_relaxed);
  done.store(0, std::memory_order_relaxed);
  gen.fetch_add(1);
  pthread_cond_broadcast(&wake);
  pthread_mutex_unlock(&m);
  for (unsigned i; (i = next.fetch_add(1, std::memory_order_relaxed)) < n; ) {
    f(c, i);
    done.fetch_add(1, std::memory_order_release);
  }
  for (unsigned spins = 0; done.load(std::memory_order_acquire) < n; spins++) {
    if (spins < 4096) relax(); else sched_yield();
  }
  return true;
}

/* ------------------------------------------------------------------ memory watches (desktop driver: built with DUAL_TRACE) */
/* The patched CPU calls these on every read and write when set: how the game's routines were found (drive.c "watch"). */
extern "C" {
void (*dual_rwatch)(unsigned address, unsigned data, unsigned pc);
void (*dual_wwatch)(unsigned address, unsigned data, unsigned pc);
}
namespace watch {
struct Hit { unsigned addr, data, pc; char rw; };
static Hit log[65536];
static unsigned n, lost;
static unsigned rlo, rhi, wlo, whi;      /* 24-bit address ranges, [lo, hi) */
static inline unsigned norm(unsigned a) {            /* WRAM mirrors ($00-3F,$80-BF:0000-1FFF) as $7E:0000 */
  unsigned bank = a >> 16 & 0xFF, lo = a & 0xFFFF;
  if ((bank < 0x40 || (bank >= 0x80 && bank < 0xC0)) && lo < 0x2000) return 0x7E0000 | lo;
  if (bank >= 0x80 && bank < 0xC0) return a & 0x7FFFFF;   /* the fast mirror of the system banks */
  return a;
}
static void put(char rw, unsigned a, unsigned d, unsigned pc) {
  if (n < sizeof log / sizeof *log) log[n++] = { a, d, pc, rw }; else lost++;
}
static void onRead(unsigned a, unsigned d, unsigned pc) { unsigned x = norm(a); if (x >= rlo && x < rhi) put('r', x, d, pc); }
static void onWrite(unsigned a, unsigned d, unsigned pc) { unsigned x = norm(a); if (x >= wlo && x < whi) put('w', x, d, pc); }
}
extern "C" void som_watch(char rw, unsigned lo, unsigned hi) {
  if (rw == 'r') { watch::rlo = lo; watch::rhi = hi; dual_rwatch = hi > lo ? watch::onRead : nullptr; }
  else { watch::wlo = lo; watch::whi = hi; dual_wwatch = hi > lo ? watch::onWrite : nullptr; }
}
/* Writes the watch log as lines "r|w ADDR DATA PC" and clears it; returns how many. */
extern "C" int som_watch_dump(FILE *f) {
  for (unsigned i = 0; i < watch::n; i++) fprintf(f, "%c %06x %02x %06x\n", watch::log[i].rw, watch::log[i].addr, watch::log[i].data, watch::log[i].pc);
  int k = (int)watch::n; if (watch::lost) fprintf(f, "lost %u\n", watch::lost);
  watch::n = 0; watch::lost = 0;
  return k;
}

/* ------------------------------------------------------------------ the field in widescreen (docs/widescreen.md) */
#include "somwide.inc"

/* ------------------------------------------------------------------ fixes for the game's frustrations (somfix.inc) */
#include "somfix.inc"

/* ------------------------------------------------------------------ QUALITY OF LIFE, the game changes (somqol.inc, 0.25) */
#include "somqol.inc"
/* ------------------------------------------------------------------ PLAYTEST CODES' game changes (somdev.inc, 0.49) */
#include "somdev.inc"

static void gfxAgain(bool step = false);                   /* GRAPHICS (somgfx.inc): the records again, after a state or a step of REWIND */
/* ------------------------------------------------------------------ REWIND (somrewind.inc) */
#include "somrewind.inc"

/* ------------------------------------------------------------------ GRAPHICS (somgfx.inc, 0.59) */
#include "somgfx.inc"

/* ------------------------------------------------------------------ libretro callbacks */
static void logcb(enum retro_log_level l, const char *f, ...) {
  if (l < RETRO_LOG_WARN) return;
  char b[512]; va_list a; va_start(a, f); vsnprintf(b, sizeof b, f, a); va_end(a);
  som_log(b);
}
static bool env(unsigned cmd, void *data) {
  switch (cmd) {
  case RETRO_ENVIRONMENT_SET_PIXEL_FORMAT: return *(const enum retro_pixel_format *)data == RETRO_PIXEL_FORMAT_XRGB8888;
  case RETRO_ENVIRONMENT_GET_SYSTEM_DIRECTORY: *(const char **)data = sysDir; return true;
  case RETRO_ENVIRONMENT_GET_SAVE_DIRECTORY: *(const char **)data = scratchDir; return true;
  case RETRO_ENVIRONMENT_GET_LOG_INTERFACE: ((struct retro_log_callback *)data)->log = logcb; return true;
  case RETRO_ENVIRONMENT_GET_CAN_DUPE: *(bool *)data = true; return true;
  case RETRO_ENVIRONMENT_GET_VARIABLE: {
    struct retro_variable *v = (struct retro_variable *)data;
    Opt *o = v->key ? findOpt(v->key) : nullptr;
    v->value = o ? o->val : nullptr;
    return o != nullptr;
  }
  case RETRO_ENVIRONMENT_GET_VARIABLE_UPDATE: *(bool *)data = optsDirty != 0; optsDirty = 0; return true;
  case RETRO_ENVIRONMENT_GET_FASTFORWARDING: *(bool *)data = false; return true;
  case RETRO_ENVIRONMENT_GET_INPUT_BITMASKS: return true;
  case RETRO_ENVIRONMENT_SET_GEOMETRY:
  case RETRO_ENVIRONMENT_SET_SYSTEM_AV_INFO: return true;
  default: return false;
  }
}

static void video(const void *d, unsigned w, unsigned h, size_t pitch) {
  if (!d) return;                                        /* a duplicate: keep the last picture */
  if (w > SOM_MAX_W) w = SOM_MAX_W;
  if (h > SOM_MAX_H) h = SOM_MAX_H;
  for (unsigned y = 0; y < h; y++) {
    const uint32_t *row = (const uint32_t *)((const uint8_t *)d + y * pitch);
    uint16_t *o = fb + y * w;
    for (unsigned x = 0; x < w; x++) {
      uint32_t p = row[x];
      o[x] = (uint16_t)(((p >> 8) & 0xF800) | ((p >> 5) & 0x07E0) | ((p >> 3) & 0x001F));
    }
  }
  /* the core's rows are doubled (dual_hx) whenever it draws through its HD renderer at 1x: always, here */
  curHx = dual_hx && w >= 512 ? 2 : 1;
  unsigned gw = w / curHx;
  curWide = (gw > 256 && gw < 512) ? (int)(gw - 256) / 2 : 0;
  wideVideo(w, h);
  flamDraw(w, h);
  fbW = (int)w; fbH = (int)h; fbFresh = 1;
}
static void audio1(int16_t l, int16_t r) { if (an + 2 <= (int)(sizeof abuf / 2)) { abuf[an++] = l; abuf[an++] = r; } }
static size_t audioBatch(const int16_t *d, size_t frames) {
  size_t n = frames * 2, room = sizeof abuf / 2 - an;
  if (n > room) n = room & ~(size_t)1;
  memcpy(abuf + an, d, n * 2); an += (int)n;
  return frames;
}
static void inputPoll(void) {}
/* Port n is player n + 1: bsnes's glue asks a multitap's pads as libretro ports 1-4 (program.cpp pollInputDevices).
 * The game takes up to three players. */
static int16_t inputState(unsigned port, unsigned dev, unsigned idx, unsigned id) {
  (void)idx;
  if ((dev & RETRO_DEVICE_MASK) != RETRO_DEVICE_JOYPAD || port > 3) return 0;
  if (id == RETRO_DEVICE_ID_JOYPAD_MASK) return (int16_t)pads[port];
  return (pads[port] >> id) & 1;
}

/* ------------------------------------------------------------------ API */
extern "C" {

int som_init(const char *sysdir, const char *savedir) {
  static bool once;
  if (once) return 0;
  once = true;
  snprintf(sysDir, sizeof sysDir, "%s", sysdir ? sysdir : ".");
  snprintf(saveDir, sizeof saveDir, "%s", savedir ? savedir : ".");
  snprintf(scratchDir, sizeof scratchDir, "%s/core", saveDir);
  mkdir(scratchDir, 0755);                                 /* bsnes-hd's own .srm lands here, unused */
  retro_set_environment(env);
  retro_set_video_refresh(video);
  retro_set_audio_sample(audio1);
  retro_set_audio_sample_batch(audioBatch);
  retro_set_input_poll(inputPoll);
  retro_set_input_state(inputState);
  retro_init();
  lp::start();
  return 0;
}

/* bsnes-hd saves the battery RAM to its save folder on unload and reads it back at load. The battery save is ours
 * (som_sram_load/save), so its copies are cleared: with no save of our own the game starts blank, as a new cartridge. */
static void clearScratch() {
  DIR *dir = opendir(scratchDir);
  if (!dir) return;
  struct dirent *e;
  while ((e = readdir(dir))) {
    size_t n = strlen(e->d_name);
    if (n > 4 && (!strcmp(e->d_name + n - 4, ".srm") || !strcmp(e->d_name + n - 4, ".rtc"))) {
      char p[1024]; snprintf(p, sizeof p, "%s/%s", scratchDir, e->d_name); unlink(p);
    }
  }
  closedir(dir);
}

static void applyPorts() {
  retro_set_controller_port_device(0, RETRO_DEVICE_JOYPAD);
  /* bsnes's libretro glue: device RETRO_DEVICE_JOYPAD_MULTITAP = RETRO_DEVICE_SUBCLASS(JOYPAD, 0) on port 1 */
  retro_set_controller_port_device(1, multitap ? RETRO_DEVICE_SUBCLASS(RETRO_DEVICE_JOYPAD, 0) : RETRO_DEVICE_JOYPAD);
}

int som_load(const char *path) {
  if (loaded) som_unload();
  rwFree();                                                /* another game: another state size */
  clearScratch();
  applyDual();
  struct retro_game_info gi = { path, nullptr, 0, nullptr };
  if (!retro_load_game(&gi)) return -1;
  applyPorts();
  loaded = true;
  fbW = fbH = 0; fbFresh = 0; an = 0; sramCopyN = 0;
  wideLoad();
  fixLoad();
  qolLoad();
  devLoad();
  return 0;
}

void som_unload(void) {
  if (!loaded) return;
  loaded = false;
  rwFree();
  retro_unload_game();
  clearScratch();
  wideUnload();
}

void som_reset(void) { if (loaded) { retro_reset(); rwClear(); castLoad(); } }
void som_set_pad(unsigned bits) { padIn[0] = bits; }
void som_set_pads(int player, unsigned bits) { if (player >= 0 && player < 4) padIn[player] = bits; }
void som_set_multitap(int on) {
  if ((on != 0) == (multitap != 0)) return;
  multitap = on != 0;
  if (loaded) applyPorts();
}

void som_run(void) {
  if (!loaded) return;
  unsigned p1 = castFrame(padIn[0]);                       /* TAP TO CAST (somfix.inc): its presses while one is made */
  pads[0] = rwStepped ? p1 : alliesFrame(p1);              /* a rewind's frame: no ally brought over in it */
  castSent(pads[0]);
  pads[1] = padIn[1]; pads[2] = padIn[2]; pads[3] = padIn[3];
  ocSync();
  qolBefore();                                             /* FREE RUNNING: is a fight on (somqol.inc, 0.54) */
  retro_run();
  wideAfterFrame();
  missFrame();                                             /* SHOW MISSES (somfix.inc) */
  hpFrame();                                               /* ENEMY HP (somfix.inc, 0.43) */
  chargeFrame();                                           /* CHARGE METER (somfix.inc, 0.56) */
  gfxFrame();                                              /* GRAPHICS' SHADOWS (somgfx.inc, 0.61) */
  aiFrame();                                               /* the AI grid from the page (somfix.inc) */
  qolFrame();                                              /* QUALITY OF LIFE (somqol.inc) */
  devFrame();                                              /* PLAYTEST CODES' EXP and drops (somdev.inc, 0.49) */
  rwTake();                                              /* REWIND (somrewind.inc) */
}

const uint16_t *som_frame(int *w, int *h, int *fresh) {
  *w = fbW; *h = fbH; *fresh = fbFresh; fbFresh = 0;
  return fb;
}
int som_frame_hx(void) { return curHx; }
int som_audio(int16_t *out, int max) {
  int n = an < max ? an : max & ~1;
  memcpy(out, abuf, (size_t)n * 2);
  if (n < an) memmove(abuf, abuf + n, (size_t)(an - n) * 2);
  an -= n;
  return n;
}
double som_fps(void) { struct retro_system_av_info i; retro_get_system_av_info(&i); return i.timing.fps; }
double som_rate(void) { struct retro_system_av_info i; retro_get_system_av_info(&i); return i.timing.sample_rate; }

uint8_t *som_wram(void) { return (uint8_t *)SuperFamicom::dualWram(); }
const uint8_t *som_vram(void) { return (const uint8_t *)SuperFamicom::dualVram(); }
const uint16_t *som_cgram(void) { return SuperFamicom::dualCgram(); }
uint8_t *som_sram(size_t *n) { *n = loaded ? SuperFamicom::dualSramSize() : 0; return *n ? (uint8_t *)SuperFamicom::dualSram() : nullptr; }

int som_peek(unsigned a) {
  if (a < 0x20000) return som_wram()[a];
  size_t n; uint8_t *s = som_sram(&n);
  return s && a - 0x20000 < n ? s[a - 0x20000] : 0;
}
void som_poke(unsigned a, unsigned v) {
  if (a < 0x20000) { som_wram()[a] = (uint8_t)v; return; }
  size_t n; uint8_t *s = som_sram(&n);
  if (s && a - 0x20000 < n) s[a - 0x20000] = (uint8_t)v;
}

int som_read_hex(const char *spec, char *out, int max) {
  static const char hx[] = "0123456789abcdef";
  int o = 0; const char *p = spec; bool first = true;
  while (*p && o < max - 1) {
    if (!first) out[o++] = ',';
    first = false;
    char *end; unsigned long a = strtoul(p, &end, 16), n = 0;
    if (*end == ':') n = strtoul(end + 1, &end, 10);
    if (n > 1024) n = 0;                                   /* as RetroArch.read: a block is at most 1024 bytes */
    if (loaded) for (unsigned long i = 0; i < n && o + 2 < max; i++) {
      int v = som_peek((unsigned)(a + i)); out[o++] = hx[(v >> 4) & 15]; out[o++] = hx[v & 15];
    }
    while (*end && *end != ',') end++;
    p = *end ? end + 1 : end;
  }
  out[o] = 0;
  return o;
}

size_t som_state_size(void) { return loaded ? retro_serialize_size() : 0; }
int som_state_save(void *buf, size_t n) { return loaded && retro_serialize(buf, n) ? 1 : 0; }
int som_state_load(const void *buf, size_t n) {
  if (!loaded || !retro_unserialize(buf, n)) return 0;
  wideAfterLoad();
  missReset();                                             /* the monsters are another moment's */
  aiLoad();
  castLoad();                                              /* a cast being made ends */
  gfxAgain();                                              /* SHADOWS: the feet of the state's last frame (0.62) */
  rwClear();                                               /* REWIND goes back through what was played since */
  return 1;
}

int som_sram_load(const char *path) {
  size_t n; uint8_t *s = som_sram(&n);
  if (!s || !n || n > sizeof sramCopy) return -1;
  FILE *f = fopen(path, "rb");
  if (!f) {
    if (errno != ENOENT) return -2;
    memcpy(sramCopy, s, n);
    sramCopyN = n;
    return 1;
  }
  // Do not touch live RAM or its dirty baseline until the entire file is valid.
  uint8_t *tmp = (uint8_t *)malloc(n);
  bool ok = tmp && fread(tmp, 1, n, f) == n && fgetc(f) == EOF && !ferror(f);
  ok = fclose(f) == 0 && ok;
  if (ok) {
    memcpy(s, tmp, n);
    memcpy(sramCopy, tmp, n);
    sramCopyN = n;
  }
  free(tmp);
  return ok ? 0 : -3;
}
int som_sram_save(const char *path, int force) {
  size_t n; uint8_t *s = som_sram(&n);
  if (!s || n > sizeof sramCopy) return -1;
  if (!force && sramCopyN == n && !memcmp(s, sramCopy, n)) return 0;
  char tmp[600];
  int len = snprintf(tmp, sizeof tmp, "%s.tmp", path);
  if (len < 0 || (size_t)len >= sizeof tmp) return -2;
  FILE *f = fopen(tmp, "wb");
  if (!f) return -2;
  bool ok = fwrite(s, 1, n, f) == n && fflush(f) == 0 && fsync(fileno(f)) == 0;
  ok = fclose(f) == 0 && ok;
  if (!ok) { remove(tmp); return -3; }
  if (rename(tmp, path) != 0) { remove(tmp); return -4; }
  memcpy(sramCopy, s, n); sramCopyN = n;
  return 1;
}

void som_set_option(const char *key, const char *val) {
  bool on = !strcmp(val, "on") || !strcmp(val, "true") || !strcmp(val, "1");
  if (wideOption(key, on)) return;
  if (fixOption(key, val, on)) return;
  if (qolOption(key, on)) return;
  if (devOption(key, val)) return;
  if (rwOption(key, val, on)) return;
  if (gfxOption(key, on)) return;
  if (!strcmp(key, "dual_hx")) { dual_hx = on; return; }               /* tests only: off = bsnes-hd's own 1x output */
  if (!strcmp(key, "dual_wide")) { wantWide = on; applyDual(); return; }
  if (!strcmp(key, "dual_oc")) { wantOc = on; applyDual(); return; }
  if (!strcmp(key, "dual_multitap")) { som_set_multitap(on); return; }
  if (!strcmp(key, "dual_threads")) {                     /* line-drawing workers: "auto" (by the cores) or 0-3 */
    lp::want = !strcmp(val, "auto") ? -1 : atoi(val);
    if (lp::want > 3) lp::want = 3;
    lp::start();
    return;
  }
  setOpt(key, val);
}
const char *som_get_option(const char *key) {
  if (!strcmp(key, "dual_wide")) return wantWide ? "on" : "off";
  if (!strcmp(key, "dual_oc")) return wantOc ? "on" : "off";
  if (!strcmp(key, "dual_hx")) return dual_hx ? "on" : "off";
  if (!strcmp(key, "dual_multitap")) return multitap ? "on" : "off";
  if (!strcmp(key, "dual_allies")) return alliesOn ? "on" : "off";
  if (!strcmp(key, "dual_rewind")) return rwOn ? "on" : "off";
  if (const char *q = qolGet(key)) return q;
  if (const char *q = devGet(key)) return q;
  if (!strcmp(key, "dual_threads")) { static char b[16]; snprintf(b, sizeof b, "%d", lp::active()); return b; }
  Opt *o = findOpt(key);
  return o ? o->val : "";
}
int som_wide(void) { return curWide; }
void som_obj(int i, unsigned *o5) { SuperFamicom::dualObj((unsigned)i, o5); }
void som_line(int y, unsigned *o10) { SuperFamicom::dualLine((unsigned)y, o10); }
void som_io(unsigned *o6) { SuperFamicom::dualIo(o6); }
void som_line_io(int y, unsigned *o6) { SuperFamicom::dualLineIo((unsigned)y, o6); }
void som_bg(int n, unsigned *o) { SuperFamicom::dualBg((unsigned)n, o); }
int som_rom_peek(unsigned off) { unsigned n; uint8_t *r = SuperFamicom::dualRom(&n); return r && off < n ? r[off] : -1; }
/* Tests only (the driver's rompoke: a door's record pointed at another place, to reach it). The app never calls it. */
void som_rom_poke(unsigned off, unsigned v) { unsigned n; uint8_t *r = SuperFamicom::dualRom(&n); if (r && off < n) r[off] = (uint8_t)v; }
unsigned som_pc(void) { return SuperFamicom::dualPc(); }

}  /* extern "C" */
