package com.jack.somlink;

import java.net.DatagramPacket;
import java.net.DatagramSocket;
import java.net.InetAddress;
import java.net.SocketTimeoutException;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.concurrent.ConcurrentHashMap;

/**
 * RetroArch network commands (UDP 55355, Settings > Network > Network Commands), from River King Link's transport.
 * Every wanted block goes out first and the replies are collected after, so one round costs about one frame. A thread
 * keeps a cache of the blocks the page asked for in the last few seconds; read() answers from it at once.
 *
 * Addresses are RetroAchievements' for the SNES: $000000-$01FFFF is WRAM ($7E0000-$7FFFFF), $020000 on is save RAM.
 * The current snes9x core publishes no memory map, so READ_CORE_MEMORY is refused ("no memory map defined") and
 * READ_CORE_RAM is the one that works (RetroArch 1.22.2, achievements off, no login: tested). Cores that publish a map
 * (snes9x2010) answer READ_CORE_MEMORY at $7E0000 + address. The mode switches after three rounds of refusals.
 * Plain Java (no Android classes), so tests/RaCheck.java runs it against RetroArch on the desktop.
 */
public final class RetroArch implements Runnable {
    static final long KEEP_MS = 2500;      // a block nobody asked for in this long is no longer polled
    static final long FRESH_MS = 3000;     // a cached block older than this counts as missing

    private volatile int hotMs = 66, fullMs = 300, coldMs = 1500;
    private volatile java.util.Set<Long> hot = new java.util.HashSet<Long>();
    private volatile long[] cold = new long[0];      // [lo, hi) pairs polled every coldMs
    private long lastFull, lastCold;
    volatile long rounds, reads;
    /** "ram" = READ_CORE_RAM <addr>, "mem" = READ_CORE_MEMORY <0x7E0000 + addr>. */
    volatile String mode = "ram";
    private int refusedRounds;

    public void setPace(int hotMs, int fullMs) { this.hotMs = Math.max(20, hotMs); this.fullMs = Math.max(this.hotMs, fullMs); }
    public void setHot(String csv) {
        java.util.Set<Long> h = new java.util.HashSet<Long>();
        for (String a : csv.split(",")) { try { h.add(Long.parseLong(a.trim(), 16)); } catch (NumberFormatException e) { } }
        hot = h;
    }
    /** "lo-hi,lo-hi" hex ranges whose blocks are read only every 1.5 s (the live map). */
    public void setCold(String csv) {
        List<Long> v = new ArrayList<Long>();
        for (String r : csv.split(",")) {
            String[] p = r.trim().split("-");
            if (p.length != 2) continue;
            try { v.add(Long.parseLong(p[0], 16)); v.add(Long.parseLong(p[1], 16)); } catch (NumberFormatException e) { }
        }
        long[] a = new long[v.size()]; for (int i = 0; i < a.length; i++) a[i] = v.get(i);
        cold = a;
    }
    private boolean isCold(long addr) { long[] c = cold; for (int i = 0; i + 1 < c.length; i += 2) if (addr >= c[i] && addr < c[i + 1]) return true; return false; }

    static final class Block {
        final long addr; final int len;
        volatile byte[] data; volatile long got, wanted; volatile String err = "";
        Block(long a, int n) { addr = a; len = n; }
    }

    private final Map<Long, Block> blocks = new ConcurrentHashMap<Long, Block>();
    private volatile String host = "127.0.0.1";
    private volatile int port = 55355;
    private volatile boolean run;
    private Thread thread;
    private final List<String> outbox = new ArrayList<String>();

    volatile String state = "", system = "", game = "", crc = "", version = "", memErr = "";
    volatile long lastReply, lastStatus;
    volatile int sent, got;

    public void setTarget(String h, int p) { host = h; port = p; lastReply = 0; }

    public synchronized void start() {
        if (run) return;
        run = true;
        thread = new Thread(this, "retroarch");
        thread.setDaemon(true);
        thread.start();
    }
    public synchronized void stop() { run = false; if (thread != null) thread.interrupt(); thread = null; }

