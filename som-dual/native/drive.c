/* drive.c - Secret of Mana Dual's desktop driver: the app's own somcore (bsnes-hd inside) behind line commands on stdin.
 * From Soul Blazer Dual's, the same commands, so the family's tests carry over:
 *   run N [btns]      N frames with buttons held: U D L R A B X Y E(select) T(start) Q(L) W(R)
 *   tap btn [N]       hold for 2 frames then release for N frames (default 8)
 *   pad P btns        player P's buttons (2-4 need "opt dual_multitap on"), held until changed
 *   shot f.ppm        the last frame (as the app shows it: hires rows doubled, widescreen included)
 *   dump f            WRAM 0x20000 | VRAM 0x10000 | SRAM 0x2000 | CGRAM 0x200
 *   save f / load f   states
 *   srm f             battery save to a file (somcore's writer: .tmp and rename)
 *   srmload f         battery save from a file (as the app does after loading the game)
 *   peek a [n]        bytes at RetroAchievements addresses (0-1FFFF WRAM, 20000+ battery RAM)
 *   poke a v [v...]
 *   frame, echo text, quit
 * and the Dual's own:
 *   opt key value     a core option (dual_wide on/off, dual_oc on/off, or any bsnes_* key)
 *   wide on|off       = opt dual_wide;   oc on|off = opt dual_oc
 *   mem spec          som_read_hex: what the page gets from Native.read
 *   size              "=W H WIDE HX" of the last picture
 *   ppu               TM TS CGWSEL CGADSUB fixed-colour mode
 *   oam               the 128 sprites: x,y,size,character,base size
 *   line Y            line Y as drawn (som_line)
 *   bg N              BG N's registers: tiledata screen size tilesize hofs vofs mode
 *   wideinfo          the widescreen's last picture (somwide.inc)
 *   view              its drawn cameras less memory's: layer 1 x y, layer 2 x y, the map (-1 off the field); the words of
 *                     each layer's ring under the game's screen that differ from its map in memory (-1 not checked), and
 *                     whether each layer's bands came from the copy held (0.27)
 *   linebg Y          line Y's BG1 hofs vofs, BG2 hofs vofs as drawn (0.27)
 *   rompeek off [n]   the ROM as the core holds it (patches show here); rompoke off v [v...] changes it (tests only)
 *   pc                the CPU's program counter
 *   aiset k cell      the page's AI grid tap (somfix.inc); ai: the hook's hero, calls made, cells waiting
 *   cast k f i r      the page's tap to cast (somfix.inc, 0.35): hero k, spirit flag f, spell place i, record r or -1 All;
 *                     caststate: "=state step frames casts why" (0 none, 1 being made, 2 made, 3 given up)
 *   charge            CHARGE METER (somfix.inc, 0.56): "=state shift k,gauge,most,count,level,highest,x,top ..."
 *   hpbars            ENEMY HP (somfix.inc, 0.43): "=state shift k,kind,hp,max,x,y,flags,off ..." as Native.hpBars
 * Replies start with '='.  Usage: drive ROM [SRM]   (SOM_OPTS="key=value;..." sets options before loading)
 */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "somcore.h"
void som_watch(char rw, unsigned lo, unsigned hi);   /* somcore.cpp: memory watches (DUAL_TRACE builds) */
int som_watch_dump(FILE *f);
int som_cull_set(void);                              /* somwide.inc: the sprite cull's shift, 0x7FFF original */
void som_frame_info(int *out4);
void som_sky_info(int *out4); int som_sky_piece(int i, int *out3);     /* somwide.inc (0.71, tests): the compass and the Fortress in the sides: whose numbers fit, the game's pieces, letters and others added; each: x, y, tile word */
void som_flam_info(int *out4);                       /* somwide.inc (0.69, tests): Flammie over the field: way, px flown, 1 drawn here (2 past the scene's end), a column that wasn't his */
void som_wide_view(int *out9);                       /* somwide.inc (0.27, tests): the drawn cameras less memory's, the held map */
void som_line_bg(int y, unsigned *out4);             /* line y's BG1 and BG2 scrolls as drawn */
int som_ally_warps(void);                             /* somfix.inc */
int som_tether(void);
int som_gather(int most);

