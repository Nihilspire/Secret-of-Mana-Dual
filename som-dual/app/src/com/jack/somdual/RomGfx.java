package com.jack.somdual;

import android.graphics.Bitmap;
import android.graphics.Canvas;
import android.graphics.Paint;
import android.graphics.Rect;

import java.io.File;
import java.io.FileInputStream;

/**
 * Secret of Mana's own letters, decoded from the player's ROM on the device (nothing ships), for the host's words: the
 * touch pad's labels and messages over the game. The same font as the Link page's rom.js: 8 x 12 one-bit glyphs at
 * 0x12DC00 + (code - 0x80) * 12, indexed by the game's text code (a-z 0x81, A-Z 0x9B, 0-9 0xB5, then . , / ' " " : - % ! & ?).
 * Each letter gets a one-pixel shadow below and right, so it reads over the game's picture.
 */
final class RomGfx {
    static final int FONT = 0x12DC00;
    static final String PUNCT = ".,/'“”:-%!&?";
    byte[] rom;
    volatile long crc;                 // CRC32 of rom, worked out once when it's read
    // the glyphs drawn so far, a set per colour (0.21: the OSD's gold, SHOW FPS's white and SHOW MISSES' blue can share a
    // frame; one set cleared at each change of colour was rebuilt several times a frame)
    private final java.util.HashMap<Integer, Bitmap[]> caches = new java.util.HashMap<Integer, Bitmap[]>();
    private final Paint p = new Paint();
    private final Rect src = new Rect(), dst = new Rect();
    // the HUD's own cream and orange (its digits' palette), and the window's frame colours
    int white = 0xFFF8F8F8, gold = 0xFFF8D048, lavender = 0xFFC8C8E0, black = 0xFF101018;
    // SHOW MISSES' MISS (0.21): the Link page's light blue (kit.js CSS.b), so the two screens' MISS match
    int blue = 0xFF88B8F8;

    RomGfx() { p.setFilterBitmap(false); }

    boolean ready() { return rom != null; }

    void load(File f) {
        rom = null;
        if (f == null || !f.exists()) return;
        try {
            byte[] b = new byte[(int) f.length()];
            FileInputStream in = new FileInputStream(f); int n = 0;
            while (n < b.length) { int r = in.read(b, n, b.length - n); if (r < 0) break; n += r; }
            in.close();
            if (b.length != Sfc.ROM_SIZE) return;
            java.util.zip.CRC32 c = new java.util.zip.CRC32(); c.update(b, 0, b.length); crc = c.getValue();
            inkL = inkR = null; enemyNames = null;
            rom = b;
            caches.clear();
        } catch (Exception e) { rom = null; }
    }

    /** The game's text code for a character, or -1 (drawn as a gap). */
    static int code(char ch) {
        if (ch == ' ') return 0x80;
        if (ch >= 'a' && ch <= 'z') return 0x81 + ch - 'a';
        if (ch >= 'A' && ch <= 'Z') return 0x9B + ch - 'A';
        if (ch >= '0' && ch <= '9') return 0xB5 + ch - '0';
        int k = PUNCT.indexOf(ch);
        if (k >= 0) return 0xBF + k;
        if (ch == '"') return 0xC3;
        return -1;
    }

    private Bitmap glyph(int code, int color) {
        Bitmap[] cache = caches.get(color);
        if (cache == null) { cache = new Bitmap[128]; caches.put(color, cache); }
        Bitmap g = cache[code - 0x80];
        if (g != null) return g;
        g = Bitmap.createBitmap(9, 13, Bitmap.Config.ARGB_8888);
        int o = FONT + (code - 0x80) * 12;
        int shadow = 0xC0000000;
        for (int pass = 0; pass < 2; pass++)
            for (int y = 0; y < 12; y++) {
                int b = rom[o + y] & 255;
                for (int x = 0; x < 8; x++) {
                    if ((b >> (7 - x) & 1) == 0) continue;
                    if (pass == 0) g.setPixel(x + 1, y + 1, shadow); else g.setPixel(x, y, color);
                }
            }
        return cache[code - 0x80] = g;
    }

