package com.jack.somdual;

import java.nio.ByteBuffer;

/** JNI entry points into libsomdual.so: bsnes-hd's libretro core linked in statically, + native/somcore.cpp and somjni.c. */
public final class Native {
    static { System.loadLibrary("somdual"); }
    private Native() {}
    public static native int init(String sysDir, String saveDir);
    /** 0 = OK. A headerless Secret of Mana (USA). */
    public static native int load(String romPath);
    public static native void unload();
    public static native void reset();
    public static native double fps();
    public static native double rate();
    /** dual_wide on/off (16:9, the HUD 4:3, sprites in the sides), dual_oc on/off (NO SLOWDOWN), dual_allies on/off (ALLIES KEEP UP),
     *  dual_multitap, or any bsnes_* option. */
    public static native void setOption(String key, String value);
    /** Runs one frame; returns (w << 16 | h) when a new picture (RGB565) was copied into dst. */
    public static native int runFrame(int pad, ByteBuffer dst);
    /** GRAPHICS (0.59; dual_gfx on, native/somgfx.inc): what each pixel of the last picture is, for the effects: 32 ints
     *  (GfxRenderer reads them), a byte a game pixel, then (0.66) an int a spell's light, head[3] bits 24-26 of them. Returns its
     *  bytes, or 0 where there is none. */
    public static native int gfx(ByteBuffer out);
    /** Players 2-4's buttons, for the frames that follow (the game's multitap play; somcore turns its multitap on). */
    public static native void setPads(int p2, int p3, int p4);
    /** Widest picture: (256 + both widescreen bands) x 2 (rows doubled for the game's hires text), by 224 lines (somcore.h SOM_MAX_W x SOM_MAX_H). */
    public static final int MAX_PIC_BYTES = 1024 * 480 * 2;
    public static native int audio(short[] out);
    /** len bytes of the game's video memory from off into out (the Link page's map); returns how many. */
    public static native int vram(int off, byte[] out);
    /** The screens and colour maths as line y was drawn: TM TS CGWSEL CGADSUB fixed mode (the Link page's MAP). */
    public static native String lineIo(int y);
    /** RetroAchievements address: 0-1FFFF WRAM ($7E0000-$7FFFFF), 20000 up battery RAM. */
    public static native int peek(int addr);
    public static native void poke(int addr, int value);
    /** "300:16,1b88:2" -> "hex,hex": the Link's RetroArch.read() format, read from WRAM directly. */
    public static native String read(String spec);
    /** Pixels each side of the 256-px picture in the last frame, 0 without widescreen. */
    public static native int wide();
    /** SHOW MISSES (dual_misses; native/somfix.inc): hits on monsters that did nothing in the last 'within' frames, newest
     *  first, 4 ints each in out (seq, slot k 3-14, kind, frames ago); returns how many. */
    public static native int misses(int[] out, int within);
    /** ENEMY HP (0.43; native/somfix.inc hpFrame): the last frame's state in out[0] (bit 0 the player's hands, bit 1 the
     *  ring open), then 8 ints a monster: slot k, kind, HP, max HP, x (its feet, on the game's 256, less the sprite
     *  shift), y (its sprite's top, held), flags (bit 0 a boss, bit 1 placed), 0. Returns how many (at most 12). */
    public static native int hpBars(int[] out);
    /** CHARGE METER (0.56; native/somfix.inc chargeFrame): 8 ints a hero a person plays: k, the gauge (0 = 100%), the most
     *  it stood at, the count to the next level (0-44), the level, the highest, x (the feet, on the game's 256, less the
     *  sprite shift), y (the sprite's top). Returns how many (at most 3). Only reads. */
    public static native int charge(int[] out);
    /** The last frame's sprite shift at a map's edge: the patch draws sprites x - this (0.43; MISS was placed without it). */
    public static native int spriteShift();
    /** The AI grid from the page (0.21): hero k (0 boy, 1 girl, 2 sprite) to cell 0-15, made as the game's ACT. screen
     *  makes it, at the next frame end in the player's hands (native/somfix.inc). 1 = taken. */
    public static native int aiSet(int k, int cell);
    /** TAP TO CAST (0.35): hero k's spell at place (0-2) on the ring of the spirit with flag (0-7), on the record rec
     *  ($E000 + $200 n) or -1 for All, made by the core as presses of player 1's buttons from the next frame, each checked
     *  against the ring (native/somfix.inc). 1 = taken; 0 = not now (a cast being made, the ring open, a scene, a menu,
     *  the caster down, away or another player's). */
    public static native int castSpell(int k, int flag, int place, int rec);
    /** The last cast taken: 0 none, 1 being made, 2 made (the target's B pressed), 3 given up (the ring closed). */
    public static native int castState();
    /** REWIND (0.23, dual_rewind on; native/somrewind.inc): one state back, loaded; then runFrame with no buttons draws it.
     *  1 = stepped back, 0 = at the oldest (shown again), -1 = nothing kept. */
    public static native int rewindStep();
    public static native int sramLoad(String path);
    /** Writes the battery save if it changed (or always with force): 1 written, 0 unchanged, below 0 failed. */
    public static native int sramSave(String path, boolean force);
    /** A state, and RetroAchievements' progress beside it as path + ".ra" (0.33; gone when there's none to keep). */
    public static native int stateSave(String path);
    /** A state, and its ".ra" progress (none: every achievement's count starts again). */
    public static native int restoreState(String path, boolean preserveSram);

    // RetroAchievements, softcore only (0.33; native/ra.c, rajni.c, rcheevos 12.3.0). Ra.java drives them. The frame is
    // runFrame's own; load and unload set whether the game's memory may be read.
    /** The client (no network yet). True = ready. */
    public static native boolean raInit();
    /** UTF-8 user and secret: a password (sent once by rc_client) or the token it gave back; the bytes are wiped here. */
    public static native void raLogin(byte[] user, byte[] secret, boolean token);
    public static native void raLogout();
    /** Hashes the ROM file, then asks for its set: off the UI thread. */
    public static native void raLoad(String romPath);
    public static native void raUnload();
    public static native void raReset();
    /** Pings and retries while no frames run. */
    public static native void raIdle();
    /** The next request, waiting up to waitMs: { id, url, post or null, content type or null }, or null. */
    public static native String[] raNext(int waitMs);
    /** status: HTTP status, or -2 when nothing came back. */
    public static native void raReply(int id, int status, byte[] body);
    /** The next event, "type\u001fid\u001fpoints\u001ftitle\u001fdescription\u001fframe" (UTF-8), or null. */
    public static native byte[] raPoll();
    /** "user\u001ftoken\u001fsoftcore points", empty when not logged in. */
    public static native byte[] raUser();
    /** "game id\u001ftitle\u001funlocked\u001ftotal\u001fhash", empty when no set is loaded. */
    public static native byte[] raGame();
    /** The ACHIEVEMENTS page's list (ra.h som_ra_list), empty when no set is loaded. */
    public static native byte[] raList();
    /** rcheevos' part of the User-Agent ("rcheevos/12.3"). */
    public static native String raUserAgent();
    /** A crash in this library writes a report to path (somjni.c), then Android's handler runs as before. */
    public static native void crashSetup(String path);
    /** What the app is doing, in a few words, for that report. */
    public static native void stage(String what);
}
