package com.jack.somdual;

import android.opengl.GLES20;
import java.nio.*;
import java.util.*;

/** 0.66's five effects on the PC's JVM, with StateTest's GL that only writes down what it is told: what WATER EFFECTS (rings), MAGIC LIGHTING (the spells' lights) and AMBIENT PARTICLES remember from
 *  picture to picture, through doors, fades, flashes, state loads and looping maps, and which effect belongs on which of the 512 maps. How they look: effectlook.py. Run by weather.sh. */
public final class LightTest {
    static final int WOOD = StateTest.WOOD, INN = StateTest.INN;
    static final java.io.ByteArrayOutputStream LOG = StateTest.LOG;
    static void ok(boolean a, String what) { StateTest.ok(a, what); }
    static GfxRenderer renderer(boolean rain) { return StateTest.renderer(rain); }

    static final int WET = 0x08b, HAUNTED = 0x01e, ALL = 8191;
    /** A picture w x h, all of it one byte of class, with feet { record, x, y, 1 in the air } and the spells' lights { x, y, sprites, spell, record } behind the classes, as the core packs them. */
    static ByteBuffer big(int map, int x, int y, int w, int h, int cls, int[][] feet, int[]... lights) {
        ByteBuffer p = ByteBuffer.allocateDirect(GfxRenderer.HEAD + w * h + 4 * lights.length).order(ByteOrder.nativeOrder()); int who = 0;
        int[] d = { GfxRenderer.MAGIC, w, h, 0, map, x, y, h / 2, 110, 15, 0 }; for (int i = 0; i < d.length; i++) p.putInt(i * 4, d[i]);
        for (int i = 0; i < w * h; i++) p.put(GfxRenderer.HEAD + i, (byte) cls);
        for (int i = 0; i < feet.length; i++) { int[] v = feet[i]; who |= 1 << v[0]; p.putInt(4 * (11 + i), v[1] + 512 | v[2] + 256 << 11 | 8 << 21 | 8 << 26 | v[3] << 31); }
        for (int i = 0; i < lights.length; i++) { int[] v = lights[i]; p.putInt(GfxRenderer.HEAD + w * h + 4 * i, v[0] + 64 | v[1] + 32 << 9 | v[2] << 17 | v[3] << 20 | v[4] << 26); }
        return p.putInt(12, GfxRenderer.FIELD | 8 | who << 8 | lights.length << 24);
    }
    static ByteBuffer pic(int w, int h, int v) { ByteBuffer b = ByteBuffer.allocateDirect(w * h * 2).order(ByteOrder.nativeOrder()); for (int i = 0; i < w * h; i++) b.putShort(i * 2, (short) v); return b; }
    static final ByteBuffer GREY = pic(400, 224, 0x8410), WHITE = pic(400, 224, 0xFFFF);
    static void draw(GfxRenderer r, ByteBuffer p, ByteBuffer pic, float dt) { LOG.reset(); int w = p.getInt(4), h = p.getInt(8); r.draw(p, pic, w, h, w, h, dt); GLES20.out.flush(); }
    static GfxRenderer renderer(boolean rain, int fx) { GfxRenderer r = renderer(rain); r.fx = fx; return r; }
    static Object field(GfxRenderer r, String f) { try { java.lang.reflect.Field q = GfxRenderer.class.getDeclaredField(f); q.setAccessible(true); return q.get(r); } catch (Exception e) { throw new RuntimeException(e); } }
    static float[] arr(GfxRenderer r, String f) { return ((float[]) field(r, f)).clone(); }
    /** What the last picture gave this uniform of the shaders whose name starts so, or null. */
    static float[] given(GfxRenderer r, String prog, String name) {
        for (Map.Entry<?, ?> e : ((Map<?, ?>) field(r, "progs")).entrySet()) if (e.getKey().toString().startsWith(prog)) {
            Integer at = ((GfxRenderer.Prog) e.getValue()).u.get(name); if (at == null) continue;
            for (String l : LOG.toString().split("\n")) if (l.startsWith("[\"uniform") && l.substring(l.indexOf(',') + 1).startsWith(at + ",")) { String[] v = l.replace("{\"f\":", "").replaceAll("[\\[\\]}]", "").split(","); int from = l.startsWith("[\"uniform4fv") ? 3 : 2; float[] g = new float[from == 3 ? v.length - 4 : v.length - 2]; for (int i = 0; i < g.length; i++) g[i] = Float.parseFloat(v[i + from]); return g; }
        }
        return null;
    }
    static int alive(GfxRenderer r) { int k = 0; float[] a = arr(r, "ring"); for (int i = 2; i < 30; i += 3) if (a[i] < 1) k++; return k; }
    /** The rings that came with the last picture: their place. */
    static List<float[]> born(GfxRenderer r) { List<float[]> l = new ArrayList<>(); float[] a = arr(r, "ring"); for (int i = 0; i < 30; i += 3) if (a[i + 2] == 0) l.add(new float[] { a[i], a[i + 1] }); return l; }