    /** Draws s with its top-left at (x, y), each font pixel px screen pixels, 8 to a letter as the game spaces them. */
    void text(Canvas c, String s, float x, float y, float px, int color) {
        if (rom == null) return;
        int sw = Math.max(1, Math.round(9 * px)), sh = Math.max(1, Math.round(13 * px));
        for (int i = 0; i < s.length(); i++) {
            int code = code(s.charAt(i));
            if (code <= 0x80) continue;
            Bitmap g = glyph(code, color);
            src.set(0, 0, 9, 13);
            int gx = Math.round(x + i * 8 * px), gy = Math.round(y);
            dst.set(gx, gy, gx + sw, gy + sh);
            c.drawBitmap(g, src, dst, p);
        }
    }

    // 0.43 (ENEMY HP's bars at the top right): the Link page's tight letters (kit.js step): each glyph's ink, both sides
    // trimmed, one past the pen and two clear of the next letter's; a space 4
    private int[] inkL, inkR;
    private void ink() {
        if (inkL != null || rom == null) return;
        int[] l = new int[128], r = new int[128];
        for (int c = 0; c < 128; c++) {
            int lo = 8, hi = 0, o = FONT + c * 12;
            for (int y = 0; y < 12; y++) for (int x = 0; x < 8; x++) if ((rom[o + y] >> (7 - x) & 1) != 0) { lo = Math.min(lo, x); hi = Math.max(hi, x + 1); }
            l[c] = lo < hi ? lo : 0; r[c] = hi;
        }
        inkL = l; inkR = r;
    }
    /** A letter's place from the pen and the pen's step, tight. */
    private int stepOf(int code) { return code <= 0x80 ? 4 : inkR[code - 0x80] - inkL[code - 0x80] + 2; }
    /** s's width in font pixels, tight. */
    int widthTight(String s) {
        if (rom == null) return s.length() * 8;
        ink();
        int w = 0;
        for (int i = 0; i < s.length(); i++) w += stepOf(code(s.charAt(i)));
        return w;
    }
    /** Draws s tight with its top-left at (x, y), each font pixel px screen pixels. */
    void textTight(Canvas c, String s, float x, float y, float px, int color) {
        if (rom == null) return;
        ink();
        int sw = Math.max(1, Math.round(9 * px)), sh = Math.max(1, Math.round(13 * px));
        float pen = 0;
        for (int i = 0; i < s.length(); i++) {
            int code = code(s.charAt(i));
            if (code > 0x80) {
                Bitmap g = glyph(code, color);
                src.set(0, 0, 9, 13);
                int gx = Math.round(x + (pen + 1 - inkL[code - 0x80]) * px), gy = Math.round(y);
                dst.set(gx, gy, gx + sw, gy + sh);
                c.drawBitmap(g, src, dst, p);
            }
            pen += stepOf(code);
        }
    }

    /** The game's name for a monster or boss kind (0-127): the ROM's list at 0x0AA1CA, zero-ended, in the game's text code
     *  (the Link page's names().enemies, which the fight card shows). "" before a ROM. */
    private String[] enemyNames;
    String enemyName(int kind) {
        if (rom == null || kind < 0 || kind >= 128) return "";
        if (enemyNames == null) {
            String[] out = new String[128];
            int o = 0x0AA1CA;
            for (int i = 0; i < 128; i++) {
                StringBuilder s = new StringBuilder();
                while (o < rom.length && rom[o] != 0) {
                    int c = rom[o++] & 255;
                    if (c == 0x80) s.append(' ');
                    else if (c >= 0x81 && c < 0x9B) s.append((char) ('a' + c - 0x81));
                    else if (c >= 0x9B && c < 0xB5) s.append((char) ('A' + c - 0x9B));
                    else if (c >= 0xB5 && c < 0xBF) s.append((char) ('0' + c - 0xB5));
                    else if (c >= 0xBF && c < 0xBF + PUNCT.length()) s.append(PUNCT.charAt(c - 0xBF));
                }
                out[i] = s.toString().trim(); o++;
            }
            enemyNames = out;
        }
        return enemyNames[kind];
    }
}
