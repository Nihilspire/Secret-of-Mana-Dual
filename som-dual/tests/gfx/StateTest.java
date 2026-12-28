package com.jack.somdual;

import android.opengl.GLES20;
import java.io.*;
import java.nio.*;
import java.util.*;

/** What GfxRenderer remembers from picture to picture (0.62), on the PC's JVM with a GL that only writes down what it is told
 *  (mkstub.py): the map's light and weather through doors, pictures that say nothing and looping maps, and the clock. Every fault
 *  here was in 0.61. Since 0.64 each shadow too: there at once under whoever comes, eased for whoever was there; since 0.65 the long one
 *  gone while its owner is in the air. 0.66's effects: LightTest.java. Run by weather.sh. */
public final class StateTest {
    static int n, bad;
    static void ok(boolean a, String what) { n++; if (!a) { bad++; System.out.println("FAILED: " + what); } }

    static final int W = 16, H = 8, WOOD = 0x010, INN = 0x103, SNOW = 0x04d, ALL = 255;
    static final ByteArrayOutputStream LOG = new ByteArrayOutputStream();
    static final ByteBuffer PIC = ByteBuffer.allocateDirect(W * H * 2).order(ByteOrder.nativeOrder());

    static ByteBuffer pack(int map, int x, int y, int light) {
        ByteBuffer p = ByteBuffer.allocateDirect(GfxRenderer.HEAD + W * H).order(ByteOrder.nativeOrder());
        int[] h = { GfxRenderer.MAGIC, W, H, GfxRenderer.FIELD | 8, map, x, y, 4, light, 15, 0 };
        for (int i = 0; i < h.length; i++) p.putInt(i * 4, h[i]);
        for (int i = 0; i < W * H; i++) p.put(GfxRenderer.HEAD + i, (byte) (1 << 5));
        return p;
    }
    static ByteBuffer plain() { ByteBuffer p = ByteBuffer.allocateDirect(GfxRenderer.HEAD + W * H); GfxRenderer.plain(p, W, H); return p; }

    static GfxRenderer renderer(final boolean rain) {
        GLES20.out = new PrintStream(LOG); GfxRenderer r = new GfxRenderer(); r.start(); r.fx = ALL;
        r.weather = new GfxWeather(new Random() { @Override public int nextInt(int k) { return rain ? 0 : k - 1; } }); return r;
    }
    static void draw(GfxRenderer r, ByteBuffer p, float dt) { LOG.reset(); r.draw(p, PIC, W, H, 48, 24, dt); GLES20.out.flush(); }
    static float get(GfxRenderer r, String f) { try { java.lang.reflect.Field q = GfxRenderer.class.getDeclaredField(f); q.setAccessible(true); return ((Number) q.get(r)).floatValue(); } catch (Exception e) { throw new RuntimeException(e); } }
    /** Where the last picture put what is fixed to the ground: uP's x and y, the one place in the shaders that has them (w, h after them tell it from the rest). */
    static float[] place() {
        float[] at = null;
        for (String l : LOG.toString().split("\n")) if (l.startsWith("[\"uniform4f\"")) {
            String[] v = l.replaceAll("[\\[\\]]", "").split(","); float[] g = { Float.parseFloat(v[2]), Float.parseFloat(v[3]) };
            if (Float.parseFloat(v[4]) == W && Float.parseFloat(v[5]) == H && !(g[0] == 0 && g[1] == 0)) { if (at != null) ok(Arrays.equals(at, g), "rays, clouds and weather in one place"); at = g; }
        }
        return at;
    }