    /** "addr:len,addr:len" (hex RetroAchievements address, decimal length up to 1024) -> hex per block, "" for a block
     *  not read yet or refused. Asking marks the block as wanted. */
    public String read(String csv) {
        long now = System.currentTimeMillis();
        StringBuilder sb = new StringBuilder();
        String[] parts = csv.split(",");
        for (int i = 0; i < parts.length; i++) {
            if (i > 0) sb.append(',');
            int c = parts[i].indexOf(':');
            if (c < 0) continue;
            long a; int n;
            try { a = Long.parseLong(parts[i].substring(0, c), 16); n = Integer.parseInt(parts[i].substring(c + 1)); }
            catch (NumberFormatException e) { continue; }
            if (n <= 0 || n > 1024) continue;
            Block b = blocks.get(a);
            if (b == null || b.len != n) { b = new Block(a, n); blocks.put(a, b); }
            b.wanted = now;
            byte[] d = b.data;
            if (d != null && now - b.got < FRESH_MS) hex(sb, d);
        }
        return sb.toString();
    }

    public void send(String cmd) { synchronized (outbox) { outbox.add(cmd); } }

    public void sendPaced(final List<String> cmds, final int gapMs) {
        Thread t = new Thread(new Runnable() { public void run() {
            DatagramSocket s = null;
            try {
                s = new DatagramSocket();
                InetAddress to = InetAddress.getByName(host);
                for (String c : cmds) {
                    byte[] d = (c + "\n").getBytes("US-ASCII");
                    s.send(new DatagramPacket(d, d.length, to, port));
                    Thread.sleep(gapMs);
                }
            } catch (Exception e) {
            } finally { if (s != null) s.close(); }
        } }, "retroarch-paced");
        t.setDaemon(true);
        t.start();
    }

    public boolean linked() { return System.currentTimeMillis() - lastReply < 2000; }

    public String status() {
        long now = System.currentTimeMillis();
        return "{\"linked\":" + linked() + ",\"state\":\"" + js(state) + "\",\"system\":\"" + js(system) + "\",\"game\":\"" + js(game)
            + "\",\"crc\":\"" + js(crc) + "\",\"version\":\"" + js(version) + "\",\"memErr\":\"" + js(memErr) + "\",\"mode\":\"" + mode
            + "\",\"sent\":" + sent + ",\"got\":" + got + ",\"rounds\":" + rounds + ",\"reads\":" + reads
            + ",\"age\":" + (lastReply == 0 ? -1 : now - lastReply) + "}";
    }

    private String readCmd(Block b) {
        return "ram".equals(mode) ? "READ_CORE_RAM " + Long.toHexString(b.addr) + " " + b.len
                                  : "READ_CORE_MEMORY " + Long.toHexString(0x7E0000L + b.addr) + " " + b.len;
    }

    private volatile int roundOk, roundRefused;

