package com.jack.somdual;

/** GRAPHICS' SUN RAYS (0.59), CLOUD SHADE and WEATHER (0.61): which maps have a sky over them, the light there, and what the air can hold. By map number ($7E:00DC); names in the project's "Map names.csv",
 *  which has none for 072 (Southtown itself), 03c (the wood between the Sprite Ruins and the Wind Palace) and 0dc (one more of the Pure Land): in here since 0.62. */
final class GfxMaps {
    private static final int WARM = 0x64FFE9B0, FOREST = 0x64FFF0B4, HOT = 0x50FFE2A4, HIGH = 0x40FFF0CC, COLD = 0x50E4F0FF, DIM = 0x46D6EEE0;
    private static final int[][] SUN = {
        // towns, courtyards, castles from outside, fields and mountains
        { WARM, 0x083, 0x084, 0x099, 0x066, 0x03f, 0x0a8, 0x068, 0x090, 0x0c2, 0x019, 0x065, 0x098, 0x06d, 0x080, 0x081, 0x082, 0x039, 0x069, 0x09b, 0x09e, 0x09f, 0x0ab, 0x0aa,
          0x016, 0x038, 0x06b, 0x085, 0x03a, 0x03b, 0x0a0, 0x015, 0x06e, 0x070, 0x091, 0x018, 0x01a, 0x095, 0x052, 0x064, 0x088, 0x067, 0x02f, 0x074, 0x072, 0x073, 0x094, 0x071, 0x0c3 },
        // Lofty Mountain and the Mandala Temple on it: mostly open sky, bright as it is
        { HIGH, 0x03d, 0x03e, 0x040, 0x096 },
        { FOREST, 0x010, 0x013, 0x017, 0x01b, 0x027, 0x028, 0x029, 0x034, 0x06a, 0x035, 0x036, 0x03c },
        // the desert
        { HOT, 0x043, 0x044, 0x045, 0x046, 0x054, 0x055, 0x056, 0x057, 0x058, 0x05b, 0x05c, 0x05d, 0x05e, 0x05f, 0x061, 0x154, 0x060, 0x059, 0x05a, 0x09d, 0x062, 0x063, 0x06c },
        // snow
        { COLD, 0x04c, 0x04d, 0x04e, 0x04f, 0x050, 0x051, 0x053, 0x031, 0x037, 0x09c, 0x0c5, 0x0e4, 0x14c, 0x093, 0x04b, 0x0b4 },
        // under thick leaves: the Haunted Forest, Matango, the Pure Land
        { DIM, 0x01c, 0x01d, 0x01e, 0x01f, 0x026, 0x0de, 0x0df, 0x0e0, 0x092, 0x145, 0x0c4, 0x097, 0x0c6, 0x0c7, 0x0c8, 0x0c9, 0x0ca, 0x0cb, 0x0cc, 0x0cd, 0x0ce, 0x0cf, 0x0d0, 0x0d1, 0x0d2, 0x0d7, 0x0d8, 0x0d9, 0x0da,
          0x0db, 0x0dc, 0x0dd, 0x0e1, 0x0e2, 0x0e3, 0x0e5, 0x0e6, 0x1bc, 0x0e8, 0x0e9, 0x0ea, 0x0eb, 0x1be },
    };
    private static final int[] AT = new int[0x200];
    static { for (int[] g : SUN) for (int i = 1; i < g.length; i++) AT[g[i]] = g[0]; }

    /** The light on this map: strength in percent << 24 | its colour, or 0 where there's no sky. */
    static int sun(int map) { return map >= 0 && map < AT.length ? AT[map] : 0; }

    /** Clouds' shade: over open land, not the desert or under thick leaves (the game has shade of its own there). */
    static boolean clouds(int map) { int s = sun(map); return s == WARM || s == HIGH || s == FOREST || s == COLD; }

    /** A place's own weather, always there: snow in the Ice Country and the Upper Land's winter, blowing sand in the desert, petals in its spring wood, leaves in its fall one. */
    static int air(int map) {
        int s = sun(map);
        return map == 0x034 ? GfxWeather.PETALS : map == 0x036 ? GfxWeather.LEAVES : s == COLD ? GfxWeather.SNOW : s == HOT ? GfxWeather.SAND : GfxWeather.NONE;
    }

    // staged scenes, and the opening's first
    private static final int[] DRY = { 0x080, 0x065, 0x066, 0x067, 0x068, 0x069, 0x06a, 0x06b, 0x094, 0x095, 0x096, 0x098, 0x099 };
    /** Where it can rain: open land with no weather of its own and the Haunted Forest with the castle in it, not the opening's sword scene or the ending's. */
    static boolean rains(int map) {
        if (map >= 0x01c && map <= 0x01f || map == 0x026 || map == 0x0c4) return true;
        int s = sun(map); if (s != WARM && s != HIGH && s != FOREST || air(map) != GfxWeather.NONE) return false;
        for (int d : DRY) if (d == map) return false;
        return true;
    }
}