    static void rings() {
        final float F = 1 / 60f; final int B = 0xB1; int[][] none = {}; GfxRenderer r = renderer(false, GfxRenderer.WATER); int k = 0;
        for (int i = 0; i < 30; i++) { draw(r, big(WET, 100, 60, 192, 96, B, new int[][] { { 2, 60, 48, 0 } }), GREY, F); k += born(r).size(); }
        ok(k == 0 && alive(r) == 0, "in the water as the place comes up, standing: no ring, " + k);
        // three seconds' walk at a pixel and a half a picture: each at the feet, none less than 12 px or .32 s after the last
        float[] was = null; int since = 99, at = 0; boolean there = true, apart = true; k = 0;
        for (int i = 0; i < 80; i++) {
            int x = 60 + i * 3 / 2; draw(r, big(WET, 100, 60, 192, 96, B, new int[][] { { 2, x, 48, 0 } }), GREY, F); since++;
            for (float[] b : born(r)) { k++; there &= b[0] == 100 + x && b[1] == 60 + 47; if (was != null) apart &= Math.abs(b[0] - was[0]) >= 12 && since * F >= .30f; was = b; since = 0; }
            at = x;
        }
        ok(there && apart && k >= 3 && k <= 5, "walking through it: " + k + " rings in 1.3 s, each at the feet"); float[] w = given(r, "light", "uR"); ok(w != null && w.length == 40, "ten rings to the shader");
        k = 0; for (int i = 0; i < 126; i++) { draw(r, big(WET, 100, 60, 192, 96, B, new int[][] { { 2, at, 48, 0 } }), GREY, F); if (born(r).size() > 0) k = i + 1; }
        ok(k <= 20 && alive(r) == 0, "standing still: the last step's own (picture " + k + ") and no more, all gone in 2.1 s (" + alive(r) + " left)");
        // off the water and on it again; over it in the air; beside it
        for (int i = 0; i < 5; i++) draw(r, big(WET, 100, 60, 192, 96, 1 << 5, new int[][] { { 2, at, 48, 0 } }), GREY, F); ok(alive(r) == 0, "on dry ground: none");
        draw(r, big(WET, 100, 60, 192, 96, B, new int[][] { { 2, at + 4, 48, 0 } }), GREY, F); ok(born(r).size() == 1, "a step into it: one at once");
        for (int i = 0; i < 120; i++) draw(r, big(WET, 100, 60, 192, 96, 0x31, new int[][] { { 2, 20 + i, 48, 0 } }), GREY, F); ok(alive(r) == 0, "beside a river nobody wades in: none");
        r = renderer(false, GfxRenderer.WATER); k = 0; for (int i = 0; i < 120; i++) { draw(r, big(WET, 100, 60, 192, 96, B, new int[][] { { 7, 20 + i, 48, 1 } }), GREY, F); k += born(r).size(); } ok(k == 0, "flying over it: none, " + k);
        // round a looping map: a ring stays where it is on the ground as the camera's place starts again
        r = renderer(false, GfxRenderer.WATER); int cx = 460; draw(r, big(WET, cx, 60, 192, 96, 1 << 5, new int[][] { { 2, 96, 48, 0 } }), GREY, F); draw(r, big(WET, cx, 60, 192, 96, B, new int[][] { { 2, 96, 48, 0 } }), GREY, F);
        int one = -1; float[] a = arr(r, "ring"); for (int i = 2; i < 30; i += 3) if (a[i] == 0) one = i / 3; float x0 = one < 0 ? -1 : arr(r, "rings")[one * 4]; boolean on = one >= 0;
        for (int i = 1; i <= 40 && on; i++) { draw(r, big(WET, (cx + 3 * i) % 512, 60, 192, 96, B, none), GREY, F); on = Math.abs(arr(r, "rings")[one * 4] - (x0 - 3 * i)) < .01f; } ok(on, "over a looping map's seam: the ring goes on");
        // fifteen of them for four seconds; then somewhere else, and a state loaded
        r = renderer(false, GfxRenderer.WATER); int most = 0; for (int i = 0; i < 240; i++) { int[][] all = new int[15][]; for (int j = 0; j < 15; j++) all[j] = new int[] { j, 10 + (i * (1 + j % 3) + 11 * j) % 170, 20 + 4 * j, 0 }; draw(r, big(WET, 100, 60, 192, 96, B, all), GREY, F); most = Math.max(most, alive(r)); }
        ok(most == 10, "fifteen wading at once: ten rings at most, " + most); draw(r, big(INN, 100, 60, 192, 96, B, none).putInt(32, 8), GREY, F); ok(alive(r) == 0, "another room behind the dark: none left");
        r = renderer(false, GfxRenderer.WATER); for (int i = 0; i < 60; i++) draw(r, big(WET, 100, 60, 192, 96, B, new int[][] { { 2, 20 + 2 * i, 48, 0 } }), GREY, F); on = alive(r) > 0; r.anew(); draw(r, big(WET, 100, 60, 192, 96, B, new int[][] { { 2, 60, 48, 0 } }), GREY, F); ok(on && alive(r) == 0, "a state loaded: none left");
    }

