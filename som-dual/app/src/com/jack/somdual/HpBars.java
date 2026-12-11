package com.jack.somdual;

/** ENEMY HP (0.43): which bars GameView draws over the game, and how the bosses' bars at the top right come and go. The
 *  user, on the mock-ups (..\..\..\..\Renders\hpbars-mock 2026-12-10): "Yes, build A. For bosses, we can have the bar on
 *  top right. Achievement covering isn't an issue as an achievement would only pop once boss is defeated. If floating HP
 *  bars are enabled, have the LINK screen hp bars hidden for enemies so should be : Once hurt (Default), Always, Link
 *  Panel, and Off. bar on top would ahve name , health bar and HP value, kind of how PoR does it".
 *  Plain Java (no Android), so tests/hpbars runs it on the PC's JVM; GameView only draws what this says. Times are uptime
 *  milliseconds. The bosses' bars are Portrait of Ruin Dual 0.38's BossBars:
 *  - a bar pops up (POP_MS) and its fill grows to the boss's HP (FILL_MS, eased);
 *  - a hit leaves the lost stretch pale (`trail`) until TRAIL_WAIT after the last hit, then it drains at DRAIN of the bar a
 *    second; HP going up (a state loaded) moves the bar at once;
 *  - at 0 HP it says DEFEATED for DEAD_MS, fading over its last FADE_DEAD_MS, then goes, and doesn't come back while the
 *    boss's record is still there at 0;
 *  - a boss no longer reported (gone, a state loaded, a scene) fades out in FADE_MS. */
final class HpBars {
    // ------------------------------------------------------------------ the setting
    /** SETTINGS > GAMEPLAY > ENEMY HP (pref "enemyHp"): over a monster once it is hurt (the default), always, only on the
     *  Link screen's fight card (as 0.21-0.42), or nowhere. */
    static final String HURT = "hurt", ALWAYS = "always", LINK = "link", OFF = "off";
    static String mode(String pref) {
        return ALWAYS.equals(pref) || LINK.equals(pref) || OFF.equals(pref) ? pref : HURT;
    }
    /** Bars over the game (and the Link screen's fight card hidden). */
    static boolean floating(String mode) { return HURT.equals(mode) || ALWAYS.equals(mode); }

    /** Native.hpBars' state and flags. */
    static final int ST_PLAY = 1, ST_RING = 2, FL_BOSS = 1, FL_PLACED = 2;

    /** Whether a monster's bar shows over it: the game in the player's hands with the ring closed, placed (drawn this frame
     *  or a blink ago), not a boss (they have the top right), alive, and hurt unless ALWAYS. */
    static boolean showsOver(String mode, int state, int hp, int max, int flags) {
        if (!floating(mode) || (state & ST_PLAY) == 0 || (state & ST_RING) != 0) return false;
        if ((flags & FL_BOSS) != 0 || (flags & FL_PLACED) == 0 || hp <= 0 || max <= 0) return false;
        return ALWAYS.equals(mode) || hp < max;
    }
    /** The bar over a monster, in game pixels: 16 x 2 of fill in a 1-px dark frame (18 x 4), centred on its feet, its frame's
     *  foot 2 above the sprite's top, kept 1 inside the picture's top. {left, top} of the frame. */
    static final int OVER_W = 16;
    static int[] overAt(int feetX, int spriteTop) {
        return new int[] { feetX - OVER_W / 2 - 1, Math.max(1, spriteTop - 6) };
    }
    /** SHOW MISSES' MISS over a monster with a bar: its 13 rows end a pixel above the bar's frame. */
    static int missTop(int feetY, int barTop) { return Math.min(feetY - 36, barTop - 14); }

    /** The fill's colour, as the Link screen's (app.js hpColor): green over half, yellow over a quarter, red below. */
    static int color(int hp, int max) {
        float f = max > 0 ? hp / (float) max : 0;
        return f > 0.5f ? 0xFF58D850 : f > 0.25f ? 0xFFF8D030 : 0xFFF84830;
    }

    // ------------------------------------------------------------------ the bosses' bars (Portrait of Ruin Dual's BossBars)
    static final long POP_MS = 200, FILL_MS = 700, TRAIL_WAIT = 450, DEAD_MS = 2200, FADE_DEAD_MS = 500, FADE_MS = 350;
    static final float DRAIN = 0.6f;

    static final class Bar {
        final int key; final String name;
        int hp, max;
        float trail;
        long born, hitAt, deadAt, goneAt;
        Bar(int key, String name, long now) { this.key = key; this.name = name; born = now; }
        float alpha(long now) {
            float a = Math.min(1f, (now - born) / (float) POP_MS);
            if (goneAt > 0) a *= Math.max(0f, 1f - (now - goneAt) / (float) FADE_MS);
            if (deadAt > 0) a *= Math.max(0f, Math.min(1f, (DEAD_MS - (now - deadAt)) / (float) FADE_DEAD_MS));
            return Math.max(0f, a);
        }
        float grow(long now) {
            float f = Math.min(1f, Math.max(0f, (now - born) / (float) FILL_MS));
            return 1f - (1f - f) * (1f - f);
        }
        float hpShare(long now) { return Math.min(1f, hp / (float) max) * grow(now); }
        float trailShare(long now) { return Math.min(1f, Math.max(hp, trail) / (float) max) * grow(now); }
        String label() { return hp == 0 ? "DEFEATED" : String.valueOf(hp); }
    }