void som_log(const char *m) { fprintf(stderr, "[core] %s\n", m); }

static long frames;
static unsigned pad;

static unsigned btns(const char *s) {
  unsigned m = 0;
  for (; s && *s; s++) switch (*s) {
    case 'B': m |= 1 << 0; break;  case 'Y': m |= 1 << 1; break;  case 'E': m |= 1 << 2; break;  case 'T': m |= 1 << 3; break;
    case 'U': m |= 1 << 4; break;  case 'D': m |= 1 << 5; break;  case 'L': m |= 1 << 6; break;  case 'R': m |= 1 << 7; break;
    case 'A': m |= 1 << 8; break;  case 'X': m |= 1 << 9; break;  case 'Q': m |= 1 << 10; break; case 'W': m |= 1 << 11; break;
  }
  return m;
}
static void runf(long n) { for (long i = 0; i < n; i++) { som_set_pad(pad); som_run(); frames++; } }

static int writefile(const char *fn, const void *d, size_t n) { FILE *f = fopen(fn, "wb"); if (!f) return 0; fwrite(d, 1, n, f); fclose(f); return 1; }
static void *readfile(const char *fn, size_t *n) {
  FILE *f = fopen(fn, "rb"); if (!f) return NULL;
  fseek(f, 0, SEEK_END); *n = (size_t)ftell(f); fseek(f, 0, SEEK_SET);
  void *d = malloc(*n ? *n : 1); if (fread(d, 1, *n, f) != *n) { fclose(f); free(d); return NULL; }
  fclose(f); return d;
}

