package com.jack.somdual;

/** IMPORT SAVE (0.31; the user: "Let's have an import save function in options where you can add an srm or sav file from
 *  retroarch"): whether a file is Secret of Mana's battery save, and which of the game's four files it holds. No Android in
 *  here, so tests/saveimport.sh runs it on the PC against the player's saves.
 *
 *  The battery RAM is 8 KB: the game's four files at 0x000, 0x400, 0x800 and 0xC00, and a second copy of all four at
 *  0x1000 (the same bytes but the last). A used file's first byte is 0xC5; an empty one's is 0xFF (in all 40 of the
 *  player's saves, RetroArch's Snes9x and ZSNES alike, every 1 KB block starts with one or the other). A fresh cartridge
 *  the game never wrote reads 0x00 there. RetroArch's .srm and most emulators' .sav are these 8 KB as they are; a file
 *  padded past 8 KB (some emulators round up) is taken when the rest is all 0x00 or all 0xFF. */
final class SaveImport {
    static final int SIZE = 0x2000, FILE_SIZE = 0x400, FILES = 4, USED = 0xC5;
    static final int MAX_READ = 0x40000;          // read no more than this from a picked file

    /** The 8 KB to import, or null when it isn't one of the game's saves (see why()). */
    static byte[] take(byte[] b) {
        if (why(b) != null) return null;
        return java.util.Arrays.copyOf(b, SIZE);
    }

    /** null when b is the game's save with at least one file in it, else the menu's words for why not. */
    static String why(byte[] b) {
        if (b == null || b.length < SIZE) return "NOT A SECRET OF MANA SAVE";
        if (b.length > SIZE) {
            int pad = b[SIZE] & 0xFF;
            if (pad != 0x00 && pad != 0xFF) return "NOT A SECRET OF MANA SAVE";
            for (int i = SIZE; i < b.length; i++) if ((b[i] & 0xFF) != pad) return "NOT A SECRET OF MANA SAVE";
        }
        for (int k = 0; k < SIZE / FILE_SIZE; k++) {
            int m = b[k * FILE_SIZE] & 0xFF;
            if (m != USED && m != 0xFF && m != 0x00) return "NOT A SECRET OF MANA SAVE";
        }
        return files(b) == 0 ? "NO SAVED GAMES IN THAT FILE" : null;
    }

    /** The game's files in use, a bit each (bit 0 the first): either copy marked used. */
    static int files(byte[] b) {
        if (b == null || b.length < SIZE) return 0;
        int m = 0;
        for (int k = 0; k < FILES; k++)
            if ((b[k * FILE_SIZE] & 0xFF) == USED || (b[SIZE / 2 + k * FILE_SIZE] & 0xFF) == USED) m |= 1 << k;
        return m;
    }

    static int count(int mask) { return Integer.bitCount(mask & 0xF); }

    /** The PC test: java -cp OUT com.jack.somdual.SaveImport FILE... prints each file's verdict and files. */
    public static void main(String[] a) throws Exception {
        for (String f : a) {
            byte[] b = java.nio.file.Files.readAllBytes(java.nio.file.Paths.get(f));
            String w = why(b), list = "";
            for (int k = 0; k < FILES; k++) if ((files(b) & 1 << k) != 0) list += (list.isEmpty() ? "" : ",") + (k + 1);
            System.out.println((w == null ? "ok " + list : "no " + w) + "\t" + b.length + "\t" + f);
        }
    }
}
