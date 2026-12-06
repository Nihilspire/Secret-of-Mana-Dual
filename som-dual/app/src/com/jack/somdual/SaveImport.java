package com.jack.somdual;

/** IMPORT SAVE (0.31; the user: "Let's have an import save function in options where you can add an srm or sav file from
 *  retroarch"): whether a file is Secret of Mana's battery save, and which of the game's four files it holds. No Android in
 *  here, so tests/saveimport.py runs it on the PC.
 *
 *  The battery RAM is 8 KB: the game's four files at 0x000, 0x400, 0x800 and 0xC00, and a second copy of all four at
 *  0x1000; the last byte is the file last saved. Since 0.38 a file counts as the game itself counts it (`$C7:5C04`,
 *  `$C7:5C3B`, `$C7:5CDC`, read from the ROM and checked against the game's own verdict at the file select): either copy
 *  with 0xC5 first, 0x3A at 0x2BB, and at 1-2 the 16-bit sum of the 0x2B8 bytes from 3. Nothing else in the 8 KB matters
 *  to the game. 0.31 asked every 1 KB block to start 0xC5, 0xFF or 0x00, and refused RetroArch's Snes9x saves: Snes9x
 *  fills battery RAM with 0x60 before the game writes it, and the game writes only the files it saves (a tester's .srm,
 *  Dec 6: the first file, then 0x60).
 *
 *  RetroArch's .srm and most emulators' .sav are these 8 KB as they are; a longer file is taken by its first 8 KB.
 *  RetroArch's SAVERAM COMPRESSION writes the .srm as RZIP (`rzip_stream.c`): "#RZIPv", a version (1 deflate, 2 zstd),
 *  "#", the chunk size (u32 LE), the whole size (u64 LE), then chunks, each a u32 LE length and its deflate stream. Version
 *  1 is opened here; version 2 (zstd) isn't, and the menu says to turn the compression off. */
final class SaveImport {
    static final int SIZE = 0x2000, FILE_SIZE = 0x400, FILES = 4, COPY = 0x1000;
    static final int USED = 0xC5, END_AT = 0x2BB, END = 0x3A, SUM_FROM = 3, SUM_LEN = 0x2B8;
    static final int MAX_READ = 0x40000;          // read no more than this from a picked file
    static final String NOT_SAVE = "NOT A SECRET OF MANA SAVE", NO_GAMES = "NO SAVED GAMES IN THAT FILE",
                        ZSTD = "TURN OFF SAVERAM COMPRESSION";

    /** The 8 KB to import, or null when it isn't one of the game's saves (see why()). */
    static byte[] take(byte[] b) {
        if (why(b) != null) return null;
        return java.util.Arrays.copyOf(plain(b), SIZE);
    }

    /** null when b is the game's save with at least one file in it, else the menu's words for why not. */
    static String why(byte[] b) {
        if (b == null) return NOT_SAVE;
        byte[] p = plain(b);
        if (p == null) return rzip(b) && b.length > 6 && b[6] == 2 ? ZSTD : NOT_SAVE;
        if (p.length < SIZE) return NOT_SAVE;
        if (files(p) != 0) return null;
        return blank(p) ? NO_GAMES : NOT_SAVE;
    }

    /** No file the game would load, but a battery RAM all one byte, or each 1 KB block starting as an unused or
     *  unwritten one does (0xFF, 0x00, Snes9x's 0x60, or a broken game's 0xC5): the game's save with nothing in it. */
    static boolean blank(byte[] p) {
        boolean one = true;
        for (int i = 1; i < SIZE && one; i++) one = p[i] == p[0];
        if (one) return true;
        for (int k = 0; k < SIZE / FILE_SIZE; k++) {
            int m = p[k * FILE_SIZE] & 0xFF;
            if (m != USED && m != 0xFF && m != 0x00 && m != 0x60) return false;
        }
        return true;
    }

    /** One copy of a file, at `at`, as the game takes it. */
    static boolean good(byte[] p, int at) {
        if ((p[at] & 0xFF) != USED || (p[at + END_AT] & 0xFF) != END) return false;
        int sum = 0;
        for (int i = at + SUM_FROM; i < at + SUM_FROM + SUM_LEN; i++) sum += p[i] & 0xFF;
        return (sum & 0xFFFF) == ((p[at + 1] & 0xFF) | (p[at + 2] & 0xFF) << 8);
    }

    /** The game's files in use, a bit each (bit 0 the first): either copy one the game takes. */
    static int files(byte[] b) {
        byte[] p = plain(b);
        if (p == null || p.length < SIZE) return 0;
        int m = 0;
        for (int k = 0; k < FILES; k++)
            if (good(p, k * FILE_SIZE) || good(p, COPY + k * FILE_SIZE)) m |= 1 << k;
        return m;
    }

    static int count(int mask) { return Integer.bitCount(mask & 0xF); }

    static boolean rzip(byte[] b) {
        return b != null && b.length >= 8 && b[0] == '#' && b[1] == 'R' && b[2] == 'Z' && b[3] == 'I' && b[4] == 'P'
            && b[5] == 'v' && b[7] == '#';
    }

    static long u32(byte[] b, int at) {
        return (b[at] & 0xFFL) | (b[at + 1] & 0xFFL) << 8 | (b[at + 2] & 0xFFL) << 16 | (b[at + 3] & 0xFFL) << 24;
    }

    /** The file's bytes, opened when it is RetroArch's RZIP (version 1); null for an RZIP this can't open. */
    static byte[] plain(byte[] b) {
        if (!rzip(b)) return b;
        if (b.length < 20 || b[6] != 1) return null;
        long total = u32(b, 12) | u32(b, 16) << 32;
        if (total <= 0 || total > MAX_READ) return null;
        byte[] out = new byte[(int) total];
        int n = 0, at = 20;
        while (n < out.length) {
            if (at + 4 > b.length) return null;
            long len = u32(b, at);
            at += 4;
            if (len <= 0 || len > b.length - at) return null;
            int got = inflate(b, at, (int) len, out, n);
            if (got <= 0) return null;
            n += got;
            at += (int) len;
        }
        return out;
    }

    /** One chunk into out at `to`: a zlib stream (RetroArch's), or raw deflate should a build write that. */
    static int inflate(byte[] b, int off, int len, byte[] out, int to) {
        for (int raw = 0; raw < 2; raw++) {
            java.util.zip.Inflater f = new java.util.zip.Inflater(raw == 1);
            try {
                f.setInput(b, off, len);
                int n = 0, k;
                while (!f.finished() && to + n < out.length && (k = f.inflate(out, to + n, out.length - to - n)) > 0) n += k;
                if (n > 0 && (f.finished() || to + n == out.length)) return n;
            } catch (java.util.zip.DataFormatException e) {
                // the other kind next
            } finally {
                f.end();
            }
        }
        return -1;
    }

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
