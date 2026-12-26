/* somcore.h - Secret of Mana Dual's frontend over bsnes-hd's libretro core (linked in statically). Shared by the Android
 * library (somjni.c) and the desktop driver (drive.c), so the tests run the app's own code. */
#pragma once
#include <stdint.h>
#include <stddef.h>
#ifdef __cplusplus
extern "C" {
#endif
void som_log(const char *msg);                   /* provided by the frontend */
int som_init(const char *sysdir, const char *savedir);  /* once a process */
int som_load(const char *rom_path);              /* 0 = OK. A headerless 2 MB Secret of Mana (USA) */
void som_unload(void);
void som_reset(void);
void som_set_pad(unsigned bits);                 /* player 1: libretro joypad bits (RETRO_DEVICE_ID_JOYPAD_*) */
void som_set_pads(int player, unsigned bits);    /* players 1-4 as 0-3 (2-4 need the multitap on) */
void som_set_multitap(int on);                   /* port 2 a multitap: the game's three-player play */
void som_run(void);
const uint16_t *som_frame(int *w, int *h, int *fresh);  /* RGB565, the last picture; fresh once per new one */
int som_frame_hx(void);                          /* the last picture's columns per game pixel: 2 with dual_hx */
int som_audio(int16_t *out, int max);            /* interleaved stereo shorts since the last call */
double som_fps(void);
double som_rate(void);
uint8_t *som_wram(void);                         /* 0x20000 bytes, $7E0000-$7FFFFF */
const uint8_t *som_vram(void);                   /* 0x10000 bytes */
const uint16_t *som_cgram(void);                 /* 256 colours */
uint8_t *som_sram(size_t *n);                    /* battery RAM, 8 KB */
int som_peek(unsigned a);                        /* RetroAchievements address: 0-1FFFF WRAM, 20000+ battery RAM */
void som_poke(unsigned a, unsigned v);
/* "addr:len,addr:len" (hex RA address, decimal length) -> the bytes as hex, blocks separated by commas: the reply
 * format of the Link's RetroArch.read(), so the page reads the Dual as it reads RetroArch. Returns the length. */
int som_read_hex(const char *spec, char *out, int max);
size_t som_state_size(void);
int som_state_save(void *buf, size_t n);         /* 1 = OK */
int som_state_load(const void *buf, size_t n);   /* 1 = OK */
int som_sram_load(const char *path);             /* after som_load; 0 = loaded, 1 = no file, <0 error */
int som_sram_save(const char *path, int force);  /* writes when changed (or force): 1 written, 0 unchanged, <0 error */
/* Core options. Frontend keys: dual_wide on/off (16:9 with the HUD and windows kept 4:3), dual_oc on/off (NO SLOWDOWN:
 * the CPU at 200%), dual_multitap, dual_threads; dual_hx (tests); QUALITY OF LIFE (0.25, somqol.inc, off by default):
 * dual_qol_swing, dual_qol_aim, dual_qol_ring, dual_qol_chest; 0.54: dual_qol_mp, dual_qol_magic, dual_qol_run, dual_qol_fix. Any other key goes to bsnes-hd as it is. */
void som_set_option(const char *key, const char *val);
const char *som_get_option(const char *key);
int som_wide(void);                              /* game pixels added each side of the 256-px picture, 0 when off */
void som_bg(int n, unsigned *out7);              /* BG n's tiledata, screen address, size, tilesize, hofs, vofs, mode */
int som_rom_peek(unsigned off);                  /* the ROM as the core holds it (patched), file offset */
void som_rom_poke(unsigned off, unsigned v);     /* tests only: change the ROM in memory */
unsigned som_pc(void);                           /* the CPU's program counter, bank << 16 | address */
void som_obj(int i, unsigned *o5);               /* sprite i: x (9 bits), y, size, character, base size (tests) */
void som_line(int y, unsigned *o10);             /* line y as drawn: windows, BG1 and BG2's window switches, TM bits, scrolls,
                                                    brightness | blanked << 4 (tests) */
void som_io(unsigned *o6);                       /* TM, TS, CGWSEL, CGADSUB, fixed colour, mode (tests) */
void som_line_io(int y, unsigned *o6);           /* the same six as line y was drawn (the field's, under the HUD's HDMA):
                                                    the Link page's MAP draws the layers and their colour maths as the PPU */
void som_wide_info(int *out8);                   /* the widescreen's last picture (tests; see somwide.inc) */
int som_ai_set(int k, int cell);                /* the AI grid from the page (somfix.inc): hero k to cell 0-15; 1 = taken */
void som_ai_state(int *o);                      /* tests: the hero the hook is in for (-1 none, -2 not this ROM), calls made, cells waiting */
int som_cast_start(int k, int flag, int place, int rec); /* TAP TO CAST (somfix.inc, 0.35): hero k's spell at place on
                                                    spirit flag's ring, on record rec or -1 All, made by presses; 1 = taken */
int som_cast_state(void);                       /* the last cast taken: 0 none, 1 being made, 2 made, 3 given up */
const char *som_cast_info(int *o4);             /* tests: state, step, frames, casts taken; returns why it gave up */
int som_misses(int *out, int max, int within);   /* SHOW MISSES (somfix.inc): hits that did nothing in the last 'within'
                                                    frames, newest first: seq, monster slot k, its kind, frames ago */
int som_hp_bars(int *out, int max);              /* ENEMY HP (somfix.inc, 0.43): the last frame's state, then 8 ints a
                                                    monster: k, kind, HP, max, x, y, flags, 0; returns how many */
int som_charge(int *out, int max);               /* CHARGE METER (somfix.inc, 0.56): 8 ints a hero a person plays: k, gauge,
                                                    its most, count, level, highest level, x, the sprite's top */
int som_sprite_shift(void);                      /* the last frame's sprite shift at a map's edge (sprites at x - this) */
int som_rewind_step(void);                      /* REWIND (somrewind.inc, dual_rewind on): one state back, loaded; run a
                                                    frame after it to draw it. 1 back, 0 at the oldest, -1 nothing kept */
void som_rewind_info(int *o8);                   /* states held, KB, a state's bytes, the last take's us, the mean us, the
                                                    mean step's bytes, the budget MB, on */
int som_gfx(uint8_t *out, size_t max);            /* GRAPHICS (somgfx.inc, 0.59; dual_gfx on): the last picture's packet for the
                                                    effects, 32 ints and a class a game pixel; its bytes, 0 if there's none */
#define SOM_MAX_W 1024
#define SOM_MAX_H 480
#ifdef __cplusplus
}
#endif
