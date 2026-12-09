package com.jack.somlink;

import android.app.Activity;
import android.content.Intent;
import android.content.SharedPreferences;
import android.database.Cursor;
import android.net.Uri;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.provider.OpenableColumns;
import android.util.Base64;
import android.view.View;
import android.view.WindowManager;
import android.webkit.JavascriptInterface;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;

import java.io.ByteArrayOutputStream;
import java.io.File;
import java.io.FileOutputStream;
import java.io.InputStream;
import java.io.RandomAccessFile;
import java.util.zip.CRC32;

/**
 * Secret of Mana Link: a second screen for Secret of Mana (USA) running in RetroArch (Snes9x), read through RetroArch's
 * network commands. The page (assets/link) gets window.Native from the Bridge below. The window never takes input
 * focus, so the controller stays with RetroArch. Nothing from the game ships: the player picks their own ROM once,
 * the app keeps a copy, and the page decodes the map, fonts, frames and icons from it on the device.
 * Structure from Soul Blazer Link 0.12 (River King Link 0.9's freeze report, focus, transport).
 */
public class MainActivity extends Activity {
    static final String VERSION = "0.29";
    static final long ROM_CRC = 0xD0176B24L;      // Secret of Mana (USA), no copier header
    static final int PICK_ROM = 1;

    WebView web;
    final RetroArch ra = new RetroArch();
    SharedPreferences prefs;
    File romFile;
    volatile String romName = "";
    volatile long romCrc;
    volatile String beatStage = "";
    volatile long beatAt, uiAt;
    volatile boolean watching, hangKept;
    final Handler ui = new Handler(Looper.getMainLooper());

    /** Android's own reason if the last run ended on an "isn't responding" dialog (Android 11+, once per exit). */
    String lastAnr() {
        if (android.os.Build.VERSION.SDK_INT < 30) return "";
        try {
            java.util.List<android.app.ApplicationExitInfo> l = ((android.app.ActivityManager) getSystemService(ACTIVITY_SERVICE)).getHistoricalProcessExitReasons(null, 0, 1);
            if (l.isEmpty()) return "";
            android.app.ApplicationExitInfo e = l.get(0);
            if (e.getTimestamp() <= prefs.getLong("exitSeen", 0)) return "";
            prefs.edit().putLong("exitSeen", e.getTimestamp()).apply();
            if (e.getReason() != android.app.ApplicationExitInfo.REASON_ANR) return "";
            String d = e.getDescription() == null ? "" : e.getDescription();
            return d.contains("focused window") ? "ANDROID: NO FOCUSED WINDOW" : "ANDROID: " + d;
        } catch (Exception x) { return ""; }
    }

    /** Freeze report: the page says what it is doing (Bridge.beat); if it or Android's main thread stops for 4 s while on
     *  screen, that is kept and shown on the next start. */
    void startWatch() {
        Thread t = new Thread(new Runnable() { public void run() {
            while (true) {
                try { Thread.sleep(1000); } catch (InterruptedException e) { return; }
                if (!watching) continue;
                ui.post(new Runnable() { public void run() { uiAt = System.currentTimeMillis(); } });
                long now = System.currentTimeMillis();
                String what = now - uiAt > 4000 ? "android main thread" : beatAt > 0 && now - beatAt > 4000 ? "page: " + beatStage : null;
                if (what == null) hangKept = false;
                else if (!hangKept) { hangKept = true; prefs.edit().putString("hang", what).commit(); }
            }
        } }, "freeze-watch");
        t.setDaemon(true);
        t.start();
    }