    /** The strongest light there is, as the shader gets it: x, y in the picture and how strong. */
    static float[] top(GfxRenderer r) { float[] a = arr(r, "lamps"), b = { 0, 0, 0 }; for (int i = 0; i < 24; i += 4) if (a[i + 3] > b[2]) b = new float[] { a[i], a[i + 1], a[i + 3] }; return b; }
    static float strong(GfxRenderer r) { float[] a = arr(r, "lamp"); float m = 0; for (int i = 3; i < 24; i += 4) m = Math.max(m, a[i]); return m; }        // without its flicker
    static void lights() {
        final float F = 1 / 60f; final int L = 1 << 5, FIRE = 12, ICE = 6; int[][] none = {}; GfxRenderer r = renderer(false, GfxRenderer.SPELL);
        draw(r, big(WOOD, 100, 60, 192, 96, L, none), GREY, F); ok(top(r)[2] == 0, "no spell: no light"); int[] ball = { 80, 40, 4, FIRE, 5 }; float first = 0, full = 0;
        for (int i = 0; i < 12; i++) { draw(r, big(WOOD, 100, 60, 192, 96, L, none, ball), GREY, F); if (i == 0) first = top(r)[2]; full = top(r)[2]; }
        ok(first > .2f * full && first < .6f * full && full > .7f && full < 1.35f, "a fireball: up in a few pictures, " + first + " then " + full); ok(Math.abs(top(r)[0] - 80) < .01f && Math.abs(top(r)[1] - 40) < .01f, "where the core says");
        float lag = 0; for (int i = 1; i <= 30; i++) { ball[0] = 80 + 3 * i; draw(r, big(WOOD, 100, 60, 192, 96, L, none, ball), GREY, F); lag = Math.max(lag, Math.abs(ball[0] - top(r)[0])); } ok(lag > .5f && lag < 9, "after it as it flies at 3 px a picture: " + lag + " px behind at most");
        full = strong(r); float low = 9; for (int i = 0; i < 40; i++) { draw(r, i % 6 < 3 ? big(WOOD, 100, 60, 192, 96, L, none) : big(WOOD, 100, 60, 192, 96, L, none, ball), GREY, F); low = Math.min(low, strong(r)); } ok(low > .97f * full, "its sprites blink, 3 pictures of 6: the light stays, " + low);
        for (int i = 0; i < 4; i++) draw(r, big(WOOD, 100, 60, 192, 96, L, none, ball), GREY, F); int gone = 0; boolean on = true; float was = 9; for (int i = 1; i <= 40; i++) { draw(r, big(WOOD, 100, 60, 192, 96, L, none), GREY, F); float m = strong(r); on &= m <= was; was = m; if (gone == 0 && m < .05f * full) gone = i; }
        ok(on && gone >= 6 && gone <= 22, "after its last sprite: out in " + gone + " pictures"); ok(top(r)[2] == 0, "and nothing of it left");
        // two at once, each its own colour and place; the camera's scroll moves neither on the ground
        r = renderer(false, GfxRenderer.SPELL); int[] ice = { 150, 60, 5, ICE, 6 }; ball[0] = 40; for (int i = 0; i < 12; i++) draw(r, big(WOOD, 100, 60, 192, 96, L, none, ball, ice), GREY, F); float[] p = arr(r, "lamps"), h = arr(r, "hue"); int warm = 0, cold = 0;
        for (int i = 0; i < 24; i += 4) if (p[i + 3] > .3f) { if (h[i] > h[i + 2] + .3f && Math.abs(p[i] - 40) < 1) warm++; if (h[i + 2] > h[i] + .3f && Math.abs(p[i] - 150) < 1) cold++; } ok(warm == 1 && cold == 1, "fire and ice at once: one light each, warm and cool, in their places");
        // six is all there can be, one spell on many: a light each, none taking another's
        int[][] six = new int[6][]; for (int i = 0; i < 6; i++) six[i] = new int[] { 20 + 30 * i, 20 + 10 * i, 3, FIRE, 3 + i }; r = renderer(false, GfxRenderer.SPELL); for (int i = 0; i < 12; i++) draw(r, big(WOOD, 100, 60, 192, 96, L, none, six), GREY, F); int k = 0; p = arr(r, "lamps"); for (int i = 0; i < 24; i += 4) if (p[i + 3] > .3f) k++; ok(k == 6, "one spell on six: " + k + " lights");
        // the game's own fades and flashes; somewhere else; a state loaded
        draw(r, big(WOOD, 100, 60, 192, 96, L, none, six).putInt(36, 0), GREY, F); ok(top(r)[2] == 0, "none on a picture faded to black"); draw(r, big(WOOD, 100, 60, 192, 96, L, none, six), WHITE, F); ok(top(r)[2] == 0, "none on a flash"); draw(r, big(WOOD, 100, 60, 192, 96, L, none, six), GREY, F); ok(top(r)[2] > .5f, "there again after it");
        draw(r, big(INN, 100, 60, 192, 96, L, none).putInt(32, 8), GREY, F); draw(r, big(INN, 100, 60, 192, 96, L, none), GREY, F); ok(top(r)[2] == 0, "another room behind the dark: none left"); for (int i = 0; i < 12; i++) draw(r, big(INN, 100, 60, 192, 96, L, none, six), GREY, F); r.anew(); draw(r, big(INN, 100, 60, 192, 96, L, none), GREY, F); ok(top(r)[2] == 0, "a state loaded: none left");
        boolean all = true; for (int s = 0; s < 42; s++) { int c = GfxMaps.spell(s), pc = c >>> 24, m = Math.max(c >> 16 & 255, Math.max(c >> 8 & 255, c & 255)); all &= pc >= 20 && pc <= 100 && m >= 0xA0; } ok(all && GfxMaps.spell(42) == 0 && GfxMaps.spell(63) == 0 && GfxMaps.spell(-1) == 0, "all 42 spells have a light, and nothing else has");
    }

