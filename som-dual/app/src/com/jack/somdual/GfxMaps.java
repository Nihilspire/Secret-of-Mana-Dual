package com.jack.somdual;

/** GRAPHICS' SUN RAYS (0.59), CLOUD SHADE and WEATHER (0.61): which maps have a sky over them, the light there, and what the air can hold. By map number ($7E:00DC); names in the project's "Map names.csv",
 *  which has none for 072 (Southtown itself), 03c (the wood between the Sprite Ruins and the Wind Palace) and 0dc (one more of the Pure Land): in here since 0.62. Since 0.66 where DAPPLED SUNLIGHT, HEAT HAZE
 *  and AMBIENT PARTICLES belong (each place picked from pictures of all 389 maps), and each spell's light for MAGIC LIGHTING. */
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

    // ---- 0.66

    // woods whose light is the open country's: the story's first ones, the cannons' clearings, the way to the ruins, the Moogles' and the Sprites' dells
    private static final int[] TREES = { 0x080, 0x081, 0x082, 0x065, 0x039, 0x069, 0x09b, 0x09e, 0x09f, 0x0ab, 0x0aa, 0x03a, 0x03b, 0x038, 0x06b };
    /** DAPPLED SUNLIGHT: among trees with the sun through them; not the Haunted Forest, whose leaves let none through, nor the palms of the desert. */
    static boolean woods(int map) {
        if (sun(map) == FOREST) return true;
        for (int m : TREES) if (m == map) return true;
        return false;
    }

    /** HEAT HAZE: the desert, its village and its ship. */
    static boolean hot(int map) { return sun(map) == HOT; }

    /** What floats in the air of a place (AMBIENT PARTICLES): its two colours, how many of 64, how bright and how big in percent, how far it drifts right and down in a second, in tenths of a pixel; then the maps. */
    private static final int[][] FLOATS = {
        // the Haunted Forest and the castle in it: will-o'-the-wisps, cyan two in three and gold
        { 0x9DFFDB, 0xFFE16E, 64, 100, 100, 4, -14,  0x01c, 0x01d, 0x01e, 0x01f, 0x026, 0x0c4 },
        // the Pure Land under the Mana Tree
        { 0xB9FFC4, 0xFFF0A6, 52, 80, 95, 6, -20,  0x0c6, 0x0c7, 0x0c8, 0x0c9, 0x0ca, 0x0cb, 0x0cc, 0x0cd, 0x0ce, 0x0cf, 0x0d0, 0x0d1, 0x0d2, 0x0d7, 0x0d8, 0x0d9, 0x0da, 0x0db, 0x0dc, 0x0dd, 0x0e1, 0x0e2, 0x0e3, 0x0e5,
          0x0e9, 0x0ea, 0x0eb, 0x1bc, 0x1be },
        // the palaces of the Mana Seeds, each in its spirit's colour: water, wind, earth, fire, the moon, the dark, light, the tree
        { 0x8FE4FF, 0xD9FFF2, 44, 80, 90, 3, -18,  0x087, 0x089, 0x08b, 0x08c, 0x08e, 0x08f },
        { 0xC2FFD8, 0xEDFFF0, 40, 70, 90, 24, -10,  0x111 },
        { 0xFFD79A, 0xFFF0C8, 40, 70, 90, 3, -12,  0x114 },
        { 0xFFA060, 0xFFDC8C, 44, 80, 85, 5, -34,  0x15d },
        { 0xFFF1B0, 0xDDBEFF, 44, 75, 95, 3, -14,  0x030, 0x15e, 0x15f },
        { 0xBE9CFF, 0xDCD6FF, 40, 75, 95, 3, -12,  0x177 },
        { 0xFFF0B4, 0xFFFBE0, 40, 75, 90, 3, -16,  0x078 },
        { 0xBCFFB0, 0xFFF3AE, 44, 80, 95, 4, -16,  0x1ae, 0x1af, 0x19c, 0x19d, 0x19e, 0x19f, 0x1a0, 0x1a1 },
    };
    /** In the woods by day: pale pollen on the breeze. */
    private static final int[] POLLEN = { 0xFFF7CC, 0xF2FFD6, 44, 62, 70, 52, 16 };
    /** What floats there, or null: the first seven numbers of its row above. */
    static int[] floats(int map) {
        for (int[] f : FLOATS) for (int i = 7; i < f.length; i++) if (f[i] == map) return f;
        return woods(map) ? POLLEN : null;
    }

    /** The light a spell throws (MAGIC LIGHTING): strength in percent << 24 | its colour, by the spell's number (som-link/RAM-MAP.md: the sprite's three and then the girl's, a spirit), after the colours of its own sprites. Rocks and Shade's spells hardly shine. */
    private static final int[] SPELLS = {
        // Gnome: Earth Slide, Gem Missile, Speed Down; Stone Saber, Speed Up, Defender
        0x1EC8AA82, 0x3CC0B4FF, 0x32B8D640, 0x2DC0A87A, 0x324CC0D8, 0x37A090F0,
        // Undine: Freeze, Acid Storm, Energy Absorb; Ice Saber, Remedy, Cure Water
        0x558CC8FF, 0x37D8E840, 0x3CF0DC40, 0x3C70A4F8, 0x3C5CBCF6, 0x465AB0FF,
        // Salamando: Fireball, Exploder, Lava Wave; Flame Saber, Fire Bouquet, Blaze Wall
        0x64FF7818, 0x64FF7C10, 0x5FFF7010, 0x50FF7C1C, 0x5AFF6810, 0x5FFF7C18,
        // Sylphid: Air Blast, Thunderbolt, Silence; Thunder Saber, Balloon, Analyzer
        0x2DE0F060, 0x5AAA9CFF, 0x2D8CB8DC, 0x46BCA8F0, 0x23B8A8E0, 0x23CCB8C0,
        // Luna: Change Form, Magic Absorb, Lunar Magic; Moon Saber, Lunar Boost, Moon Energy
        0x32F0DE40, 0x2DA8BCA4, 0x37E0DC50, 0x3CF2DE44, 0x37F0DE3C, 0x37E8C684,
        // Dryad: Sleep Flower, Burst, Mana Magic; Revivifier, Wall, Mana Magic
        0x2DD0F0A0, 0x46E8F0B0, 0x46F0F0D0, 0x37D8D0C0, 0x3270F070, 0x46F0F0D0,
        // Shade: Evil Gate, Dark Force, Dispel Magic; Lumina: Light Saber, Lucent Beam, Lucid Barrier
        0x1EB0A8E0, 0x1E88A8D8, 0x2DB09CE0, 0x46A0D8FF, 0x64DCE4FF, 0x3CF0CC60,
    };
    static int spell(int id) { return id >= 0 && id < SPELLS.length ? SPELLS[id] : 0; }
}
