package com.jack.somdual;

import android.app.ActivityManager;
import android.app.ApplicationExitInfo;
import android.content.Context;
import android.content.SharedPreferences;
import android.os.Build;
import java.io.ByteArrayOutputStream;
import java.io.File;
import java.io.FileInputStream;
import java.io.FileOutputStream;
import java.io.InputStream;
import java.io.PrintWriter;
import java.io.StringWriter;
import java.util.ArrayList;
import java.util.List;

/** Why the last run stopped (0.6). 0.5 crashed in its first-start capture on a phone, and no PC here runs Android, so the app says it itself:
 *  gbjni.c's signal handler for a crash in the core, a Java handler for an exception, and on Android 11 and up the system's own record of the last
 *  exit, with its tombstone's frames. The launcher shows a short version on the next start; the whole of it goes to last-crash.txt in
 *  Android/data/com.jack.somdual/files. */
final class Crash {
    static File dir, outDir;
    static volatile String stage = "start";

    static void install(Context c) {
        dir = c.getFilesDir();
        File ext = c.getExternalFilesDir(null);
        outDir = ext != null ? ext : dir;
        Native.crashSetup(new File(dir, "crash-native.txt").getAbsolutePath());
        final Thread.UncaughtExceptionHandler prev = Thread.getDefaultUncaughtExceptionHandler();
        Thread.setDefaultUncaughtExceptionHandler(new Thread.UncaughtExceptionHandler() {
            public void uncaughtException(Thread t, Throwable e) {
                try {
                    StringWriter sw = new StringWriter();
                    e.printStackTrace(new PrintWriter(sw));
                    write(new File(dir, "crash-java.txt"), "thread " + t.getName() + "\nwhile " + stage + "\n" + sw);
                } catch (Throwable ignored) {}
                if (prev != null) prev.uncaughtException(t, e);
            }
        });
    }

    /** What the app is doing now, in a few words, for a report. */
    static void stage(String s) { stage = s; Native.stage(s); }

    /** Something that went wrong without stopping the app (a page's renderer gone, a capture's exception), for the next report. */
    static void note(String s) {
        try {
            File f = new File(dir, "crash-other.txt");
            String old = read(f);
            write(f, (old == null ? "" : old) + s + "\n");
        } catch (Throwable ignored) {}
    }

    /** Short lines for the launcher, empty when the last run ended normally. Each report is told once. */
    static List<String> collect(Context c, SharedPreferences prefs) {
        List<String> s = new ArrayList<String>();
        StringBuilder full = new StringBuilder();
        String nat = take(new File(dir, "crash-native.txt")), jav = take(new File(dir, "crash-java.txt")), oth = take(new File(dir, "crash-other.txt"));
        if (nat != null) {
            full.append("-- in the core (gbjni.c's handler)\n").append(nat).append('\n');
            String[] l = nat.split("\n");
            if (l.length > 0) s.add(l[0].replace("signal 11", "SIGSEGV").replace("signal 6", "SIGABRT").replace("signal 7", "SIGBUS").replace("signal 4", "SIGILL"));
            if (l.length > 1) s.add(l[1]);
            for (int i = 2, n = 0; i < l.length && n < 5; i++, n++) s.add(l[i]);
        }
        if (jav != null) {
            full.append("-- Java\n").append(jav).append('\n');
            String[] l = jav.split("\n");
            for (String x : l) if (x.startsWith("while ")) { s.add(x); break; }
            int n = 0;
            for (String x : l) {
                String t = x.trim();
                if (n == 0 && !t.startsWith("at ") && !t.startsWith("thread ") && !t.startsWith("while ") && t.length() > 0) { s.add(t.replace("java.lang.", "")); n++; continue; }
                if (t.startsWith("at com.jack.") && n < 4) { s.add("at " + t.substring(t.indexOf('(') + 1).replace(")", "")); n++; }
            }
        }
        if (oth != null) {
            full.append("-- noted\n").append(oth).append('\n');
            for (String x : oth.split("\n")) if (s.size() < 9 && x.length() > 0) s.add(x);
        }
        if (Build.VERSION.SDK_INT >= 30) {
            try { exitInfo(c, prefs, s, full); } catch (Throwable t) { full.append("exit info: ").append(t).append('\n'); }
        }
        if (full.length() > 0) {
            String when = new java.text.SimpleDateFormat("yyyy-MM-dd HH:mm:ss", java.util.Locale.US).format(new java.util.Date());
            String rep = "Secret of Mana Dual " + MainActivity.version() + ", read " + when + "\n" + full;
            try { write(new File(outDir, "last-crash.txt"), rep); } catch (Throwable ignored) {}
            try {                                                     // and every one kept, newest last
                File h = new File(outDir, "crash-history.txt"); String old = read(h);
                write(h, (old == null ? "" : old) + rep + "\n");
            } catch (Throwable ignored) {}
        }
        return s;
    }

