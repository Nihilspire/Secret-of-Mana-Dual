package com.jack.somdual;

/** CHARGE METER (0.56): a slim bar over a hero a person plays, with the charge's level beside it. The user: "See if Duel
 *  could draw a small charge meter over the character sprite as a toggle", then on the four mock-ups
 *  (..\..\..\..\Renders\chargemeter-mock 2026-12-23, tests/chargemock.py) "Build B for now".
 *  Plain Java (no Android), so tests/hpbars runs it on the PC's JVM; GameView only draws what this says. The numbers come
 *  from native/somfix.inc chargeFrame (Native.charge):
 *  - grey: the weapon getting ready after a swing or a run (the game's 0-100%). A charge can't start before it is;
 *  - blue: charging to the next level, the level reached beside it from 1;
 *  - gold and full: the highest level the weapon goes to.
 *  Nothing shows while the weapon is ready and not charging, with the ring open, or in scenes, dialogue and loads. */
final class ChargeMeter {
    static final int GREY = 0xFFC8CCD8, BLUE = 0xFF58B8FF, GOLD = 0xFFFFD040, WHITE = 0xFFFFFFFF, DARK = 0xFF101018, EMPTY = 0xFF343444;
    /** The fill's width in game pixels (2 high, in a 1-px frame), and the game's count for one level. */
    static final int W = 16, COUNT = 44;

    /** What to draw: the bar's frame at left, top (game pixels), fill 0-W of it in color; level 0 for no number. */
    int left, top, fill, color, level, levelColor;

    /** Whether hero i's meter shows, and if so its look. state as Native.hpBars' [0]; feetX with the band added, spriteTop
     *  the sprite's first row. */
    boolean set(int state, int gauge, int peak, int count, int lev, int max, int feetX, int spriteTop) {
        if ((state & HpBars.ST_PLAY) == 0 || (state & HpBars.ST_RING) != 0) return false;
        boolean full = false;
        if (gauge > 0) {
            color = GREY;
            fill = part(Math.max(0, peak - gauge), Math.max(peak, gauge));
        } else {
            if (max <= 0 || (lev <= 0 && count <= 1)) return false;
            full = lev >= max;
            color = full ? GOLD : BLUE;
            fill = full ? W : part(count, COUNT);
        }
        level = Math.max(0, Math.min(8, lev));
        levelColor = full ? GOLD : WHITE;
        left = feetX - W / 2 - 1 + (level > 0 ? 3 : 0);
        top = Math.max(2, spriteTop - 6);
        return true;
    }

    private static int part(int a, int of) { return Math.max(0, Math.min(W, Math.round(W * a / (float) of))); }

    /** The number's left and top, its 3 x 5 pixels; a dark edge goes 1 px round them. */
    int numLeft() { return left - 4; }
    int numTop() { return top - 1; }

    /** 1-8, 3 x 5, a row to three bits, the top row first. */
    private static final int[] DIGIT = { 0, 0b010110010010111, 0b111001111100111, 0b111001111001111, 0b101101111001001,
        0b111100111001111, 0b111100111101111, 0b111001010010010, 0b111101111101111 };
    static boolean ink(int digit, int x, int y) {
        return digit >= 1 && digit <= 8 && x >= 0 && x < 3 && y >= 0 && y < 5 && (DIGIT[digit] >> (14 - (y * 3 + x)) & 1) != 0;
    }
    /** The dark edge round the number: a pixel next to an inked one, itself not inked. */
    static boolean edge(int digit, int x, int y) {
        if (ink(digit, x, y)) return false;
        for (int j = -1; j <= 1; j++) for (int i = -1; i <= 1; i++) if (ink(digit, x + i, y + j)) return true;
        return false;
    }
}