    /** A picture with shadows in it (0.64), as the core packs them; each { record, x, y, reach left, right, the soft spot's middle, half its width, how much of 7 } and, in the air (0.65), 1. */
    static ByteBuffer feet(int map, int light, int[]... all) {
        ByteBuffer p = pack(map, 100, 60, light); int who = 0; long[] more = new long[3];
        for (int i = 0; i < all.length; i++) {
            int[] v = all[i]; who |= 1 << v[0]; more[i / 5] |= (long) ((v[5] + 32) / 2 | (v[6] - 4) / 2 << 5 | v[7] << 9) << i % 5 * 12;
            p.putInt(4 * (11 + i), v[1] + 512 | v[2] + 256 << 11 | v[3] / 2 << 21 | v[4] / 2 << 26 | (v.length > 8 ? v[8] << 31 : 0));
        }
        for (int i = 0; i < 3; i++) p.putLong(4 * 26 + 8 * i, more[i]);
        return p.putInt(12, p.getInt(12) | who << 8);
    }
    /** What the last picture's shadows were drawn from: every foot's x, y, left, right, then every foot's middle, half width, how much, and the record + 1 with how much of its long shadow lies as the fraction, .9 all of it (0.64: 0). A build before 0.64 has only the first. */
    static float[][] cast() {
        List<float[]> all = new ArrayList<>();
        for (String l : LOG.toString().split("\n")) if (l.startsWith("[\"uniform4fv\"")) {
            String[] v = l.substring(l.indexOf("\"f\":[") + 5, l.indexOf("]}")).split(","); float[] g = new float[v.length];
            for (int i = 0; i < g.length; i++) g[i] = Float.parseFloat(v[i]); all.add(g);
        }
        return all.toArray(new float[0][]);
    }
    static boolean at(int i, float mid, float half, float much, float give) { float[] e = cast()[1]; return Math.abs(e[4 * i] - mid) <= give && Math.abs(e[4 * i + 1] - half) <= give && Math.abs(e[4 * i + 2] - much) <= give; }

    /** Whose own pixels foot i's long shadow is made of, and how much of it lies (0 to 1). */
    static int whose(int i) { return (int) Math.floor(cast()[1][4 * i + 3]) - 1; }
    static float lies(int i) { float v = cast()[1][4 * i + 3]; return (v - (float) Math.floor(v)) / .9f; }

    /** 0.65: in the air no long shadow, only the soft one under them; and one that goes stays where and as wide as it was. */
    static void air() {
        final float F = 1 / 60f; int[] bee = { 7, 100, 100, 16, 20, 4, 12, 7 }, up = { 7, 100, 100, 16, 20, 0, 14, 7, 1 }, rabite = { 3, 180, 120, 16, 16, -4, 18, 7 }, dying = { 3, 180, 120, 4, 4, 0, 8, 0 };
        GfxRenderer r = renderer(false); draw(r, feet(WOOD, 110, rabite, bee), F); if (cast().length != 2) return;
        ok(whose(0) == 3 && whose(1) == 7, "each long shadow made of its owner's pixels: " + whose(0) + ", " + whose(1)); ok(Math.abs(lies(0) - 1) < 1e-4f && Math.abs(lies(1) - 1) < 1e-4f, "on the ground: all of it");
        // off the ground: gone in a few pictures, the soft one eased over to the game's own oval
        float was = 1; boolean on = true; int gone = 0; for (int i = 1; i <= 8; i++) { draw(r, feet(WOOD, 110, rabite, up), F); float m = lies(1); on &= m < was || m < .01f; if (gone == 0 && m < .05f) gone = i; was = m; }
        ok(on && gone >= 2 && gone <= 5, "leaving the ground: gone in " + gone + " pictures"); ok(Math.abs(lies(0) - 1) < 1e-4f && at(0, -4, 19, 1, 0), "nobody else's touched by it"); ok(at(1, 0, 15, 1, .7f), "the soft one goes over to the oval");
        // down again: back over more pictures than it went in, never past all of it
        float step = 0; int whole = 0; on = true; for (int i = 1; i <= 30; i++) { draw(r, feet(WOOD, 110, rabite, bee), F); float m = lies(1); on &= m >= was - 1e-5f && m <= 1.0001f; step = Math.max(step, m - was); if (whole == 0 && m > .95f) whole = i; was = m; }
        ok(on && whole > gone + 2 && whole <= 20 && step < .35f, "landing: whole again after " + whole + ", " + step + " in one at most"); ok(whose(1) == 7, "still made of the same one's pixels");
        // one that has just come is as it is at once; and so after a state is loaded
        r = renderer(false); draw(r, feet(WOOD, 110, up), F); ok(lies(0) == 0 && at(0, 0, 15, 1, 0), "come flying: none from the first picture"); draw(r, feet(WOOD, 110, up), F); ok(lies(0) == 0, "and none after"); r.anew(); draw(r, feet(WOOD, 110, bee), F); ok(Math.abs(lies(0) - 1) < 1e-4f, "a state loaded, on the ground: all of it at once");
        // killed: it goes in a few pictures, and neither grows with the burst nor slides on the way
        r = renderer(false); draw(r, feet(WOOD, 110, rabite), F); on = true; was = 1; for (int i = 0; i < 8; i++) { draw(r, feet(WOOD, 110, dying), F); float[] e = cast()[1]; on &= e[0] == -4 && e[1] == 19 && (e[2] < was || e[2] < .01f); was = e[2]; }
        ok(on && was < .01f, "killed: gone in eight pictures, where and as wide as it was"); draw(r, feet(WOOD, 110), F); draw(r, feet(WOOD, 110, bee), F); ok(at(0, 4, 13, 1, 0) && whose(0) == 7, "whoever comes next: their own at once");
        // the widest there is: a boss's own oval
        int[] boss = { 9, 200, 120, 62, 62, 0, 34, 7, 1 }; r = renderer(false); draw(r, feet(WOOD, 110, boss), F); ok(at(0, 0, 35, 1, 0), "a boss's: as wide as the core says, " + cast()[1][1]);
    }

