/* somrewind.inc - REWIND (Dual 0.23; the user: "Build rewind and combo"). Included by somcore.cpp.
 *
 * After every frame (dual_rewind_every) the core's state is taken as bsnes's own rewind and run-ahead take it, without
 * running the emulation to a sync point (retro_dual_quick_save, bsnes-dual.patch: the threads' stacks as they stand, good
 * only within this process). Only the newest state is kept whole; for each older one the history keeps what turns the
 * state after it back into it: the bytes that differ, XORed, with the runs that don't as lengths (a frame changes a few
 * KB of the state's half MB). The oldest go once the history passes dual_rewind_mb.
 *
 * som_rewind_step() takes the state one step back and loads it; the frontend then runs one frame with no buttons held
 * to draw it, and no state is taken after that frame. So the picture goes back a frame a step (dual_rewind_every
 * frames), and play goes on from wherever the button is let go.
 *
 * A load (a slot, CONTINUE, a quick load), a reset, the ROM going and the option off clear the history: it goes back
 * through what was played since. Each step does what a load does to the frontend's own state (wideAfterLoad, the misses
 * forgotten, aiLoad: a tap waiting is dropped and the AI hook's ROM bytes put back; castLoad: a cast being made ends,
 * given up). The game's battery RAM is in the
 * state, so going back past a save in the game takes that save back too, as loading an older state does. */
#include <deque>
#include <vector>
#include <time.h>

extern "C" RETRO_API size_t retro_dual_quick_size();
extern "C" RETRO_API bool retro_dual_quick_save(void *data, size_t size);

static bool rwOn;                                  /* dual_rewind (the app sets it from REWIND; off until then) */
static size_t rwBudget = (size_t)32 << 20;         /* dual_rewind_mb: about 2.5 minutes at 3.6-3.8 KB a frame (the PC) */
static int rwEvery = 1;                            /* dual_rewind_every: frames between states, 1-4 */
static size_t rwSize;                              /* a state's size, 0 until the first is taken */
static uint8_t *rwCur, *rwNew;                     /* the newest state kept whole; the one being taken */
static bool rwHave;                                /* rwCur holds a state */
static std::deque<std::vector<uint8_t>> rwBack;    /* oldest first: each turns the state after it back into it */
static std::vector<uint8_t> rwScratch;
static size_t rwBytes;                             /* the history's bytes */
static int rwCount;                                /* frames since the last state taken */
static bool rwStepped;                             /* this frame was run from a state stepped back to */
static int rwUs, rwUsSum, rwUsN, rwUsMean;         /* the time to take one (tests, SHOW FPS) */

static void rwClear() {
  rwBack.clear(); rwBack.shrink_to_fit();
  rwBytes = 0; rwHave = false; rwCount = 0; rwStepped = false;
}
static void rwFree() {
  rwClear();
  free(rwCur); free(rwNew); rwCur = rwNew = nullptr; rwSize = 0;
  std::vector<uint8_t>().swap(rwScratch);
}

static inline void rwPut(std::vector<uint8_t> &o, size_t v) { while (v >= 128) { o.push_back((uint8_t)(v | 128)); v >>= 7; } o.push_back((uint8_t)v); }
static inline size_t rwGet(const uint8_t *&p) { size_t v = 0; int s = 0; uint8_t b; do { b = *p++; v |= (size_t)(b & 127) << s; s += 7; } while (b & 128); return v; }

/* o = the bytes of a and b that differ, XORed, as (bytes alike before, bytes in the run, the run) until the end; a run
 * ends at 8 bytes alike in a row. */
static void rwEncode(const uint8_t *a, const uint8_t *b, size_t n, std::vector<uint8_t> &o) {
  o.clear();
  size_t i = 0;
  while (i < n) {
    size_t z = i;
    while (z + 8 <= n) { uint64_t x, y; memcpy(&x, a + z, 8); memcpy(&y, b + z, 8); if (x != y) break; z += 8; }
    while (z < n && a[z] == b[z]) z++;
    if (z == n) break;
    size_t e = z + 1, same = 0;
    for (; e < n; e++) {
      if (a[e] != b[e]) same = 0;
      else if (++same == 8) { e -= 7; break; }
    }
    rwPut(o, z - i); rwPut(o, e - z);
    size_t at = o.size(); o.resize(at + (e - z));
    uint8_t *w = o.data() + at;
    for (size_t k = z; k < e; k++) *w++ = a[k] ^ b[k];
    i = e;
  }
}
static void rwApply(uint8_t *s, const std::vector<uint8_t> &d) {
  const uint8_t *p = d.data(), *end = p + d.size();
  size_t i = 0;
  while (p < end) {
    i += rwGet(p);
    size_t l = rwGet(p);
    for (size_t k = 0; k < l; k++) s[i + k] ^= p[k];
    p += l; i += l;
  }
}