    @Override public void run() {
        DatagramSocket s = null;
        byte[] buf = new byte[65536];
        while (run) {
            try {
                if (s == null) { s = new DatagramSocket(); }
                InetAddress to = InetAddress.getByName(host);
                long now = System.currentTimeMillis();
                s.setSoTimeout(1);
                try { for (int k = 0; k < 500; k++) s.receive(new DatagramPacket(buf, buf.length)); } catch (SocketTimeoutException e) { }
                List<String> cmds = new ArrayList<String>();
                synchronized (outbox) { cmds.addAll(outbox); outbox.clear(); }
                if (now - lastStatus > 1000) { cmds.add("GET_STATUS"); if (version.isEmpty()) cmds.add("VERSION"); lastStatus = now; }
                int want = 0;
                boolean full = now - lastFull >= fullMs, coldNow = now - lastCold >= coldMs;
                if (full) lastFull = now;
                if (coldNow) lastCold = now;
                java.util.Set<Long> hotNow = hot;
                for (Block b : blocks.values()) {
                    if (now - b.wanted > KEEP_MS) { blocks.remove(b.addr); continue; }
                    boolean c = isCold(b.addr);
                    if (c ? !coldNow : (!full && !hotNow.contains(b.addr))) continue;
                    cmds.add(readCmd(b)); want++;
                }
                roundOk = 0; roundRefused = 0;
                for (String c : cmds) {
                    byte[] d = (c + "\n").getBytes("US-ASCII");
                    s.send(new DatagramPacket(d, d.length, to, port));
                }
                sent = want;
                int replies = 0, expect = cmds.size();
                long deadline = System.currentTimeMillis() + 300;
                while (replies < expect) {
                    long left = deadline - System.currentTimeMillis();
                    if (left <= 0) break;
                    s.setSoTimeout((int) left);
                    DatagramPacket r = new DatagramPacket(buf, buf.length);
                    try { s.receive(r); } catch (SocketTimeoutException e) { break; }
                    replies++;
                    lastReply = System.currentTimeMillis();
                    handle(new String(r.getData(), 0, r.getLength(), "US-ASCII").trim());
                }
                got = replies;
                rounds++; reads += want;
                // a round where every read was refused and none answered: count toward switching mode
                if (want > 0 && roundOk == 0 && roundRefused > 0) {
                    if (++refusedRounds >= 3) { mode = "ram".equals(mode) ? "mem" : "ram"; refusedRounds = 0; }
                } else if (roundOk > 0) refusedRounds = 0;
                Thread.sleep(Math.max(5, hotMs - (System.currentTimeMillis() - now)));
            } catch (InterruptedException e) {
                break;
            } catch (Exception e) {
                if (s != null) s.close();
                s = null;
                try { Thread.sleep(500); } catch (InterruptedException x) { break; }
            }
        }
        if (s != null) s.close();
    }

    private void handle(String t) {
        boolean ram = t.startsWith("READ_CORE_RAM "), mem = t.startsWith("READ_CORE_MEMORY ");
        if (ram || mem) {
            String[] f = t.split("\\s+");
            if (f.length < 3) return;
            long a;
            try { a = Long.parseLong(f[1], 16); } catch (NumberFormatException e) { return; }
            if (mem) a -= 0x7E0000L;
            Block b = blocks.get(a);
            if (b == null) return;
            if (f[2].equals("-1")) {
                b.err = t.substring(t.indexOf("-1") + 2).trim(); memErr = b.err; roundRefused++; return;
            }
            if (f.length - 2 < b.len) { b.err = "short"; return; }
            byte[] d = new byte[b.len];
            for (int i = 0; i < b.len; i++) d[i] = (byte) Integer.parseInt(f[2 + i], 16);
            b.data = d; b.got = System.currentTimeMillis(); b.err = ""; memErr = ""; roundOk++;
        } else if (t.startsWith("GET_STATUS ")) {
            String rest = t.substring(11).trim();
            int sp = rest.indexOf(' ');
            state = sp < 0 ? rest : rest.substring(0, sp);
            String info = sp < 0 ? "" : rest.substring(sp + 1);
            int c1 = info.indexOf(','), ci = info.lastIndexOf(",crc32=");
            system = c1 < 0 ? info : info.substring(0, c1);
            game = c1 < 0 ? "" : info.substring(c1 + 1, ci > c1 ? ci : info.length());
            crc = ci < 0 ? "" : info.substring(ci + 7).trim().toLowerCase();
        } else if (t.startsWith("VERSION ")) {
            version = t.substring(8).trim();
        } else if (!t.startsWith("WRITE_CORE_MEMORY")) {
            if (t.matches("[0-9][0-9.]*.*") && version.isEmpty()) version = t;
        }
    }

    private static final char[] HX = "0123456789abcdef".toCharArray();
    private static void hex(StringBuilder sb, byte[] d) { for (byte v : d) { sb.append(HX[(v >> 4) & 15]).append(HX[v & 15]); } }
    private static String js(String s) { return s == null ? "" : s.replace("\\", "\\\\").replace("\"", "\\\""); }
}
