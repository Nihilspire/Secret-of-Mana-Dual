package com.jack.somdual;

import android.opengl.GLES20;
import java.io.*;
import java.nio.*;
import java.nio.file.*;

/** Runs GfxRenderer's own code over frames from the driver ("gfx FILE": the packet, then the picture as RGB565, then since 0.66 the packet's last ints, the spells' lights) and writes its GL calls for replay.html.
 *  GfxRun out.jsonl WxH JOB ...     a JOB is NAME:fx:screen:settle:FILE[,FILE...]   fx = GfxRenderer's bits (and 65536: WEATHER rains where it can, else never), screen 0-3
 *  Each job's first file is drawn "settle" times (1/60 s each, or as settle@SECONDS says; the slow things ease in; with an n before it by a renderer of the job's own, its clock at 0), the others once each, as a film; the picture is taken after the last,
 *  or with settle < 0 after every file of a film. One renderer for all jobs, as the app keeps one while the settings change. */
public class GfxRun {
    /** WEATHER's rain when a test asks for it (fx bit 65536), else never. */
    static GfxWeather weather(final boolean rain) { return new GfxWeather(new java.util.Random() { @Override public int nextInt(int n) { return rain ? 0 : n - 1; } }); }
    public static void main(String[] a) throws Exception {
        GLES20.out = new PrintStream(new BufferedOutputStream(new FileOutputStream(a[0]), 1 << 20));
        int vw = Integer.parseInt(a[1].split("x")[0]), vh = Integer.parseInt(a[1].split("x")[1]);
        GfxRenderer one = new GfxRenderer(); one.start();
        for (int i = 2; i < a.length; i++) {
            String[] j = a[i].split(":"); GfxRenderer r = one; if (j[3].startsWith("n")) { r = new GfxRenderer(); r.start(); j[3] = j[3].substring(1); } r.fx = Integer.parseInt(j[1]) & 0xFFFF; r.weather = weather((Integer.parseInt(j[1]) & 65536) != 0); r.screen = Integer.parseInt(j[2]);
            r.anew();
            String[] s = j[3].split("@"); int settle = Integer.parseInt(s[0]); float dt = s.length > 1 ? Float.parseFloat(s[1]) : 1 / 60f; boolean each = settle < 0; settle = Math.abs(settle);
            String[] f = j[4].split(",");
            for (int k = 0; k < f.length; k++) {
                byte[] b = Files.readAllBytes(Paths.get(f[k]));
                ByteBuffer all = ByteBuffer.allocateDirect(b.length).order(ByteOrder.nativeOrder()); all.put(b); all.position(0);
                int w = all.getInt(4), h = all.getInt(8), n = GfxRenderer.HEAD + w * h, tail = 4 * (all.getInt(12) >> 24 & 7), end = b.length - tail, pw = (end - n) / 2 / h;
                ByteBuffer pack = ByteBuffer.allocateDirect(n + tail).order(ByteOrder.nativeOrder()); pack.put(b, 0, n).put(b, end, tail).position(0);       // in the app the lights lie right behind the classes
                all.limit(end); all.position(n); ByteBuffer pic = all.slice().order(ByteOrder.nativeOrder());
                for (int t = 0; t < (k == 0 ? settle : 1); t++) r.draw(pack, pic, pw, h, vw, vh, dt);
                if (each || k == f.length - 1) GLES20.log("SHOT", each ? j[0] + "_" + k : j[0]);
            }
        }
        GLES20.out.close();
        System.out.println("live GL objects " + GLES20.live);
    }
}