    private static boolean abnormal(int r) {
        return r == ApplicationExitInfo.REASON_CRASH || r == ApplicationExitInfo.REASON_CRASH_NATIVE || r == ApplicationExitInfo.REASON_ANR
                || r == ApplicationExitInfo.REASON_LOW_MEMORY || r == ApplicationExitInfo.REASON_SIGNALED || r == ApplicationExitInfo.REASON_INITIALIZATION_FAILURE
                || r == ApplicationExitInfo.REASON_EXCESSIVE_RESOURCE_USAGE;
    }
    private static String reason(int r) {
        switch (r) {
            case ApplicationExitInfo.REASON_CRASH: return "JAVA CRASH";
            case ApplicationExitInfo.REASON_CRASH_NATIVE: return "NATIVE CRASH";
            case ApplicationExitInfo.REASON_ANR: return "NOT RESPONDING";
            case ApplicationExitInfo.REASON_LOW_MEMORY: return "OUT OF MEMORY";
            case ApplicationExitInfo.REASON_SIGNALED: return "KILLED BY SIGNAL";
            case ApplicationExitInfo.REASON_INITIALIZATION_FAILURE: return "FAILED TO START";
            case ApplicationExitInfo.REASON_EXCESSIVE_RESOURCE_USAGE: return "USED TOO MUCH";
            default: return "REASON " + r;
        }
    }

    /** The newest abnormal exit the system remembers that hasn't been told yet: this version's or an earlier one's (the records outlive an update). */
    private static void exitInfo(Context c, SharedPreferences prefs, List<String> s, StringBuilder full) throws Exception {
        ActivityManager am = (ActivityManager) c.getSystemService(Context.ACTIVITY_SERVICE);
        List<ApplicationExitInfo> list = am.getHistoricalProcessExitReasons(null, 0, 8);
        long seen = prefs.getLong("exitSeen", 0), newest = seen;
        ApplicationExitInfo pick = null;
        for (ApplicationExitInfo x : list) {
            if (x.getTimestamp() <= seen) continue;
            if (x.getTimestamp() > newest) newest = x.getTimestamp();
            if (abnormal(x.getReason()) && (pick == null || x.getTimestamp() > pick.getTimestamp())) pick = x;
        }
        if (newest > seen) prefs.edit().putLong("exitSeen", newest).apply();
        if (pick == null) return;
        String when = new java.text.SimpleDateFormat("MM-dd HH:mm", java.util.Locale.US).format(new java.util.Date(pick.getTimestamp()));
        full.append("-- Android's record: ").append(reason(pick.getReason())).append(", status ").append(pick.getStatus())
            .append(", ").append(when).append(", ").append(pick.getDescription()).append('\n');
        s.add("ANDROID: " + reason(pick.getReason()) + ", " + when + ", v" + versionAt(c, pick));
        if (pick.getDescription() != null && pick.getReason() != ApplicationExitInfo.REASON_CRASH_NATIVE) s.add(pick.getDescription());
        InputStream in = null;
        try { in = pick.getTraceInputStream(); } catch (Throwable ignored) {}
        if (in == null) return;
        byte[] trace = readAll(in);
        if (pick.getReason() == ApplicationExitInfo.REASON_CRASH_NATIVE) {
            try (FileOutputStream o = new FileOutputStream(new File(outDir, "last-tombstone.pb"))) { o.write(trace); }
            Tombstone t = Tombstone.parse(trace);
            full.append(t.text());
            if (t.signal != null) s.add(t.signal);
            if (t.abort != null && t.abort.length() > 0) s.add(t.abort);
            for (int i = 0; i < t.frames.size() && i < 6; i++) s.add(t.frames.get(i));
        } else {
            String txt = new String(trace, "UTF-8");
            try (FileOutputStream o = new FileOutputStream(new File(outDir, "last-trace.txt"))) { o.write(trace); }
            int m = txt.indexOf("\"main\"");
            full.append(m >= 0 ? txt.substring(m, Math.min(txt.length(), m + 3000)) : txt.substring(0, Math.min(txt.length(), 3000))).append('\n');
        }
    }

    /** Which version was running: the record keeps its process's state summary, not the version, so this says only whether it was before this one's install. */
    private static String versionAt(Context c, ApplicationExitInfo x) {
        try {
            long installed = c.getPackageManager().getPackageInfo(c.getPackageName(), 0).lastUpdateTime;
            return x.getTimestamp() < installed ? "EARLIER" : MainActivity.version();
        } catch (Exception e) { return "?"; }
    }

    /** debuggerd's tombstone.proto, just what says where: the signal, the abort message, and the crashing thread's frames. */
    static final class Tombstone {
        String signal, abort; final List<String> frames = new ArrayList<String>(); final StringBuilder all = new StringBuilder();
        long tid;
        String text() { return (signal != null ? signal + "\n" : "") + (abort != null ? "abort: " + abort + "\n" : "") + all; }

