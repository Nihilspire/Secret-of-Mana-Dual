package com.jack.somdual;

/** SNES pad bits (libretro's joypad ids) and the few Secret of Mana (USA) addresses the host uses. See ..\som-link\RAM-MAP.md. */
final class Sfc {
    private Sfc() {}

    // RETRO_DEVICE_ID_JOYPAD_* bits
    static final int B = 1, Y = 1 << 1, SELECT = 1 << 2, START = 1 << 3, UP = 1 << 4, DOWN = 1 << 5, LEFT = 1 << 6, RIGHT = 1 << 7,
            A = 1 << 8, X = 1 << 9, L = 1 << 10, R = 1 << 11;
    /** Binding indices: 0-11 the pad, then the app's own keys (special bit = index - 12). */
    static final String[] BUTTON_NAMES = { "UP", "DOWN", "LEFT", "RIGHT", "B", "A", "Y", "X", "L", "R", "SELECT", "START",
            "MENU", "FAST", "SAVE", "LOAD", "LINK PANEL" };
    static final int[] BUTTON_BITS = { UP, DOWN, LEFT, RIGHT, B, A, Y, X, L, R, SELECT, START };
    static final int MENU = 12, FAST = 13, SAVE = 14, LOAD = 15, PANEL = 16;
    /** Combos (0.23): the menu's rows after BUTTON_NAMES are the COMBO KEY (COMBO_KEY), then a row a combo (COMBO_FIRST +
     *  C_*): the key pressed while the COMBO KEY is held. */
    static final String[] COMBO_NAMES = { "SAVE SLOT 1", "LOAD SLOT 1", "REWIND", "FAST FORWARD" };
    static final int COMBO_KEY = 17, COMBO_FIRST = 18, C_SAVE1 = 0, C_LOAD1 = 1, C_REWIND = 2, C_FAST = 3;

    static final long ROM_CRC = 0xD0176B24L;      // Secret of Mana (USA), no copier header
    static final int ROM_SIZE = 0x200000;

    // RAM (RetroAchievements addresses: $7E0000 = 0)
    static final int MAP = 0xDC, P1_CTL = 0xD9, FLAMMIE = 0x105;
    /** The three characters' records: the boy, the girl, the sprite, $200 apart. +$000 joined (bit 0) / away (bit 7);
     *  +$182 HP, +$184 max HP, +$186 MP, +$187 max MP. */
    static final int CHAR = 0xE000, CHAR_STEP = 0x200, HP = 0x182, HP_MAX = 0x184, MP = 0x186, MP_MAX = 0x187;
    static final int GOLD = 0xCC6A;               // 24-bit

    /** On the field with a character in play (not the title, a scene or a menu that took control away). */
    static boolean inField() { return u16(MAP) != 0 && (Native.peek(P1_CTL) & 7) != 0; }
    static boolean joined(int k) { int s = Native.peek(CHAR + k * CHAR_STEP); return (s & 1) != 0 && (s & 0x80) == 0; }
    static int u16(int a) { return Native.peek(a) | Native.peek(a + 1) << 8; }
}
