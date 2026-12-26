package com.jack.somdual;

/** GRAPHICS' WEATHER (0.61): what is in the air now. A few places have weather of their own (GfxMaps.air). Elsewhere outdoors it
 *  is dry but for rain now and then, the user's rule: "Rain can be a low random chance where it makes sense (Like no desert). IF
 *  the low chance does proc, have it stay until area changes to interior". So: each time the party comes to another place where
 *  rain belongs there is one chance in ONE_IN; once it rains it goes on from place to place, not seen where it doesn't belong,
 *  until they go indoors (a place with no sky). Plain Java: tests/gfx runs it on the PC. */
final class GfxWeather {
    static final int NONE = 0, SNOW = 1, PETALS = 2, LEAVES = 3, SAND = 4, RAIN = 5;
    static final int ONE_IN = 16;
    /** The app's: kept while the app runs, so the effects' thread ending and starting again doesn't change the weather. */
    static final GfxWeather NOW = new GfxWeather(new java.util.Random());

    private final java.util.Random dice;
    private int map = -1;
    private boolean rain;
    GfxWeather(java.util.Random dice) { this.dice = dice; }

    /** The weather on this map, the one the party is in (asked for every picture of the field; only a change of map counts). Two threads may ask for a moment, one of the effects' ending as the next begins. */
    synchronized int at(int m) {
        if (m != map) {
            map = m;
            if (GfxMaps.sun(m) == 0) rain = false;
            else if (!rain && GfxMaps.rains(m)) rain = dice.nextInt(ONE_IN) == 0;
        }
        int own = GfxMaps.air(m);
        return own != NONE ? own : rain && GfxMaps.rains(m) ? RAIN : NONE;
    }
}
