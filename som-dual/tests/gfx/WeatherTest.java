package com.jack.somdual;

/** GRAPHICS' WEATHER (0.61) on the PC's JVM: GfxWeather's and GfxMaps' rules, the user's words the measure: "Rain can be a low
 *  random chance where it makes sense (Like no desert). IF the low chance does proc, have it stay until area changes to
 *  interior". Run by weather.sh. */
final class WeatherTest {
    static int n, bad;
    static void ok(boolean a, String what) { n++; if (!a) { bad++; System.out.println("FAILED: " + what); } }

    /** Dice that say what they are told, and count how often they are asked. */
    static final class Dice extends java.util.Random {
        boolean yes; int asked;
        @Override public int nextInt(int k) { asked++; ok(k == GfxWeather.ONE_IN, "the roll is one in ONE_IN"); return yes ? 0 : k - 1; }
    }

    static final int POTOS = 0x083, FIELD = 0x010, INN = 0x103, DESERT = 0x044, SNOW = 0x04d, SPRING = 0x034, FALL = 0x036, SWORD = 0x080;

    public static void main(String[] a) {
        Dice d = new Dice(); GfxWeather w = new GfxWeather(d);
        ok(w.at(POTOS) == GfxWeather.NONE && d.asked == 1, "one roll on coming to a place");
        for (int i = 0; i < 600; i++) w.at(POTOS);
        ok(d.asked == 1, "no more rolls while they stay there");
        d.yes = true;
        ok(w.at(POTOS) == GfxWeather.NONE, "staying never starts it");
        ok(w.at(FIELD) == GfxWeather.RAIN && d.asked == 2, "the next place outdoors rolls again: rain");
        d.yes = false;
        for (int m : new int[] { POTOS, FIELD, 0x03d, 0x018 }) ok(w.at(m) == GfxWeather.RAIN, "it stays from place to place: " + Integer.toHexString(m));
        ok(d.asked == 2, "no rolls while it rains");
        ok(w.at(DESERT) == GfxWeather.SAND, "the desert: sand, no rain"); ok(w.at(SNOW) == GfxWeather.SNOW, "snow stays snow");
        ok(w.at(SPRING) == GfxWeather.PETALS && w.at(FALL) == GfxWeather.LEAVES, "the Upper Land's woods keep their own");
        ok(w.at(SWORD) == GfxWeather.NONE, "not in the sword's scene");
        ok(w.at(FIELD) == GfxWeather.RAIN, "back where it belongs, still raining: they were never indoors");
        ok(w.at(INN) == GfxWeather.NONE, "indoors: none"); ok(w.at(FIELD) == GfxWeather.NONE && d.asked == 3, "out again: dry, and a new roll");

        d.yes = true;                                              // the dice always say rain: where does it ever show?
        int wet = 0;
        for (int m = -1; m < 0x220; m++) {
            GfxWeather one = new GfxWeather(d); int s = GfxMaps.sun(m), got = one.at(m);
            if (got == GfxWeather.RAIN) { wet++; ok(s != 0 && GfxMaps.rains(m) && GfxMaps.air(m) == GfxWeather.NONE, "rain only outdoors where nothing else falls: " + Integer.toHexString(m)); }
            else ok(got == GfxMaps.air(m), "else the place's own: " + Integer.toHexString(m));
            if (s == 0) ok(got == GfxWeather.NONE && !GfxMaps.clouds(m), "no sky, no weather, no clouds: " + Integer.toHexString(m));
        }
        ok(wet > 20, "it can rain in a good many places: " + wet);

        // four places 0.61 had wrong: the Mandala Temple stands on the mountain, not in the desert; Southtown itself and the
        // wood by the Wind Palace (no names in Map names.csv) were taken for indoors, and so was one of the Pure Land's
        ok(GfxMaps.air(0x040) == GfxWeather.NONE && GfxMaps.rains(0x040) && GfxMaps.clouds(0x040), "no sand at the Mandala Temple, and rain now and then");
        for (int m : new int[] { 0x072, 0x03c }) ok(GfxMaps.sun(m) != 0 && GfxMaps.clouds(m) && GfxMaps.rains(m), "outdoors: " + Integer.toHexString(m));
        ok(GfxMaps.sun(0x0dc) != 0 && !GfxMaps.rains(0x0dc), "the Pure Land's: its light, no rain");

        // the real dice: a new place each time, indoors between, so every visit is its own roll
        GfxWeather r = new GfxWeather(new java.util.Random(61)); int rain = 0, all = 160000;
        for (int i = 0; i < all; i++) { if (r.at(FIELD) == GfxWeather.RAIN) rain++; r.at(INN); }
        double p = rain / (double) all, e = 1.0 / GfxWeather.ONE_IN;
        ok(Math.abs(p - e) < .004, "about one in " + GfxWeather.ONE_IN + ": " + p);
        System.out.printf("%d checks, %d failed; it can rain on %d maps; %.2f%% of arrivals (one in %d is %.2f%%)%n", n, bad, wet, p * 100, GfxWeather.ONE_IN, e * 100);
        System.exit(bad == 0 ? 0 : 1);
    }
}