/* After every frame som_run runs. */
static void rwTake() {
  if (!rwOn || !loaded) return;
  if (rwStepped) { rwStepped = false; rwCount = 0; return; }
  if (++rwCount < rwEvery) return;
  rwCount = 0;
  struct timespec t0, t1; clock_gettime(CLOCK_MONOTONIC, &t0);
  if (!rwSize) {
    size_t n = retro_dual_quick_size();
    if (!n) return;
    rwCur = (uint8_t *)malloc(n); rwNew = (uint8_t *)malloc(n);
    if (!rwCur || !rwNew) { free(rwCur); free(rwNew); rwCur = rwNew = nullptr; return; }
    rwSize = n; rwHave = false;
  }
  if (!retro_dual_quick_save(rwNew, rwSize)) return;
  if (rwHave) {
    rwEncode(rwNew, rwCur, rwSize, rwScratch);
    rwBack.emplace_back(rwScratch.begin(), rwScratch.end());
    rwBytes += rwScratch.size();
    while (rwBytes > rwBudget && !rwBack.empty()) { rwBytes -= rwBack.front().size(); rwBack.pop_front(); }
  }
  uint8_t *t = rwCur; rwCur = rwNew; rwNew = t;
  rwHave = true;
  clock_gettime(CLOCK_MONOTONIC, &t1);
  rwUs = (int)((t1.tv_sec - t0.tv_sec) * 1000000 + (t1.tv_nsec - t0.tv_nsec) / 1000);
  rwUsSum += rwUs; if (++rwUsN == 60) { rwUsMean = rwUsSum / 60; rwUsSum = 0; rwUsN = 0; }
}

static bool rwOption(const char *key, const char *val, bool on) {
  if (!strcmp(key, "dual_rewind")) { if (rwOn != on) { rwOn = on; rwFree(); } return true; }
  if (!strcmp(key, "dual_rewind_mb")) { int v = atoi(val); if (v < 4) v = 4; if (v > 512) v = 512; rwBudget = (size_t)v << 20; return true; }
  if (!strcmp(key, "dual_rewind_every")) { int v = atoi(val); rwEvery = v < 1 ? 1 : v > 4 ? 4 : v; return true; }
  return false;
}

extern "C" {
/* One step back: the state before the newest loaded (the oldest again once there's none older). 1 = stepped back,
 * 0 = at the oldest, -1 = nothing kept (REWIND off, or no frame run since a load). Run one frame after it to draw it. */
int som_rewind_step(void) {
  if (!rwOn || !loaded || !rwHave) return -1;
  int r = 0;
  if (!rwBack.empty()) {
    rwApply(rwCur, rwBack.back());
    rwBytes -= rwBack.back().size(); rwBack.pop_back();
    r = 1;
  }
  if (!retro_unserialize(rwCur, rwSize)) { rwClear(); return -1; }
  wideAfterLoad();
  missReset();
  aiLoad();
  castLoad();                                      /* TAP TO CAST: a cast being made ends (somfix.inc) */
  gfxAgain(true);                                  /* GRAPHICS' SHADOWS: the feet of this state (somgfx.inc, 0.62) */
  rwStepped = true; rwCount = 0;
  return r;
}
/* Tests and SHOW FPS: states held (the newest whole counts), history KB, a state's bytes, the last take's us, the mean
 * over 60 takes, the mean step's bytes, the budget's MB, on. */
void som_rewind_info(int *o8) {
  size_t n = rwBack.size();
  o8[0] = (int)(n + (rwHave ? 1 : 0)); o8[1] = (int)(rwBytes >> 10); o8[2] = (int)rwSize; o8[3] = rwUs; o8[4] = rwUsMean;
  o8[5] = n ? (int)(rwBytes / n) : 0; o8[6] = (int)(rwBudget >> 20); o8[7] = rwOn ? 1 : 0;
}
}