        static Tombstone parse(byte[] b) {
            Tombstone t = new Tombstone();
            List<byte[]> threads = new ArrayList<byte[]>();
            Pb p = new Pb(b, 0, b.length);
            while (p.more()) {
                int f = p.tag();
                if (f == 6) t.tid = p.varint();
                else if (f == 10) t.signalInfo(p.bytes());
                else if (f == 14) t.abort = p.string();
                else if (f == 16) threads.add(p.bytes());
                else p.skip();
            }
            for (byte[] entry : threads) {
                Pb e = new Pb(entry, 0, entry.length); long key = -1; byte[] th = null;
                while (e.more()) { int f = e.tag(); if (f == 1) key = e.varint(); else if (f == 2) th = e.bytes(); else e.skip(); }
                if (th != null && key == t.tid) t.thread(th);
            }
            return t;
        }
        void signalInfo(byte[] b) {
            Pb p = new Pb(b, 0, b.length); String name = "", code = ""; long addr = 0; boolean hasAddr = false;
            while (p.more()) { int f = p.tag(); if (f == 2) name = p.string(); else if (f == 4) code = p.string(); else if (f == 8) hasAddr = p.varint() != 0; else if (f == 9) addr = p.varint(); else p.skip(); }
            signal = name + " " + code + (hasAddr ? " AT 0x" + Long.toHexString(addr) : "");
        }
        void thread(byte[] b) {
            Pb p = new Pb(b, 0, b.length);
            while (p.more()) {
                int f = p.tag();
                if (f == 2) all.append("thread ").append(p.string()).append('\n');
                else if (f == 4) {
                    byte[] fr = p.bytes(); Pb q = new Pb(fr, 0, fr.length);
                    long rel = 0, off = 0; String fn = "", file = "";
                    while (q.more()) { int g = q.tag(); if (g == 1) rel = q.varint(); else if (g == 4) fn = q.string(); else if (g == 5) off = q.varint(); else if (g == 6) file = q.string(); else q.skip(); }
                    String lib = file.substring(file.lastIndexOf('/') + 1);
                    all.append("  ").append(lib).append(" +0x").append(Long.toHexString(rel)).append(fn.length() > 0 ? " " + fn + "+" + off : "").append('\n');
                    // short for the launcher: this app's library as lib, as gbjni.c's own report says it
                    String shortLib = lib.equals("libsomdual.so") ? "lib" : lib.replace(".so", "");
                    frames.add(shortLib + "+0x" + Long.toHexString(rel) + (fn.length() > 0 ? " " + fn.replace("Java_com_jack_somdual_", "") : ""));
                } else p.skip();
            }
        }
    }

    /** Protocol buffers' wire format, reading only. */
    static final class Pb {
        final byte[] b; int i; final int end; int wire;
        Pb(byte[] b, int i, int end) { this.b = b; this.i = i; this.end = end; }
        boolean more() { return i < end; }
        int tag() { long t = varint(); wire = (int) (t & 7); return (int) (t >>> 3); }
        long varint() { long v = 0; int s = 0; while (i < end) { int x = b[i++] & 255; v |= (long) (x & 127) << s; if (x < 128) break; s += 7; } return v; }
        byte[] bytes() { int n = (int) varint(); byte[] o = new byte[Math.max(0, Math.min(n, end - i))]; System.arraycopy(b, i, o, 0, o.length); i += o.length; return o; }
        String string() { try { return new String(bytes(), "UTF-8"); } catch (Exception e) { return ""; } }
        void skip() {
            if (wire == 0) varint();
            else if (wire == 1) i += 8;
            else if (wire == 2) { int n = (int) varint(); i += n; }        // not i += varint(): Java reads i before varint() moves it
            else if (wire == 5) i += 4;
            else i = end;
        }
    }

    private static String take(File f) {
        String s = read(f);
        if (s != null) f.delete();
        return s == null || s.trim().length() == 0 ? null : s;
    }
    static String read(File f) {
        if (!f.exists()) return null;
        try (InputStream in = new FileInputStream(f)) { return new String(readAll(in), "UTF-8"); } catch (Exception e) { return null; }
    }
    private static byte[] readAll(InputStream in) throws java.io.IOException {
        ByteArrayOutputStream o = new ByteArrayOutputStream(); byte[] buf = new byte[16384]; int n;
        while ((n = in.read(buf)) > 0) o.write(buf, 0, n);
        in.close();
        return o.toByteArray();
    }
    private static void write(File f, String s) throws java.io.IOException {
        try (FileOutputStream o = new FileOutputStream(f)) { o.write(s.getBytes("UTF-8")); }
    }
}