    final java.util.ArrayList<Bar> bars = new java.util.ArrayList<Bar>();
    private final java.util.HashSet<Integer> done = new java.util.HashSet<Integer>();
    private long ticked;
    /** At most this many bars at once (Wall Face and his two eyes; Tropicallo and two Bramblers). */
    static final int MOST = 3;

    private static int indexOf(int[] a, int n, int v) { for (int i = 0; i < n; i++) if (a[i] == v) return i; return -1; }

    /** This frame's bosses (a key each: slot << 8 | kind), HP, full HP and names; n of them (0: none, or not shown now). */
    void set(int[] keys, int[] hp, int[] max, String[] names, int n, long now) {
        for (java.util.Iterator<Integer> it = done.iterator(); it.hasNext(); ) {
            int i = indexOf(keys, n, it.next());
            if (i < 0 || hp[i] > 0) it.remove();
        }
        for (Bar b : bars) {
            int k = indexOf(keys, n, b.key);
            if (k < 0) { if (b.goneAt == 0 && b.deadAt == 0) b.goneAt = now; continue; }
            b.goneAt = 0;
            b.max = Math.max(1, max[k]);
            int h = Math.max(0, hp[k]);
            if (h < b.hp) { if (now - b.hitAt > TRAIL_WAIT) b.trail = b.hp; b.hitAt = now; }
            if (h > b.hp) b.trail = h;
            b.hp = h;
            if (h == 0 && b.deadAt == 0) b.deadAt = now;
            if (h > 0) b.deadAt = 0;
        }
        for (int i = 0; i < n; i++) {
            if (done.contains(keys[i])) continue;
            boolean have = false;
            for (Bar b : bars) if (b.key == keys[i] && b.goneAt == 0) have = true;
            if (have) continue;
            if (hp[i] <= 0) continue;                          // never a new bar for a boss already at 0
            for (java.util.Iterator<Bar> it = bars.iterator(); it.hasNext(); ) if (it.next().key == keys[i]) it.remove();
            if (live() >= MOST) continue;
            Bar b = new Bar(keys[i], names[i], now);
            b.max = Math.max(1, max[i]); b.hp = Math.max(0, hp[i]); b.trail = b.hp;
            bars.add(b);
        }
        drop(now, keys, n);
    }
    private int live() { int c = 0; for (Bar b : bars) if (b.goneAt == 0) c++; return c; }

    /** Before drawing: the pale stretches drain; bars done with go. */
    void tick(long now) {
        float dt = Math.min(100f, Math.max(0f, now - ticked)) / 1000f;
        ticked = now;
        for (Bar b : bars)
            if (now - b.hitAt > TRAIL_WAIT && b.trail > b.hp) b.trail = Math.max(b.hp, b.trail - b.max * DRAIN * dt);
        drop(now, null, -1);
    }

    private void drop(long now, int[] keys, int n) {
        for (java.util.Iterator<Bar> it = bars.iterator(); it.hasNext(); ) {
            Bar b = it.next();
            if (b.goneAt > 0 && now - b.goneAt > FADE_MS) it.remove();
            else if (b.deadAt > 0 && now - b.deadAt > DEAD_MS) { it.remove(); if (n < 0 || indexOf(keys, n, b.key) >= 0) done.add(b.key); }
        }
        if (n == 0) done.clear();
    }

    /** Whether a bar is still moving (popping up, filling, draining, DEFEATED, fading): GameView draws again in 40 ms
     *  then, as no picture may come (the game paused). */
    boolean busy(long now) {
        for (Bar b : bars)
            if (now - b.born < FILL_MS || b.trail > b.hp || b.deadAt > 0 || b.goneAt > 0) return true;
        return false;
    }
    boolean isEmpty() { return bars.isEmpty(); }
    int size() { return bars.size(); }
    void clear() { bars.clear(); done.clear(); }

    /** The top right, in game pixels: each bar's box ROW high, GAP apart, from TOP down, WIDE wide (less on a picture
     *  narrower than WIDE + 8), its right edge EDGE in from the picture's. Two lines in the game's letters (12 rows,
     *  capitals and digits 9): the name at NAME_Y (the widest, Chamber's Eye and Thunder Gigas, 95 of the 114 inside);
     *  under it the bar (BAR_Y, BAR_H high, mid-height of the digits) with the HP to its right at LINE_Y, the bar's end
     *  set by the full HP's width so it never moves; at 0 HP, DEFEATED where the bar was. PoR's box puts the HP beside
     *  the name where both fit, but in the game's letters a name and DEFEATED (64) fit in 114 only up to 44 wide. */
    static final int TOP = 4, ROW = 28, GAP = 2, WIDE = 124, EDGE = 4, PAD = 5, NAME_Y = 3, LINE_Y = 16, BAR_Y = 18, BAR_H = 5;
    static int[] box(int picW, int row) {
        int right = picW - EDGE, w = Math.min(WIDE, picW - 2 * EDGE), top = TOP + row * (ROW + GAP);
        return new int[] { right - w, top, right, top + ROW };
    }
    /** Below the bars: where a message centred at the top may go (GameView's OSD). */
    static int below(int bars) { return bars == 0 ? 0 : TOP + bars * (ROW + GAP) + 2; }
}