    /** The particles of the last picture: x, y, how big, how bright. */
    static float[][] motes(GfxRenderer r) { int n = 0; for (String l : LOG.toString().split("\n")) if (l.startsWith("[\"drawArrays\",4,")) n = Integer.parseInt(l.replaceAll("[\\[\\]]", "").split(",")[3]) / 6; float[] a = arr(r, "mote"); float[][] m = new float[n][]; for (int i = 0; i < n; i++) m[i] = Arrays.copyOfRange(a, 4 * i, 4 * i + 4); return m; }
    static void particles() {
        final float F = 1 / 60f; int[][] none = {};
        for (int map : new int[] { HAUNTED, WOOD }) {
            GfxRenderer r = renderer(false, GfxRenderer.MOTES); int cx = 400, lost = 0, most = 0, least = 99; float[][] was = null; int old = cx; float top = 0;
            for (int i = 0; i < 200; i++) {      // three pixels a picture to the right, over the seam of a map 512 across
                draw(r, big(map, cx % 512, 60, 400, 224, 1 << 5, none), GREY, F); float[][] m = motes(r); if (i > 60) { most = Math.max(most, m.length); least = Math.min(least, m.length); }
                if (i > 60) for (float[] a : was) if (Math.abs(a[3]) > .1f && a[0] > 5 && a[0] < 395 && a[1] > -5 && a[1] < 229) { boolean found = false; for (float[] b : m) found |= Math.abs(b[0] + cx - a[0] - old) < .6f && Math.abs(b[1] - a[1]) < .6f && Math.abs(b[3] - a[3]) < .06f; if (!found) lost++; }
                for (float[] a : m) top = Math.max(top, Math.abs(a[3])); was = m; old = cx; cx += 3;
            }
            ok(lost == 0 && least >= 10 && most <= 48 && top <= 1.01f, Integer.toHexString(map) + ": the particles stay with the map, the seam too (" + lost + " lost; " + least + " to " + most + " at once, " + top + " at most)");
        }
        GfxRenderer r = renderer(false, GfxRenderer.MOTES); for (int i = 0; i < 300; i++) draw(r, big(HAUNTED, 0, 0, 400, 224, 1 << 5, none), GREY, F); int n = motes(r).length; draw(r, big(INN, 100, 60, 400, 224, 1 << 5, none).putInt(32, 8), GREY, F); ok(n > 10 && motes(r).length == 0, "into a house: none from the first picture");
        r = renderer(true, GfxRenderer.MOTES | GfxRenderer.WEATHER); n = 0; for (int i = 0; i < 120; i++) { draw(r, big(WOOD, 100, 60, 400, 224, 1 << 5, none), GREY, F); n += motes(r).length; } ok(n == 0, "no pollen in the rain, " + n); r = renderer(false, GfxRenderer.MOTES | GfxRenderer.WEATHER); for (int i = 0; i < 120; i++) draw(r, big(WOOD, 100, 60, 400, 224, 1 << 5, none), GREY, F); ok(motes(r).length > 5, "and out of it there is");
        // under a roof none in the solid dark round the walls, and all of them inside
        ByteBuffer half = pic(400, 224, 0x8410); for (int y = 0; y < 224; y++) for (int x = 0; x < 200; x++) half.putShort((y * 400 + x) * 2, (short) 0x1042); r = renderer(false, GfxRenderer.MOTES); int in = 0, out = 0; float edge = 0;
        for (int i = 0; i < 600; i++) { draw(r, big(WET, i, 60, 400, 224, 2 << 5, none), half, F); for (float[] a : motes(r)) { if (a[0] > 210) in++; else if (a[0] < 192) out++; else edge = Math.max(edge, Math.abs(a[3])); } } ok(out == 0 && in > 3000 && edge < .9f, "in a palace: inside the walls only (" + in + " in, " + out + " out)");
    }