    static void shadows() {
        final float F = 1 / 60f; int[] boy = { 0, 100, 100, 16, 20, 0, 12, 7 }, girl = { 5, 180, 120, 14, 16, 4, 14, 7 }, turned = boy.clone(), inside = boy.clone(); turned[5] = 10; inside[7] = 0;
        GfxRenderer r = renderer(false); draw(r, feet(WOOD, 110, boy, girl), F);
        ok(cast().length == 2, "where each shadow lies, sent beside the feet"); if (cast().length != 2) return;
        float[] f = cast()[0]; ok(f[0] == 100 && f[1] == 100 && f[2] == 16 && f[3] == 20 && f[4] == 180 && f[5] == 120, "the feet as the core has them");
        ok(at(0, 0, 13, 1, 0) && at(1, 4, 15, 1, 0), "whoever comes: there at once"); ok(cast()[1][4 * 2 + 2] == 0, "none where there is nobody");
        // a turn on the spot, a step: over to it in a few pictures, never past it, as fast at 30 a second
        float was = 0; boolean on = true; float[] way = new float[13];
        for (int i = 0; i < 13; i++) { draw(r, feet(WOOD, 110, turned, girl), F); float m = way[i] = cast()[1][0]; on &= m > was && m <= 10 && m - was < 3; was = m; }
        ok(on && way[0] > 1 && way[12] > 9.5f, "a new pose: eased over, " + way[0] + " of 10 px in the first picture, " + way[12] + " after 13"); ok(at(1, 4, 15, 1, 0), "nobody else moved by it");
        r = renderer(false); draw(r, feet(WOOD, 110, boy), 2 * F); for (int i = 0; i < 6; i++) draw(r, feet(WOOD, 110, turned), 2 * F); ok(Math.abs(cast()[1][0] - way[11]) < .01f, "as fast at 30 pictures a second");
        // in at a door: gone in a few pictures, and there again as quickly
        r = renderer(false); draw(r, feet(WOOD, 110, boy, girl), F); draw(r, feet(WOOD, 110, inside, girl), F); float one = cast()[1][2]; for (int i = 0; i < 6; i++) draw(r, feet(WOOD, 110, inside, girl), F);
        ok(one > .3f && one < .7f && cast()[1][2] < .01f && at(1, 4, 15, 1, 0), "in at a door: gone in seven pictures, " + one + " after one"); for (int i = 0; i < 7; i++) draw(r, feet(WOOD, 110, boy, girl).putInt(36, 9), F); ok(at(0, 0, 13, 1, .02f), "and back as the picture lights up again");
        // behind something: gone as quickly, back only after a moment, and then gently; so a swing behind a fence, whose poses show the feet for a few pictures at a time, never blinks
        int[] some = boy.clone(); some[7] = 2; r = renderer(false); draw(r, feet(WOOD, 110, boy), F); for (int i = 0; i < 12; i++) draw(r, feet(WOOD, 110, some), F); float low = cast()[1][2]; ok(Math.abs(low - 2 / 7f) < .005f, "behind something: down to 2 of 7, " + low);
        float top = 0, bottom = 1; for (int i = 0; i < 90; i++) { draw(r, feet(WOOD, 110, i % 11 < 7 ? some : boy), F); float m = cast()[1][2]; top = Math.max(top, m); bottom = Math.min(bottom, m); } ok(top - bottom < .01f, "feet seen for 4 pictures in 11: the shadow stays, " + bottom + " to " + top);
        for (int i = 0; i < 3; i++) draw(r, feet(WOOD, 110, some), F); float had = cast()[1][2], step = 0; int first = 0, whole = 0; for (int i = 1; i <= 60; i++) { draw(r, feet(WOOD, 110, boy), F); float m = cast()[1][2]; step = Math.max(step, m - had); if (m > had + .001f && first == 0) first = i; if (m > .95f && whole == 0) whole = i; had = m; }
        ok(first >= 9 && first <= 11 && whole > first + 8 && whole <= 30 && step < .13f && had <= 1, "out from behind it: more from picture " + first + ", whole by " + whole + ", " + step + " in one at most");
        r = renderer(false); draw(r, feet(WOOD, 110, some), 2 * F); for (int i = 0; i < 15; i++) draw(r, feet(WOOD, 110, boy), 2 * F); float slow = cast()[1][2]; ok(slow > .93f && slow < 1, "as fast at 30 pictures a second: " + slow + " after half a second"); r = renderer(false); draw(r, feet(WOOD, 110, some), F); draw(r, feet(INN, 8, boy), F); ok(at(0, 0, 13, 1, 0), "from behind something into another room: all of it at once"); r = renderer(false); draw(r, feet(WOOD, 110, boy, girl), F);
        // by the record: the first of the list walks off, the other keeps theirs; back, it is there at once
        draw(r, feet(WOOD, 110, turned, girl), F); draw(r, feet(WOOD, 110, girl), F); ok(at(0, 4, 15, 1, 0), "one gone from the list: the next keeps their own"); draw(r, feet(WOOD, 110, turned, girl), F); ok(at(0, 10, 13, 1, 0) && at(1, 4, 15, 1, 0), "come back: there at once");
        // another room behind the dark, a state loaded, a menu of the game's own between: nothing to ease from
        draw(r, feet(INN, 8, boy), F); ok(at(0, 0, 13, 1, 0), "another room: there at once"); r.anew(); draw(r, feet(INN, 90, turned), F); ok(at(0, 10, 13, 1, 0), "a state loaded: there at once");
        ByteBuffer menu = pack(INN, 100, 60, 90); menu.putInt(12, 0); draw(r, menu, F); draw(r, feet(INN, 90, boy), F); ok(at(0, 0, 13, 1, 0), "after a menu: there at once");
        // everybody there can be, each their own
        int[][] all = new int[15][]; for (int i = 0; i < 15; i++) all[i] = new int[] { i, 20 + 25 * i, 40 + 10 * i, 10 + 2 * i, 40 - 2 * i, 2 * i - 14, 8 + 2 * (i % 12), 1 + i % 7 };
        r = renderer(false); draw(r, feet(WOOD, 110, all), F); on = true; for (int i = 0; i < 15; i++) on &= at(i, all[i][5], all[i][6] + 1, all[i][7] / 7f, 1e-5f) && cast()[0][4 * i] == all[i][1] && cast()[0][4 * i + 1] == all[i][2] && cast()[0][4 * i + 2] == all[i][3] && cast()[0][4 * i + 3] == all[i][4];
        ok(on, "fifteen at once, each their own"); on = true; for (int i = 0; i < 15; i++) on &= whose(i) == i && Math.abs(lies(i) - 1) < 1e-4f; ok(on, "and each made of their own pixels");
    }

