package com.jack.somdual;

/** Sizes for the SINGLE SCREEN layout, without Android parts so tests/paneltest.py can run them on a desktop JVM. */
final class PanelGeom {
    private PanelGeom() {}

    /** The panel: 4:3 at the screen's full height (3/4 of a 16:9 screen), always leaving some of the game showing. */
    static int width(int W, int H) {
        int cap = W > H ? W * 3 / 4 : W * 7 / 8;
        return Math.min(Math.round(H * 4f / 3f), cap);
    }
    /** The signed end card, small (0.48, the playbook's standard; Wario Land 2 Dual 0.22's): a 4:3 box at the right edge,
     *  centred, 3/10 of the height (at most a quarter of the width's 3/4), so the game shows round it. */
    static int compactH(int W, int H) { return Math.min(Math.round(H * 0.3f), Math.round(W / 3f * 3f / 4f)); }
    static int compactW(int W, int H) { return Math.round(compactH(W, H) * 4f / 3f); }
    static int arrowW(int W, int H) { return Math.round(Math.min(W, H) * 26 / 320f); }
    static int arrowH(int W, int H) { return Math.round(Math.min(W, H) * 44 / 320f); }
}