    @Override protected void onCreate(Bundle b) {
        super.onCreate(b);
        getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON | WindowManager.LayoutParams.FLAG_NOT_FOCUSABLE);
        prefs = getSharedPreferences("somlink", MODE_PRIVATE);
        romFile = new File(getFilesDir(), "rom.sfc");
        romName = prefs.getString("romName", "");
        romCrc = prefs.getLong("romCrc", 0);
        ra.setTarget("127.0.0.1", 55355);   // RetroArch on this device, its fixed command port
        web = new WebView(this);
        web.setBackgroundColor(0xFF000000);
        WebSettings s = web.getSettings();
        s.setJavaScriptEnabled(true);
        s.setDomStorageEnabled(true);
        s.setTextZoom(100);
        s.setSupportZoom(false);
        s.setAllowFileAccess(true);
        web.setOverScrollMode(View.OVER_SCROLL_NEVER);
        web.setVerticalScrollBarEnabled(false);
        web.setHorizontalScrollBarEnabled(false);
        web.setLongClickable(false);
        web.setHapticFeedbackEnabled(false);
        web.setOnLongClickListener(new View.OnLongClickListener() { public boolean onLongClick(View v) { return true; } });
        web.setWebViewClient(new WebViewClient());
        web.addJavascriptInterface(new Bridge(), "Native");
        setContentView(web);
        web.loadUrl("file:///android_asset/link/index.html");
        immersive();
        startWatch();
    }

    @Override protected void onStart() {
        super.onStart(); ra.start();
        uiAt = System.currentTimeMillis(); if (beatAt > 0) beatAt = uiAt;
        watching = true;
    }
    @Override protected void onStop() { watching = false; ra.stop(); super.onStop(); }
    @Override public void onWindowFocusChanged(boolean f) { super.onWindowFocusChanged(f); if (f) immersive(); }
    @Override public void onBackPressed() { js("window.dispatchEvent(new KeyboardEvent('keydown',{key:'Escape'}))"); }

    void immersive() {
        getWindow().getDecorView().setSystemUiVisibility(View.SYSTEM_UI_FLAG_LAYOUT_STABLE
            | View.SYSTEM_UI_FLAG_LAYOUT_HIDE_NAVIGATION | View.SYSTEM_UI_FLAG_LAYOUT_FULLSCREEN
            | View.SYSTEM_UI_FLAG_HIDE_NAVIGATION | View.SYSTEM_UI_FLAG_FULLSCREEN | View.SYSTEM_UI_FLAG_IMMERSIVE_STICKY);
    }

    void js(final String code) { runOnUiThread(new Runnable() { public void run() { web.evaluateJavascript(code, null); } }); }

    // ------------------------------------------------------------------ the player's ROM
    void pickRom() {
        Intent i = new Intent(Intent.ACTION_OPEN_DOCUMENT);
        i.addCategory(Intent.CATEGORY_OPENABLE);
        i.setType("*/*");
        try { startActivityForResult(i, PICK_ROM); } catch (Exception e) { }
    }

    @Override protected void onActivityResult(int req, int res, Intent data) {
        super.onActivityResult(req, res, data);
        if (req != PICK_ROM || res != RESULT_OK || data == null || data.getData() == null) return;
        final Uri uri = data.getData();
        new Thread(new Runnable() { public void run() {
            String name = "rom";
            Cursor c = null;
            try {
                c = getContentResolver().query(uri, new String[] { OpenableColumns.DISPLAY_NAME }, null, null, null);
                if (c != null && c.moveToFirst() && c.getString(0) != null) name = c.getString(0);
            } catch (Exception e) { } finally { if (c != null) c.close(); }
            try {
                InputStream in = getContentResolver().openInputStream(uri);
                ByteArrayOutputStream bo = new ByteArrayOutputStream();
                byte[] buf = new byte[65536]; int r; long n = 0;
                while ((r = in.read(buf)) > 0) { bo.write(buf, 0, r); n += r; if (n > (5 << 20)) break; }
                in.close();
                byte[] all = bo.toByteArray();
                int off = all.length % 0x8000 == 0x200 ? 0x200 : 0;          // copier header
                if (all.length - off != 0x200000) { js("window.onRomPicked&&onRomPicked('That file is not a Secret of Mana ROM.')"); return; }
                CRC32 crc = new CRC32(); crc.update(all, off, all.length - off);
                File tmp = new File(getFilesDir(), "rom.tmp");
                FileOutputStream out = new FileOutputStream(tmp);
                out.write(all, off, all.length - off); out.close();
                tmp.renameTo(romFile);
                romName = name; romCrc = crc.getValue();
                prefs.edit().putString("romName", name).putLong("romCrc", romCrc).apply();
                js("window.onRomPicked&&onRomPicked(" + (romCrc == ROM_CRC ? "''" : "'That file is not the USA Secret of Mana: CRC " + Long.toHexString(romCrc).toUpperCase() + "'") + ")");
            } catch (Exception e) { js("window.onRomPicked&&onRomPicked('Could not read that file.')"); }
        } }).start();
    }

    String romB64(long off, int len) {
        if (!romFile.exists() || len <= 0 || len > (1 << 20)) return "";
        try {
            RandomAccessFile f = new RandomAccessFile(romFile, "r");
            try {
                if (off < 0 || off >= f.length()) return "";
                byte[] d = new byte[(int) Math.min(len, f.length() - off)];
                f.seek(off); f.readFully(d);
                return Base64.encodeToString(d, Base64.NO_WRAP);
            } finally { f.close(); }
        } catch (Exception e) { return ""; }
    }

    /** window.Native */
    final class Bridge {
        @JavascriptInterface public String version() { return VERSION; }
        @JavascriptInterface public void beat(String stage) { beatStage = stage == null ? "" : stage; beatAt = System.currentTimeMillis(); }
        @JavascriptInterface public String lastHang() {
            String a = lastAnr();
            if (!a.isEmpty()) return a;
            String h = prefs.getString("hang", ""); if (!h.isEmpty()) prefs.edit().remove("hang").commit(); return h;
        }
        @JavascriptInterface public String read(String csv) { return ra.read(csv); }
        @JavascriptInterface public void setPace(int hotMs, int fullMs) { ra.setPace(hotMs, fullMs); }
        @JavascriptInterface public void setHot(String csv) { ra.setHot(csv); }
        @JavascriptInterface public void setCold(String csv) { ra.setCold(csv); }
        @JavascriptInterface public String status() { return ra.status(); }
        @JavascriptInterface public void send(String cmd) { if (cmd != null && cmd.matches("[A-Z_]+( [0-9]+)?")) ra.send(cmd); }
        @JavascriptInterface public String rom(int off, int len) { return romB64(off, len); }
        @JavascriptInterface public String romInfo() {
            return romFile.exists() ? "{\"name\":\"" + romName.replace("\"", "'").replace("\\", "/") + "\",\"crc\":\"" + Long.toHexString(romCrc) + "\",\"ok\":" + (romCrc == ROM_CRC) + "}" : "";
        }
        @JavascriptInterface public void pickRom() { runOnUiThread(new Runnable() { public void run() { MainActivity.this.pickRom(); } }); }
    }
}