int main(int argc, char **argv) {
  if (argc < 2) { fprintf(stderr, "drive ROM [SRM]\n"); return 1; }
  const char *wd = getenv("SOM_SAVEDIR");
  som_init(".", wd ? wd : ".");
  const char *eo = getenv("SOM_OPTS");
  if (eo) {
    char buf[4096]; snprintf(buf, sizeof buf, "%s", eo);
    for (char *t = strtok(buf, ";"); t; t = strtok(NULL, ";")) { char *e = strchr(t, '='); if (e) { *e = 0; som_set_option(t, e + 1); } }
  }
  if (som_load(argv[1]) != 0) { fprintf(stderr, "load failed\n"); return 1; }
  if (argc > 2) fprintf(stderr, "srm load: %d\n", som_sram_load(argv[2]));
  char line[4096];
  setvbuf(stdout, NULL, _IOLBF, 0);
  while (fgets(line, sizeof line, stdin)) {
    char c[64] = "", a1[1024] = "", a2[1024] = "";
    int n = sscanf(line, "%63s %1023s %1023s", c, a1, a2);
    if (n < 1) continue;
    /* one-file commands take the rest of the line: a path with a space split by %s once wrote to a cut-off path */
    if (!strcmp(c, "shot") || !strcmp(c, "dump") || !strcmp(c, "save") || !strcmp(c, "load") || !strcmp(c, "srm") || !strcmp(c, "srmload")
        || !strcmp(c, "watchlog") || !strcmp(c, "gfx")) {
      char *p = line + strlen(c); while (*p == ' ') p++;
      size_t L = strlen(p); while (L && (p[L - 1] == '\n' || p[L - 1] == '\r')) p[--L] = 0;
      snprintf(a1, sizeof a1, "%s", p);
    }
    if (!strcmp(c, "run")) { pad = btns(n > 2 ? a2 : ""); runf(atol(a1)); pad = 0; }
    else if (!strcmp(c, "tap")) { pad = btns(a1); runf(2); pad = 0; runf(n > 2 ? atol(a2) : 8); }
    else if (!strcmp(c, "pad")) som_set_pads(atoi(a1) - 1, btns(n > 2 ? a2 : ""));
    else if (!strcmp(c, "shot")) {
      int w, h, fr; const uint16_t *fb = som_frame(&w, &h, &fr);
      FILE *f = fopen(a1, "wb");
      if (f && w > 0) {
        fprintf(f, "P6\n%d %d\n255\n", w, h);
        for (int i = 0; i < w * h; i++) {
          uint16_t p = fb[i]; unsigned char o[3] = { (unsigned char)(((p >> 11) & 31) * 255 / 31), (unsigned char)(((p >> 5) & 63) * 255 / 63), (unsigned char)((p & 31) * 255 / 31) };
          fwrite(o, 1, 3, f);
        }
      }
      if (f) fclose(f);
    }
    /* gfx f: GRAPHICS (somgfx.inc, 0.59; "opt dual_gfx on" first): the packet the app's renderer gets, less its spells' lights, then the
       picture as the app gets it (RGB565), then (0.66) those lights, which the packet has right behind the classes: they went last here so
       that the picture is still where it was; "=bytes of the packet, width, height, flags, map, x, y, focus, light" */
    else if (!strcmp(c, "gfx")) {
      static uint8_t pk[128 + SOM_MAX_W / 2 * 240 + 64];
      int w, h, fr, n = som_gfx(pk, sizeof pk); const uint16_t *fb = som_frame(&w, &h, &fr);
      const int32_t *o = (const int32_t *)pk; size_t cl = n ? 128 + (size_t)o[1] * o[2] : 0;
      if (n) { FILE *f = fopen(a1, "wb"); if (f) { fwrite(pk, 1, cl, f); fwrite(fb, 2, (size_t)w * h, f); fwrite(pk + cl, 1, (size_t)n - cl, f); fclose(f); } }
      printf("=%d %d %d %d %d %d %d %d %d\n", n, w, h, n ? o[3] : 0, n ? o[4] : 0, n ? o[5] : 0, n ? o[6] : 0, n ? o[7] : 0, n ? o[8] : 0);
    }
    else if (!strcmp(c, "dump")) {
      FILE *f = fopen(a1, "wb");
      if (f) {
        static uint8_t z[0x20000];
        size_t sn; uint8_t *s = som_sram(&sn);
        fwrite(som_wram(), 1, 0x20000, f);
        fwrite(som_vram() ? som_vram() : z, 1, 0x10000, f);
        if (s && sn >= 0x2000) fwrite(s, 1, 0x2000, f); else fwrite(z, 1, 0x2000, f);
        fwrite(som_cgram() ? (const void *)som_cgram() : (const void *)z, 1, 0x200, f);
        fclose(f);
      }
    }
    else if (!strcmp(c, "save")) {
      size_t sz = som_state_size(); void *b = malloc(sz ? sz : 1);
      if (sz && som_state_save(b, sz)) writefile(a1, b, sz); else printf("=save failed\n");
      free(b);
    }
    else if (!strcmp(c, "load")) {
      size_t sz; void *b = readfile(a1, &sz);
      if (!b || !som_state_load(b, sz)) printf("=load failed\n");
      free(b);
    }
    /* rw N: REWIND's steps as the app makes them (one state back, then a frame with no buttons); "=last back" */
    else if (!strcmp(c, "rw")) {
      long k = n > 1 ? atol(a1) : 1; int r = -1, back = 0;
      for (long i = 0; i < k; i++) { r = som_rewind_step(); if (r < 0) break; if (r > 0) back++; som_set_pad(0); som_run(); }
      printf("=%d %d\n", r, back);
    }
    else if (!strcmp(c, "rwinfo")) { int m[8]; som_rewind_info(m); printf("=%d %d %d %d %d %d %d %d\n", m[0], m[1], m[2], m[3], m[4], m[5], m[6], m[7]); }
    else if (!strcmp(c, "srm")) printf("=%d\n", som_sram_save(a1, 1));
    else if (!strcmp(c, "srmload")) printf("=%d\n", som_sram_load(a1));
    else if (!strcmp(c, "peek")) {
      long a = strtol(a1, NULL, 16), k = n > 2 ? strtol(a2, NULL, 10) : 1;
      printf("="); for (long i = 0; i < k; i++) printf("%02x", som_peek((unsigned)(a + i))); printf("\n");
    }
    else if (!strcmp(c, "poke")) {
      long a = strtol(a1, NULL, 16);
      char *p = line + strlen(c); while (*p == ' ') p++;
      p += strlen(a1);
      char *e; long v;
      while ((v = strtol(p, &e, 16)), e != p) { som_poke((unsigned)a++, (unsigned)v); p = e; }
    }
    else if (!strcmp(c, "opt")) {                              /* the value is the rest of the line: some have spaces */
      char *p = line + 3; while (*p == ' ') p++; p += strlen(a1); while (*p == ' ') p++;
      size_t L = strlen(p); while (L && (p[L - 1] == '\n' || p[L - 1] == '\r')) p[--L] = 0;
      som_set_option(a1, p);
    }
    else if (!strcmp(c, "getopt")) printf("=%s\n", som_get_option(a1));   /* getopt key: an option's value now */
    else if (!strcmp(c, "wide")) som_set_option("dual_wide", a1);
    else if (!strcmp(c, "oc")) som_set_option("dual_oc", a1);
    else if (!strcmp(c, "mem")) { static char out[1 << 17]; som_read_hex(a1, out, sizeof out); printf("=%s\n", out); }
    else if (!strcmp(c, "size")) { int w, h, fr; som_frame(&w, &h, &fr); printf("=%d %d %d %d\n", w, h, som_wide(), som_frame_hx()); }
    else if (!strcmp(c, "wideinfo")) { int m[8]; som_wide_info(m); printf("=%d %d %d %d %d %d %d %d\n", m[0], m[1], m[2], m[3], m[4], m[5], m[6], m[7]); }
    else if (!strcmp(c, "ppu")) { unsigned o[6]; som_io(o); printf("=%u %u %u %u %u %u\n", o[0], o[1], o[2], o[3], o[4], o[5]); }
    else if (!strcmp(c, "lineio")) { unsigned o[6]; som_line_io(atoi(a1), o); printf("=%u %u %u %u %u %u\n", o[0], o[1], o[2], o[3], o[4], o[5]); }
    else if (!strcmp(c, "oam")) { printf("="); for (int i = 0; i < 128; i++) { unsigned o[5]; som_obj(i, o); printf("%u,%u,%u,%u,%u ", o[0], o[1], o[2], o[3], o[4]); } printf("\n"); }
    else if (!strcmp(c, "line")) { unsigned o[10]; som_line(atoi(a1), o); printf("=%u %u %u %u %u %u %u %u %u %u\n", o[0], o[1], o[2], o[3], o[4], o[5], o[6], o[7], o[8], o[9]); }
    else if (!strcmp(c, "bg")) { unsigned o[7]; som_bg(atoi(a1), o); printf("=%u %u %u %u %u %u %u\n", o[0], o[1], o[2], o[3], o[4], o[5], o[6]); }
    else if (!strcmp(c, "rompeek")) {
      long a = strtol(a1, NULL, 16), k = n > 2 ? strtol(a2, NULL, 10) : 1;
      printf("="); for (long i = 0; i < k; i++) printf("%02x", som_rom_peek((unsigned)(a + i)) & 255); printf("\n");
    }
    else if (!strcmp(c, "rompoke")) {                          /* rompoke off v [v...]: tests only, the ROM in memory */
      long a = strtol(a1, NULL, 16);
      char *p = line + strlen(c); while (*p == ' ') p++;
      p += strlen(a1);
      char *e; long v;
      while ((v = strtol(p, &e, 16)), e != p) { som_rom_poke((unsigned)a++, (unsigned)v); p = e; }
    }
    else if (!strcmp(c, "pc")) printf("=%06x\n", som_pc());
    else if (!strcmp(c, "cull")) printf("=%d\n", som_cull_set());
    else if (!strcmp(c, "allies")) printf("=%d %d %d %d\n", som_ally_warps(), som_tether(), som_gather(0), som_gather(1));   /* gathering scenes: ended by the core, longest still */
    else if (!strcmp(c, "aiset")) printf("=%d\n", som_ai_set(atoi(a1), atoi(a2)));   /* aiset k cell: the page's tap */
    else if (!strcmp(c, "ai")) { int o[5]; som_ai_state(o); printf("=%d %d %d %d %d\n", o[0], o[1], o[2], o[3], o[4]); }
    else if (!strcmp(c, "cast")) {                             /* cast k flag place rec: the page's tap to cast (-1 All) */
      int k = -1, f = -1, i = -1, r = -1; sscanf(line, "%*s %d %d %d %d", &k, &f, &i, &r);
      printf("=%d\n", som_cast_start(k, f, i, r));
    }
    else if (!strcmp(c, "caststate")) { int o[4]; const char *why = som_cast_info(o); printf("=%d %d %d %d %s\n", o[0], o[1], o[2], o[3], why); }
    else if (!strcmp(c, "misses")) {                           /* misses [within]: SHOW MISSES' events, "seq,k,kind,ago ..." */
      int o[64], k = som_misses(o, 16, n > 1 ? atoi(a1) : 600);
      printf("="); for (int i = 0; i < k; i++) printf("%d,%d,%d,%d ", o[i * 4], o[i * 4 + 1], o[i * 4 + 2], o[i * 4 + 3]); printf("\n");
    }
    else if (!strcmp(c, "hpbars")) {                           /* ENEMY HP (0.43): "=state shift k,kind,hp,max,x,y,flags,off ..." */
      int o[1 + 12 * 8], k = som_hp_bars(o, 12);
      printf("=%d %d", o[0], som_sprite_shift());
      for (int i = 0; i < k; i++) { int *r = o + 1 + i * 8; printf(" %d,%d,%d,%d,%d,%d,%d,%d", r[0], r[1], r[2], r[3], r[4], r[5], r[6], r[7]); }
      printf("\n");
    }
    else if (!strcmp(c, "charge")) {                           /* CHARGE METER (0.56): as Native.charge, the state and shift first */
      int h[1 + 12 * 8], o[3 * 8], k = som_charge(o, 3); som_hp_bars(h, 12);
      printf("=%d %d", h[0], som_sprite_shift());
      for (int i = 0; i < k; i++) { int *r = o + i * 8; printf(" %d,%d,%d,%d,%d,%d,%d,%d", r[0], r[1], r[2], r[3], r[4], r[5], r[6], r[7]); }
      printf("\n");
    }
    else if (!strcmp(c, "flam")) { int m[4]; som_flam_info(m); printf("=%d %d %d %d\n", m[0], m[1], m[2], m[3]); }
    else if (!strcmp(c, "skyobj")) {                       /* skyobj: "=fit own letters fortress | x,y,tile ..." */
      int m[4], q[3]; som_sky_info(m); printf("=%d %d %d %d |", m[0], m[1], m[2], m[3]);
      for (int i = 0; som_sky_piece(i, q); i++) printf(" %d,%d,%d", q[0], q[1], q[2]);
      printf("\n");
    }
    else if (!strcmp(c, "sides")) { int m[4]; som_frame_info(m); printf("=%d %d %d %d\n", m[0], m[1], m[2], m[3]); }
    else if (!strcmp(c, "view")) { int m[9]; som_wide_view(m); printf("=%d %d %d %d %d %d %d %d %d\n", m[0], m[1], m[2], m[3], m[4], m[5], m[6], m[7], m[8]); }
    else if (!strcmp(c, "linebg")) { unsigned o[4]; som_line_bg(atoi(a1), o); printf("=%u %u %u %u\n", o[0], o[1], o[2], o[3]); }
    else if (!strcmp(c, "watch")) {                            /* watch r|w LO HI (24-bit hex; WRAM as 7E/7F), or watch r|w off */
      char a3[64] = ""; sscanf(line, "%*s %*s %*s %63s", a3);
      unsigned lo = !strcmp(a2, "off") ? 0 : (unsigned)strtoul(a2, NULL, 16), hi = !strcmp(a2, "off") ? 0 : (unsigned)strtoul(a3, NULL, 16);
      som_watch(a1[0], lo, hi);
    }
    else if (!strcmp(c, "watchlog")) { FILE *f = fopen(a1, "w"); int k = f ? som_watch_dump(f) : -1; if (f) fclose(f); printf("=%d\n", k); }
    else if (!strcmp(c, "frame")) printf("=%ld\n", frames);
    else if (!strcmp(c, "echo")) printf("=%s", line + 5);
    else if (!strcmp(c, "quit")) break;
    fflush(stdout);
  }
  som_unload();
  return 0;
}