    /** Every map there is, everything on: what is drawn there. */
    static void places() {
        final float F = 1 / 60f; int hot = 0, wood = 0, air = 0, sky = 0; boolean fits = true;
        for (int m = 0; m < 0x200; m++) {
            boolean sun = GfxMaps.sun(m) != 0, h = GfxMaps.hot(m), t = GfxMaps.woods(m); int[] f = GfxMaps.floats(m); if (sun) sky++; if (h) hot++; if (t) wood++; if (f != null) air++;
            fits &= !(h && t) && (sun || !h && !t) && !(h && f != null); if (f != null) fits &= f[2] > 0 && f[2] <= 64 && f[3] > 0 && f[3] <= 100 && f[4] > 0 && f[4] <= 100 && Math.abs(f[5]) <= 80 && Math.abs(f[6]) <= 80;
            GfxRenderer r = renderer(false, ALL); for (int i = 0; i < 2; i++) draw(r, big(m, 100, 60, 64, 32, 1 << 5, new int[0][]), GREY, 1f); String name = Integer.toHexString(m); boolean haze = false, mote = false;
            for (Object k : ((Map<?, ?>) field(r, "progs")).keySet()) { String s = k.toString(); if (s.startsWith("final")) haze |= (Integer.parseInt(s.substring(5).split("/")[0]) & GfxRenderer.HEAT) != 0; mote |= s.startsWith("mote"); }
            ok(haze == h, name + ": heat haze in the desert alone"); ok(!mote || f != null, name + ": particles where they belong"); float[] b = given(r, "light", "uB"); ok(b != null && (b[0] > .5f) == t && (t || b[0] == 0), name + ": the leaves' light in the woods alone " + Arrays.toString(b));
        }
        ok(fits && sky > 120 && hot > 15 && wood > 20 && air > 60, "of 512 maps " + sky + " have a sky, " + hot + " are hot, " + wood + " wooded, " + air + " with something in the air");
        for (int m : new int[] { 0x103, 0x083, 0x044, 0x04c, 0x03e }) ok(!GfxMaps.woods(m), "no wood: " + Integer.toHexString(m)); for (int m : new int[] { 0x01c, 0x01d, 0x01e, 0x01f }) ok(!GfxMaps.woods(m) && GfxMaps.floats(m) != null, "the Haunted Forest has its lights and no sun through the leaves");
        // rain takes the sun away: no dapple; a flash of the game's own is left as it is
        GfxRenderer r = renderer(true, ALL); for (int i = 0; i < 60; i++) draw(r, big(WOOD, 100, 60, 64, 32, 1 << 5, new int[0][]), GREY, F); float[] b = given(r, "light", "uB"); ok(b[0] == 0, "in the rain no dapple");
        r = renderer(false, ALL); for (int i = 0; i < 30; i++) draw(r, big(WOOD, 100, 60, 64, 32, 1 << 5, new int[0][]), GREY, F); draw(r, big(WOOD, 100, 60, 64, 32, 1 << 5, new int[0][]), WHITE, F); b = given(r, "light", "uB"); ok(b[0] == 0 && given(r, "light", "uW")[0] == 0, "none of it on a flash");
        ByteBuffer snow = pic(64, 32, 0xFFFF); for (int i = 0; i < 64 * 32; i++) if (i % 5 < 2) snow.putShort(i * 2, (short) 0xC618); draw(r, big(WOOD, 100, 60, 64, 32, 1 << 5, new int[0][]), snow, F); ok(given(r, "light", "uB")[0] > .5f, "snow is no flash");
    }

    public static void main(String[] a) {
        rings(); lights(); particles(); places();
        System.out.println(StateTest.n + " checks of 0.66's effects, " + StateTest.bad + " failed"); System.exit(StateTest.bad == 0 ? 0 : 1);
    }
}