    public static void main(String[] a) throws Exception {
        shadows(); air();
        final float F = 1 / 60f;
        // a door: the old light until the dark, the new one's behind it
        GfxRenderer r = renderer(true);
        for (int i = 0; i < 30; i++) draw(r, pack(WOOD, 100, 60, 110), F);
        ok(get(r, "airOf") == GfxWeather.RAIN && get(r, "airOn") == 1 && get(r, "dryOn") == 0 && get(r, "cloudOn") == 0, "rain: all there at once, no sun, no clouds");
        draw(r, pack(INN, 100, 60, 90), F); ok(get(r, "lastMap") == WOOD && get(r, "airOn") > .99f, "the number changes in the light: still raining");
        draw(r, pack(INN, 100, 60, 8), F); ok(get(r, "lastMap") == INN && get(r, "airOn") == 0 && get(r, "sunOn") == 0, "behind the dark: indoors");

        // pictures that say nothing (only SCREEN LOOK on, or the first after a switch)
        r = renderer(true); for (int i = 0; i < 60; i++) draw(r, pack(WOOD, 100, 60, 110), F);
        float light = get(r, "light"), sun = get(r, "sunOn"), focus = get(r, "focus");
        for (int i = 0; i < 300; i++) draw(r, plain(), F);
        ok(get(r, "lastMap") == WOOD && get(r, "airOn") == 1 && get(r, "light") == light && get(r, "sunOn") == sun && get(r, "focus") == focus, "five seconds of them: nothing forgotten");
        draw(r, pack(WOOD, 100, 60, 110), F); ok(get(r, "airOn") == 1 && get(r, "light") == light, "still raining after them");
        for (int i = 0; i < 30; i++) draw(r, plain(), F);
        draw(r, pack(INN, 100, 60, 90), F); ok(get(r, "lastMap") == INN && get(r, "sunOn") == 0 && get(r, "airOn") == 0, "somewhere else after them: known at once");
        r = renderer(true); for (int i = 0; i < 30; i++) draw(r, plain(), F);
        draw(r, pack(WOOD, 100, 60, 110), F); ok(get(r, "lastMap") == WOOD && get(r, "sunOn") == 1 && get(r, "airOn") == 1, "the first effect after a look alone: known at once");

        // round a looping map 512 across and 640 down, both ways, 3 px a picture: what is fixed to the ground just goes on
        for (int way = -1; way <= 1; way += 2) {
            r = renderer(true); float[] last = null; int x = 300, y = 300; boolean on = true;
            for (int i = 0; i < 900; i++) {
                draw(r, pack(WOOD, x, y, 110), F); float[] p = place();
                if (last != null) on &= Math.abs(p[0] - last[0] - 3 * way) < .01f && Math.abs(p[1] - last[1] - 2 * way) < .01f;
                last = p; x = Math.floorMod(x + 3 * way, 512); y = Math.floorMod(y + 2 * way, 640);
            }
            ok(on, "round a looping map " + (way > 0 ? "right and down" : "left and up") + ": no jump at the seam");
        }
        r = renderer(false); draw(r, pack(WOOD, 400, 200, 110), F); draw(r, pack(WOOD, 403, 200, 110), F); draw(r, pack(INN, 100, 60, 8), F); draw(r, pack(WOOD, 40, 30, 8), F);
        ok(place()[0] == 40 && place()[1] == 30, "a new map starts from its own place");

        // the clock comes round after a thousand turns: every rate in the shaders fits, so nothing jumps there
        r = renderer(false); draw(r, pack(SNOW, 100, 60, 110), 6283.1f); draw(r, pack(SNOW, 100, 60, 110), .2f); ok(Math.abs(get(r, "time") - .1f) < .01f, "it comes round: " + get(r, "time"));
        StringBuilder all = new StringBuilder(); for (java.lang.reflect.Field f : GfxRenderer.class.getDeclaredFields()) if (f.getType() == String.class) { f.setAccessible(true); all.append(f.get(null)).append('\n'); }
        java.util.regex.Matcher m = java.util.regex.Pattern.compile("(?:uTime|uW\\.y|\\bT) \\* (\\(1\\.1 \\+ floor\\(o\\.y \\* 100\\.\\) \\* \\.01\\)|[0-9.]+|[^ ;,)]+)").matcher(all); int rates = 0;
        while (m.find()) {
            String s = m.group(1); rates++; if (s.startsWith("(")) continue;                                 // a hundredth more or less: fits
            double k; try { k = Double.parseDouble(s) * 1000; } catch (NumberFormatException e) { ok(false, "a rate that isn't a number: " + s); continue; }
            ok(Math.abs(k - Math.round(k)) < 1e-6, "a rate of no more than three places: " + s);
        }
        ok(rates >= 9, "the shaders' rates found: " + rates);
        ok(all.indexOf("float t = uW.y * 2.5 ") > 0 && all.indexOf("mod(floor(t), 68.)") > 0 && Math.abs(6283.2 * 2.5 / 68 - 231) < 1e-3, "the rings' own round goes into the clock's");

        // the rain falls along its streaks: their cells lean, so its layers go down them and not across
        java.lang.reflect.Field d = GfxRenderer.class.getDeclaredField("DRIFT"); d.setAccessible(true); float[] v = ((float[][]) d.get(null))[GfxWeather.RAIN];
        ok(v[0] == 0 && v[2] == 0 && v[1] < 0 && v[3] < 0, "the rain falls along its streaks");

        System.out.println(n + " checks of what the effects remember, " + bad + " failed"); System.exit(bad == 0 ? 0 : 1);
    }
}
