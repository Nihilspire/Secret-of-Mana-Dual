package com.jack.somdual;

import android.app.Activity;
import android.app.Presentation;
import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;
import android.content.res.Configuration;
import android.database.Cursor;
import android.graphics.Bitmap;
import android.hardware.display.DisplayManager;
import android.net.Uri;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.provider.OpenableColumns;
import android.util.Base64;
import android.view.Display;
import android.view.InputDevice;
import android.view.KeyEvent;
import android.view.MotionEvent;
import android.view.View;
import android.view.ViewGroup;
import android.view.Window;
import android.view.WindowManager;
import android.webkit.JavascriptInterface;
import android.webkit.WebChromeClient;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.FrameLayout;

import org.json.JSONArray;
import org.json.JSONObject;

import java.io.ByteArrayOutputStream;
import java.io.File;
import java.io.FileOutputStream;
import java.io.InputStream;
import java.nio.ByteBuffer;
import java.nio.ByteOrder;
import java.util.ArrayList;
import java.util.Iterator;
import java.util.List;
import java.util.concurrent.ConcurrentLinkedQueue;
import java.util.zip.CRC32;

/**
 * Secret of Mana Dual: Secret of Mana (USA) on bsnes-hd on the game screen, Secret of Mana Link's page on the other.
 * Host forked from Soul Blazer Dual 0.11 (River King Dual 0.17's layouts, second display, input, pacing, slots, crash
 * report); the core, the ROM check, the fixes and the page's bridge are this game's. Nothing from the game ships: the
 * player picks their ROM once and the app keeps a copy; the page and the menus decode their art from it.
 * Up to three controllers play: the first one used is player 1, the next ones players 2 and 3 (the game's multitap play).
 */
public class MainActivity extends Activity {
    static final String VERSION = "0.65";
    static String version() { return VERSION; }
    static final int PICK_ROM = 1, PICK_SAVE = 2, MAKE_SAVE = 3;   // 0.51: SAVE FILE's EXPORT (MAKE_SAVE)

    SharedPreferences prefs;
    File romFile, stateDir, sramFile;
    // One running core per process: Native's core is the process's, and an activity made again (a configuration change the
    // manifest doesn't list) would otherwise run it on its own thread beside the old activity's (River King Dual 0.6).
    static final Object CORE = new Object();
    java.util.List<String> lastCrash = new java.util.concurrent.CopyOnWriteArrayList<String>();   // read by the menu's bridge thread
    final RomGfx gfx = new RomGfx();
    final Handler ui = new Handler(Looper.getMainLooper());

    DualLayout root;
    FrameLayout gamePane, linkPane;
    GameView game;
    TouchPadView pad;
    WebView menu, link;
    Presentation presentation;
    FrameLayout presBox;        // the second display's window: Link's page, or the game's pane with SWAP SCREENS (0.47)
    DisplayManager displays;
    private android.hardware.input.InputManager inputs;
    private final android.hardware.input.InputManager.InputDeviceListener devices =
            new android.hardware.input.InputManager.InputDeviceListener() {
        public void onInputDeviceAdded(int id) {}
        public void onInputDeviceChanged(int id) {}
        public void onInputDeviceRemoved(int id) {
            if (devicePlayer.indexOfKey(id) < 0) return;
            devicePlayer.delete(id);
            clearControls();
            playerCount = devicePlayer.indexOfValue(2) >= 0 ? 3 : devicePlayer.indexOfValue(1) >= 0 ? 2 : 1;
        }
    };
    private final DisplayManager.DisplayListener displayListener = new DisplayManager.DisplayListener() {
        public void onDisplayAdded(int id) { if (resumed) updatePresentation(); }
        public void onDisplayRemoved(int id) { if (resumed) updatePresentation(); }
        public void onDisplayChanged(int id) { root.requestLayout(); }
    };

    Emu emu;
    volatile boolean started;   // a game session exists (launcher closed at least once)
    volatile boolean logoDone;  // the title logo is in files/logo.png (Emu.titleLogo; the Link page's quiet screen)
    volatile boolean menuOpen = true;
    boolean linkOverlay;
    final ControllerState controls = new ControllerState();
    volatile boolean ffOn;      // fast-forward: the Link page's FF button, the FAST key and the FAST combo each toggle it (0.29; the key and the combo were held until 0.28)
    volatile int stateLoads;    // every state load (stateLoad) and every REWIND's start and end: the Link page's LinkBridge.loads()
    int rebindTarget = -1, swallowUp = -1;
    // Combos (0.23): the COMBO KEY held, whether a combo was made while it was, the combos' keys down, and what they hold
    boolean hotHeld, hotUsed;
    final android.util.SparseBooleanArray comboDown = new android.util.SparseBooleanArray();
    volatile boolean rewindHeld;
    boolean usingPad;
    final Binds binds = new Binds();
    // More than one controller: the first one used is player 1 (the menus and every hotkey); each other one becomes the next
    // player, 2 and 3, on the game's multitap (somcore: port 2 a multitap). Their pads are the game's buttons only.
    final android.util.SparseIntArray devicePlayer = new android.util.SparseIntArray();
    volatile int playerCount = 1;
    /** The player a controller plays as (0 = player 1), assigned on its first button; -1 for a touch or a virtual key. */
    int playerOf(KeyEvent e) {
        if (!isGamepad(e) || e.getDevice() == null || e.getDevice().isVirtual()) return 0;
        int id = e.getDeviceId(), p = devicePlayer.get(id, -1);
        if (p >= 0) return p;
        for (p = 0; p < 3 && devicePlayer.indexOfValue(p) >= 0; p++) {}
        if (p == 3) return 0;
        devicePlayer.put(id, p);
        playerCount = Math.max(playerCount, p + 1);
        if (p > 0) game.showOsd("PLAYER " + (p + 1) + ": PRESS START TO JOIN");
        return p;
    }
    volatile String beatStage = "";
    volatile long beatAt;

    // ------------------------------------------------------------------ lifecycle

    @Override protected void onCreate(Bundle b) {
        super.onCreate(b);
        requestWindowFeature(Window.FEATURE_NO_TITLE);
        getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON | WindowManager.LayoutParams.FLAG_FULLSCREEN);
        prefs = getSharedPreferences("somdual", MODE_PRIVATE);
        logoDone = new java.io.File(getFilesDir(), "logo.png").exists();
        romFile = new File(getFilesDir(), "rom.sfc");
        sramFile = new File(getFilesDir(), "som.srm");
        File ext = getExternalFilesDir("states");
        stateDir = ext != null ? ext : new File(getFilesDir(), "states");
        stateDir.mkdirs();
        binds.load(prefs.getString("keyBinds", ""));
        gfx.load(romFile);

        Crash.install(this);
        lastCrash.addAll(Crash.collect(this, prefs));
        if (!lastCrash.isEmpty()) lastCrash.add(0, "THE LAST RUN STOPPED");

        Native.init(getFilesDir().getAbsolutePath(), getFilesDir().getAbsolutePath());
        applyCoreOptions();

        root = new DualLayout(this);
        gamePane = new FrameLayout(this);
        linkPane = new FrameLayout(this);
        linkPane.setBackgroundColor(0xFF000000);
        game = new GameView(this);
        game.gfx = gfx;
        game.host = this;
        game.setFocusable(true);
        game.setFocusableInTouchMode(true);
        pad = new TouchPadView(this);
        pad.gfx = gfx;
        pad.listener = new TouchPadView.Listener() { public void onMenu() { openMenu(); } };
        menuBridge = new Host(); linkBridge = new LinkBridge();
        menu = web("file:///android_asset/menu/index.html", menuBridge, "Host");
        link = web("file:///android_asset/link/index.html", linkBridge, "Native");
        gamePane.addView(game, new FrameLayout.LayoutParams(-1, -1));
        gamePane.addView(pad, new FrameLayout.LayoutParams(-1, -1));
        linkPane.addView(link, new FrameLayout.LayoutParams(-1, -1));
        panelArrow = new PanelArrow(this);
        panelArrow.setOnClickListener(new View.OnClickListener() { public void onClick(View v) { setPanel(!panelOpen, true); } });
        // 0.47: the menu is the window's own child, over the game's pane as before (DualLayout puts it there), so it stays on
        // this display when SWAP SCREENS sends the game's pane to the second one (placePanes); until 0.46 it was in gamePane
        // 0.49: the menu with MATCH_PARENT, as it had in gamePane until 0.46. 0.47 and 0.48 added it with no layout params, so
        // it got WRAP_CONTENT, and Android's WebView then sizes its page to the content: the menu's canvas (100vh) grew without
        // end and the launcher was black (v0.48; Codex's hotfix APK, "048 FIXED"). DualLayout measures it EXACTLY either way.
        root.addView(gamePane);
        root.addView(linkPane);
        root.addView(menu, new ViewGroup.LayoutParams(-1, -1));
        root.addView(panelArrow);
        // Android 8+ outlines the focused view once keys are used (a pad, adb): a thin green frame round the whole game on the
        // Duo Lite (0.1). The game holds focus for the controller, so the outline goes, not the focus.
        for (View v : new View[] { root, gamePane, linkPane, game, pad, menu, link, panelArrow }) v.setDefaultFocusHighlightEnabled(false);
        setContentView(root);
        applySettings();

        displays = (DisplayManager) getSystemService(Context.DISPLAY_SERVICE);
        displays.registerDisplayListener(displayListener, ui);
        inputs = (android.hardware.input.InputManager) getSystemService(Context.INPUT_SERVICE);
        inputs.registerInputDeviceListener(devices, ui);

        emu = new Emu();
        emu.start();
        // RetroAchievements (0.33, softcore only): the client, and the saved token's login if it's on
        ra = new Ra(raCore, raStore, raUi, "SoMDual/" + VERSION + " (Android " + android.os.Build.VERSION.RELEASE + ")");
        ra.images(new File(getFilesDir(), "ra-badges"), Ra.IMAGE_BASE);   // 0.34: RA's badges and the game's icon, kept
        ra.start();
        ui.post(raTick);
        Crash.stage("launcher");
        if (prefs.getBoolean("skipLauncher", false) && lastCrash.isEmpty() && romOk() && new File(stateDir, "auto.st").exists())
            ui.post(new Runnable() { public void run() { startGame(true); } });
    }

    Host menuBridge; LinkBridge linkBridge;

    /** A page's renderer runs in its own process. If it dies (memory, a WebView bug), Android ends the app too unless this says it's
     *  handled (River King Dual 0.6): the page is made again in the same place, and the next start's report says it happened. */
    final class Client extends WebViewClient {
        @Override public boolean onRenderProcessGone(WebView view, android.webkit.RenderProcessGoneDetail d) {
            boolean isMenu = view == menu;
            Crash.note((isMenu ? "MENU" : "LINK") + " PAGE RENDERER GONE" + (d.didCrash() ? ", CRASHED" : ", KILLED") + " WHILE " + Crash.stage);
            ViewGroup parent = (ViewGroup) view.getParent();
            ViewGroup.LayoutParams lp = view.getLayoutParams();
            int at = parent != null ? parent.indexOfChild(view) : -1;
            if (parent != null) parent.removeView(view);
            view.destroy();
            WebView n = isMenu ? web("file:///android_asset/menu/index.html", menuBridge, "Host") : web("file:///android_asset/link/index.html", linkBridge, "Native");
            if (isMenu) { menu = n; n.setVisibility(menuOpen ? View.VISIBLE : View.GONE); }
            else { link = n; panelCompact = panelFull = false; syncPanel(); root.requestLayout(); }   // the new page has no card up (0.52)
            if (parent != null) parent.addView(n, at, lp);
            return true;
        }
    }

    private WebView web(String url, Object bridge, String name) {
        WebView w = new WebView(this);
        WebSettings s = w.getSettings();
        s.setJavaScriptEnabled(true);
        s.setDomStorageEnabled(true);
        s.setAllowFileAccess(true);
        s.setTextZoom(100);
        s.setMediaPlaybackRequiresUserGesture(false);
        w.setBackgroundColor(0xFF000000);
        w.setWebViewClient(new Client());
        w.setWebChromeClient(new WebChromeClient());
        w.setVerticalScrollBarEnabled(false);
        w.setFocusable(false);                    // controller focus lock: taps never move key focus here
        w.setFocusableInTouchMode(false);
        w.setDefaultFocusHighlightEnabled(false);  // a page made again after its renderer died, too
        w.setHorizontalScrollBarEnabled(false);
        w.setOverScrollMode(View.OVER_SCROLL_NEVER);
        w.setLongClickable(false);
        w.setOnLongClickListener(new View.OnLongClickListener() { public boolean onLongClick(View v) { return true; } });
        w.addJavascriptInterface(bridge, name);
        w.loadUrl(url);
        return w;
    }

    @Override protected void onResume() {
        super.onResume();
        resumed = true;
        immersive();
        if (started && !menuOpen) emu.setPaused(false);
        updatePresentation();
    }

    @Override protected void onPause() {
        super.onPause();
        resumed = false;
        emu.setPaused(true);
        clearControls();
        if (started) {
            // Give Android a bounded pause checkpoint. A slow save must still finish.
            final java.util.concurrent.CountDownLatch saved = new java.util.concurrent.CountDownLatch(1);
            emu.call(new Runnable() { public void run() {
                try { saveSession(); } finally { saved.countDown(); }
            } }, 0);
            try { saved.await(1500, java.util.concurrent.TimeUnit.MILLISECONDS); }
            catch (InterruptedException e) { Thread.currentThread().interrupt(); }
        }
    }

    /** 0.28: the Link window leaves the second display while this app can't be seen. Found on the Duo: RetroArch in
     *  front on the top screen and the Link app on the lower one, this app stopped behind them, and its Presentation
     *  still covered the lower screen (it was dismissed only in onDestroy). onResume shows it again. */
    @Override protected void onStop() {
        super.onStop();
        dropPresentation();
    }

    @Override protected void onDestroy() {
        ui.removeCallbacks(raTick);
        displays.unregisterDisplayListener(displayListener);
        inputs.unregisterInputDeviceListener(devices);
        dropPresentation();
        emu.quit();
        game.effects(0, 0);
        super.onDestroy();
    }

    @Override public void onWindowFocusChanged(boolean f) {
        super.onWindowFocusChanged(f);
        if (f) { immersive(); (menuOpen ? menu : game).requestFocus(); }
    }

    @Override public void onConfigurationChanged(Configuration c) {
        super.onConfigurationChanged(c);
        root.requestLayout();
    }

    private void immersive() {
        getWindow().getDecorView().setSystemUiVisibility(View.SYSTEM_UI_FLAG_LAYOUT_STABLE | View.SYSTEM_UI_FLAG_LAYOUT_HIDE_NAVIGATION
                | View.SYSTEM_UI_FLAG_LAYOUT_FULLSCREEN | View.SYSTEM_UI_FLAG_HIDE_NAVIGATION | View.SYSTEM_UI_FLAG_FULLSCREEN
                | View.SYSTEM_UI_FLAG_IMMERSIVE_STICKY);
    }

    // ------------------------------------------------------------------ game control

    boolean romOk() { return gfx.rom != null && gfx.crc == Sfc.ROM_CRC; }
    static long crcOf(byte[] b) { CRC32 c = new CRC32(); c.update(b, 0, b.length); return c.getValue(); }

    private boolean starting, quitting;

    void startGame(boolean cont) {
        File auto = new File(stateDir, "auto.st");
        startSession(cont && auto.exists() ? auto : null, 0);
    }

    private void startSession(final File state, final int slot) {
        if (starting || quitting || started || !romOk()) return;
        starting = true;
        emu.call(new Runnable() { public void run() {
            Crash.stage("game: load");
            String error = null, note = null;
            // a battery file of the wrong size (damage from outside: the app writes it whole) is kept as som-damaged.srm
            // and taken out of the way, so the game still starts (0.48; SaveManager.setAside)
            if (SaveManager.damaged(sramFile)) {
                try {
                    int kept = SaveManager.setAside(sramFile);
                    note = kept > 0 ? "SAVE FILE WAS DAMAGED: " + kept + (kept == 1 ? " GAME KEPT" : " GAMES KEPT")
                                    : "SAVE FILE WAS DAMAGED: STARTING WITH NO SAVES";
                    android.util.Log.w("SoMDual", "battery file damaged, set aside as " + SaveManager.DAMAGED + " (" + kept + " kept)");
                } catch (java.io.IOException e) { error = "BATTERY SAVE READ FAILED"; }
            }
            if (error == null) {
                if (Native.load(romFile.getAbsolutePath()) != 0) error = "ROM LOAD FAILED";
                else if (Native.sramLoad(sramFile.getAbsolutePath()) < 0) error = "BATTERY SAVE READ FAILED";
                else if (state != null && stateLoad(state.getAbsolutePath()) != 0) error = "STATE LOAD FAILED";
            }
            if (error != null) {
                Native.unload();                                   // nothing loaded is fine (som_unload)
                Crash.stage("launcher");
            } else {
                emu.newSession();
                Crash.stage("game: play");
            }
            final String failure = error, said = note;
            ui.post(new Runnable() { public void run() {
                starting = false;
                if (isDestroyed() || isFinishing()) return;
                if (failure != null) {
                    android.util.Log.w("SoMDual", failure);
                    evalMenu("window.show&&show('launcher');window.toast&&toast('" + failure + "')");
                    android.widget.Toast.makeText(MainActivity.this, failure, android.widget.Toast.LENGTH_LONG).show();
                    return;
                }
                devUsed = codeHp || codeGame;
                started = true;
                ra.gameStart(romFile.getAbsolutePath(), romKey(), state == null, "");
                closeMenu();
                if (said != null) android.widget.Toast.makeText(MainActivity.this, said, android.widget.Toast.LENGTH_LONG).show();
                if (slot > 0) game.showOsd("LOADED SLOT " + slot);
            } });
        } }, 0);
    }

    private void clearControls() {
        controls.clear();
        pad.bits = 0;
        pad.invalidate();
        hotHeld = hotUsed = rewindHeld = false;
        comboDown.clear();
        lastNav = 0;
        emu.comboHeld = false;
    }

    void openMenu() {
        if (menuOpen) return;
        setPanel(false, false);     // the panel is above the menu
        dropFull();                 // and so is the card's field, beside the game or on the second display
        emu.setPaused(true);
        clearControls();
        menuOpen = true;
        syncPanel();
        menu.setVisibility(View.VISIBLE);
        menu.requestFocus();
        evalMenu("window.show&&show('pause')");
    }

    void closeMenu() {
        clearControls();
        menuOpen = false;
        menu.setVisibility(View.GONE);
        evalMenu("window.sleep&&sleep()");          // the launcher's scene stops animating while hidden (show() wakes it)
        game.requestFocus();
        if (started && resumed) { emu.setPaused(false); ra.resumed(); }
        syncPanel();
    }

    // ------------------------------------------------------------------ SINGLE SCREEN (River King Dual, after Xenogears Dual's panel)
    // The game fills the window. Link's page sits just past the right edge, still running, so its map keeps up; the arrow slides
    // it in over the game. The game keeps running under it, and its controller input stays with the game.
    PanelArrow panelArrow;
    boolean panelOpen;
    private float panelT;                       // 0 shut .. 1 open
    private android.animation.ValueAnimator panelAnim;

    boolean singleScreen() { return prefs.getString("layout", "second").equals("single"); }

    /* The signed end card, small (0.48; the Dual Playbook's "Single screen: the end card shrinks after it's signed", as
     * Wario Land 2 Dual 0.22): once the card is signed and SAVEd on one screen, the page asks for the panel as a 4:3 box
     * at the right edge (PanelGeom.compactW/H, DualLayout), so the ending plays on round it; a tap on it brings the
     * whole card back. Shutting the panel while it's small (the arrow, LINK PANEL, Back, the pause menu) shuts the card. */
    volatile boolean panelCompact;

    void setPanelCompact(boolean on) {
        if (panelCompact == on) return;
        panelCompact = on && singleScreen();
        panelFull = false;                          // SAVE: from the whole screen straight to the box (0.52)
        android.util.Log.i("SoMDual", "end card " + (panelCompact ? "small (signed)" : "full size"));
        syncPanel();
        root.requestLayout();
    }

    /* TAP TO SIGN (0.52; the Dual Playbook's "Tap to sign: the field fills the screen", Portrait of Ruin Dual 0.54-0.59's):
     * while the end card's field is open the Link page has the whole of the screen it is on (DualLayout), in every layout;
     * the game runs on underneath. The page asks (LinkBridge.panelFull); where it can't be had (the pause menu up, the
     * panel shut meanwhile) it is told at once. The app folds it for Back, MENU, the pause menu and a screen that went. */
    volatile boolean panelFull;

    void setPanelFull(boolean on) {
        if (on && (menuOpen || !linkVisibleSomewhere())) { evalLink("window.onPadShut&&onPadShut()"); return; }
        if (panelFull == on) return;
        panelFull = on;
        if (on && singleScreen()) {                 // tapped while the panel was still sliding in
            if (panelAnim != null) { panelAnim.cancel(); panelAnim = null; }
            panelT = 1;
        }
        syncPanel();
        root.requestLayout();
    }

    /** Folds the card's field: the card again, its ink kept (the page's onPadShut). */
    void dropFull() {
        if (!panelFull) return;
        panelFull = false;
        syncPanel();
        root.requestLayout();
        evalLink("window.onPadShut&&onPadShut()");
    }

    /** Back and MENU in play, one step a press (0.52, the playbook's): the card's field folds, then Link over the game goes,
     *  then the panel shuts, then the pause menu. */
    void stepBack() {
        if (panelFull) dropFull();
        else if (linkOverlay) { linkOverlay = false; root.requestLayout(); }
        else if (panelOpen) setPanel(false, true);
        else openMenu();
    }

    void setPanel(boolean open, boolean animate) {
        if (open && (!singleScreen() || !started || menuOpen || panelFull)) return;
        if (!open && singleScreen() && (panelCompact || panelFull)) {   // the small card, or the field: gone at once, no slide
            panelCompact = panelFull = false;
            root.requestLayout();
            animate = false;
        }
        // the page hears of each change (0.52): shut, a small card is shut with the panel and the field folds; opened again
        // during the ending, a card shut before comes back
        if (panelOpen != open) evalLink("window.onPanel&&onPanel(" + open + ")");
        panelOpen = open;
        if (panelAnim != null) { panelAnim.cancel(); panelAnim = null; }
        if (!animate) { panelT = open ? 1 : 0; syncPanel(); return; }
        panelAnim = android.animation.ValueAnimator.ofFloat(panelT, open ? 1 : 0);
        panelAnim.setDuration(260);
        panelAnim.setInterpolator(new android.view.animation.DecelerateInterpolator());
        panelAnim.addUpdateListener(new android.animation.ValueAnimator.AnimatorUpdateListener() {
            public void onAnimationUpdate(android.animation.ValueAnimator a) { panelT = (Float) a.getAnimatedValue(); syncPanel(); }
        });
        panelAnim.start();
    }

    /** Puts the panel and arrow where panelT says, and shows the arrow only in play. */
    void syncPanel() {
        if (panelArrow == null || root == null) return;
        if (!singleScreen()) {
            panelOpen = false; panelT = 0;
            linkPane.setTranslationX(0); panelArrow.setTranslationX(0);
            if (panelArrow.getVisibility() != View.GONE) panelArrow.setVisibility(View.GONE);
            return;
        }
        int pw = root.panelW;
        linkPane.setTranslationX(pw * (1 - panelT));
        panelArrow.setTranslationX(-pw * panelT);
        panelArrow.setOpen(panelT);
        int vis = started && !menuOpen && !panelFull ? View.VISIBLE : View.GONE;
        if (panelArrow.getVisibility() != vis) panelArrow.setVisibility(vis);
    }

    void quitToLauncher() {
        if (!started) return;
        quitting = true;
        started = false;
        ra.gameOver();
        setPanel(false, false);
        emu.call(new Runnable() { public void run() {
            Crash.stage("game: quit");
            saveSession();
            Native.unload();
            Crash.stage("launcher");
            ui.post(new Runnable() { public void run() {
                if (isDestroyed()) return;
                quitting = false;
                game.clearFrame();
                game.invalidate();
                evalMenu("window.show&&show('launcher')");
            } });
        } }, 0);
    }

    private void reportSaveFailure(final String message) {
        android.util.Log.w("SoMDual", message);
        ui.post(new Runnable() { public void run() {
            android.widget.Toast.makeText(MainActivity.this, message, android.widget.Toast.LENGTH_LONG).show();
        } });
    }

    private void saveSession() {
        saveSram(true);
        if (!saveSlot("auto")) reportSaveFailure("AUTO SAVE FAILED");
    }

    /** Runs on the emulation thread. The state (somjni.c: .tmp, then renamed), then its picture beside it under the same name:
     *  the game's last frame as it ran, whole (400 x 224 with WIDESCREEN on), never a menu or the Link page, which aren't in
     *  the core's picture. Also a .tmp and renamed. With no frame to keep, the old picture goes, so a card never shows a
     *  picture of another save (the Dual Playbook's save states: the dimmed logo stands in). */
    boolean saveSlot(String name) {
        int r = Native.stateSave(new File(stateDir, name + ".st").getAbsolutePath());
        if (r != 0) return false;
        File png = new File(stateDir, name + ".png"), tmp = new File(stateDir, name + ".png.tmp");
        Bitmap f = emu.lastFrame();
        if (f != null && f.getWidth() >= 512) f = Bitmap.createScaledBitmap(f, f.getWidth() / 2, f.getHeight(), false);   // rows doubled for hires text
        boolean pic = false;
        if (f != null) {
            try {
                try (FileOutputStream o = new FileOutputStream(tmp)) {
                    pic = f.compress(Bitmap.CompressFormat.PNG, 100, o);
                }
                pic = pic && tmp.renameTo(png);
            } catch (Exception e) { pic = false; }
        }
        if (!pic) { tmp.delete(); png.delete(); }
        return true;
    }

    /** The four slots, number and time saved (0 when empty), for the menu's and the Link page's SAVE STATES. */
    JSONArray slotsJson() {
        JSONArray slots = new JSONArray();
        try {
            for (int i = 1; i <= SLOTS; i++) {
                File f = new File(stateDir, "slot" + i + ".st");
                JSONObject sl = new JSONObject();
                sl.put("n", i);
                sl.put("time", f.exists() ? f.lastModified() : 0);
                slots.put(sl);
            }
        } catch (Exception ignored) {}
        return slots;
    }

    /** A numbered slot saved from the pause menu or the Link page, while a game runs. Any thread but the emulation one. */
    boolean saveToSlot(final int slot) {
        if (!started || slot < 1 || slot > SLOTS) return false;
        final boolean[] ok = { false };
        emu.call(new Runnable() { public void run() { ok[0] = saveSlot("slot" + slot); } }, 3000);
        return ok[0];
    }

    /** Native.restoreState, counted (on the emulation thread, as every core call that runs the game): the Link page reads the
     *  count (LinkBridge.loads) and takes the bag in play again after a load, so a scene straight after one doesn't list
     *  the whole bag as FOUND (0.20). Failed loads count too: a load the core began may have changed memory. */
    int stateLoad(String path) {
        // Pre-import states must keep the current battery RAM, including unsaved changes.
        long at = prefs.getLong("sramImportAt", 0);
        boolean older = at > 0 && new File(path).lastModified() <= at;
        if (older && !saveSram(false)) return -1;
        int r = Native.restoreState(path, older);
        stateLoads++;
        return r;
    }

    /** A numbered slot loaded from the pause menu, the launcher or the Link page. With no game running the game starts from it
     *  (the playbook's startFromSlot). Closes the menu, the Link panel or overlay, and says LOADED SLOT n on the game. */
    boolean loadFromSlot(final int slot) {
        final File f = new File(stateDir, "slot" + slot + ".st");
        if (slot < 1 || slot > SLOTS || !f.exists()) return false;
        if (!started) {
            if (!romOk()) return false;
            ui.post(new Runnable() { public void run() {
                startSession(f, slot);
            } });
            return true;
        }
        final boolean[] ok = { false };
        emu.call(new Runnable() { public void run() { ok[0] = stateLoad(f.getAbsolutePath()) == 0; } }, 3000);
        if (ok[0]) ui.post(new Runnable() { public void run() {
            closeMenu();
            if (panelOpen) setPanel(false, true);
            if (linkOverlay) { linkOverlay = false; root.requestLayout(); }
            game.showOsd("LOADED SLOT " + slot);
        } });
        return ok[0];
    }

    /** Slot screenshot as a data: URL for the menu and the Link screen ("" when there is none). */
    String slotThumb(int slot) {
        File f = new File(stateDir, "slot" + slot + ".png");
        if (!f.exists()) return "";
        try {
            byte[] b = SaveManager.read(f, 4 << 20);
            return "data:image/png;base64," + Base64.encodeToString(b, Base64.NO_WRAP);
        } catch (Exception e) { return ""; }
    }

    void applySettings() {
        game.aspect = prefs.getString("aspect", "square");
        game.integer = prefs.getBoolean("integer", false);
        game.showStats = prefs.getBoolean("stats", false);
        game.hpMode = HpBars.mode(prefs.getString("enemyHp", HpBars.HURT));   // ENEMY HP (0.43)
        game.chargeOn = prefs.getBoolean("chargeMeter", false);              // CHARGE METER (0.56)
        loadCodes();
        applyEffects();
        pad.opacity = prefs.getInt("padOpacity", 70);
        updatePadVisibility();
        root.requestLayout();
        game.invalidate();
    }

    // GRAPHICS (0.59; the user: "Let's add some graphcial options, in the vein of hd-2d effects and other post processing, light
    // sun rays and depth. All should be a togglable under graphics"): each effect its own switch, all off by default
    static final String[] GFX_KEYS = { "gfxRays", "gfxGlow", "gfxBlur", "gfxDepth", "gfxColor", "gfxShadow", "gfxCloud", "gfxWeather" };    // the last three 0.61
    static final int[] GFX_BITS = { GfxRenderer.RAYS, GfxRenderer.GLOW, GfxRenderer.BLUR, GfxRenderer.DEPTH, GfxRenderer.COLOR, GfxRenderer.SHADOW, GfxRenderer.CLOUD, GfxRenderer.WEATHER };
    static final String[] LOOKS = { "off", "lcd", "crt", "crtflat" };
    volatile boolean gfxPacks;             // an effect is on: the core tells what each pixel is
    int gfxAsked = -1;
    String look() { String s = prefs.getString("screen", "off"); for (String l : LOOKS) if (l.equals(s)) return s; return "off"; }

    /** GRAPHICS' settings to the view and the core. Only the screen look on needs nothing of the core; all off, nothing runs. */
    void applyEffects() {
        int bits = 0;
        for (int i = 0; i < GFX_KEYS.length; i++) if (prefs.getBoolean(GFX_KEYS[i], false)) bits |= GFX_BITS[i];
        int screen = java.util.Arrays.asList(LOOKS).indexOf(look());
        game.effects(bits, screen);
        if (!game.fxCant.isEmpty()) bits = screen = 0;
        final boolean want = bits != 0;
        int all = bits << 2 | screen;
        if (all == gfxAsked) return;
        if (link != null) evalLink("window.onScreen&&onScreen('" + LOOKS[screen] + "')");
        gfxAsked = all;
        Runnable r = new Runnable() { public void run() {
            Native.setOption("dual_gfx", want ? "on" : "off"); gfxPacks = want;
            if (emu != null) emu.again();
        } };
        if (emu == null) r.run(); else emu.call(r, 0);          // the core's line threads read it: between frames only
    }
    /** GameView, any thread: the effects ended by themselves. */
    void effectsFailed() {
        ui.post(new Runnable() { public void run() {
            applyEffects();
            evalMenu("window.refresh&&refresh()");
        } });
    }

    void updatePadVisibility() {
        String mode = prefs.getString("touch", "auto");
        boolean show = mode.equals("on") || (mode.equals("auto") && !usingPad);
        pad.setVisibility(show ? View.VISIBLE : View.GONE);
    }

    static final int SLOTS = 4;

    /** QUALITY OF LIFE's settings (menu.js page qol) and the core's options for them. */
    static final String[] QOL_KEYS = { "qolSwing", "qolAim", "qolRing", "qolChest", "qolMp", "qolMagic", "qolRun", "qolFix", "qolCamera" };
    static final String[] QOL_OPTS = { "dual_qol_swing", "dual_qol_aim", "dual_qol_ring", "dual_qol_chest", "dual_qol_mp", "dual_qol_magic", "dual_qol_run", "dual_qol_fix", "dual_qol_camera" };

    /** WIDESCREEN's width (0.39; the user, for the Konkr Pocket Advance's 3:2 screen: "Let's go ahead with an automatic"): the
     *  game pixels each side that give the picture the shape of the game's own view, in bsnes-hd's steps of 8, at most 72
     *  (16:9, all 0.1-0.38 had) and 0 on a view 4:3 or narrower. TV 4:3 pixels are 8/7 wide, so they take fewer: 48 on a 16:9
     *  view, as 0.38's 16:10 gave. A 960 x 640 view (the Konkr) gives 40: a 336 x 224 picture. */
    static int wideFit(float w, float h, String aspect) {
        if (w <= 0 || h <= 0) return 72;
        float par = aspect.equals("4:3") ? 8f / 7f : 1f;
        int ws = Math.round((224f * w / h / par - 256f) / 16f) * 8;
        return Math.max(0, Math.min(72, ws));
    }
    /** The fit for the game's view as laid out, or before that the display's own shape (landscape). */
    int wideFitNow() {
        String a = prefs.getString("aspect", "square");
        if (game != null && game.getWidth() > 0 && game.getHeight() > 0) return wideFit(game.getWidth(), game.getHeight(), a);
        android.graphics.Point p = new android.graphics.Point();
        getWindowManager().getDefaultDisplay().getRealSize(p);
        return wideFit(Math.max(p.x, p.y), Math.min(p.x, p.y), a);
    }
    int wideWs = -1;                // the width last asked of the core
    /** The shape WIDESCREEN gives here, for DISPLAY's note: the nearest of the usual ones to the picture's, or "" for none. */
    String wideShape() {
        int ws = wideWs >= 0 ? wideWs : wideFitNow();
        if (ws <= 0) return "";
        float r = (256f + 2 * ws) * (prefs.getString("aspect", "square").equals("4:3") ? 8f / 7f : 1f) / 224f;
        String[] n = { "16:9", "16:10", "5:3", "3:2", "4:3" };
        float[] v = { 16f / 9, 1.6f, 5f / 3, 1.5f, 4f / 3 };
        int best = 0;
        for (int i = 1; i < v.length; i++) if (Math.abs(v[i] - r) < Math.abs(v[best] - r)) best = i;
        return n[best];
    }
    /** WIDESCREEN on or off and its width, from the setting and the view's shape (between frames, as every core option). */
    void applyWide() {
        wideWs = wideFitNow();
        Native.setOption("dual_wide", prefs.getBoolean("wide", true) && wideWs > 0 ? "on" : "off");
        Native.setOption("bsnes_mode7_widescreen", wideWs + "px");
    }
    /** The game's view changed size (a layout, a split, the side panel, another display): fit WIDESCREEN to it again. */
    void gameSized() {
        if (prefs != null && wideFitNow() != wideWs) applyWide();
        if (emu != null && gfxAsked > 0) emu.call(new Runnable() { public void run() { emu.again(); } }, 0);   // a still picture at its new size
    }

    /** Core options from settings, at once (between frames): WIDESCREEN (the HUD kept 4:3, the off-screen patch, docs/
     *  widescreen.md; since 0.39 its width fits the screen, wideFit) and NO SLOWDOWN (the CPU at 200%). */
    void applyCoreOptions() {
        applyWide();
        Native.setOption("dual_oc", prefs.getBoolean("overclock", true) ? "on" : "off");
        Native.setOption("dual_allies", prefs.getBoolean("allies", true) ? "on" : "off");
        Native.setOption("dual_misses", prefs.getBoolean("misses", true) ? "on" : "off");
        // QUALITY OF LIFE (0.25): game changes, off by default; the core makes each at a safe frame end (native/somqol.inc)
        for (int i = 0; i < QOL_KEYS.length; i++)
            Native.setOption(QOL_OPTS[i], prefs.getBoolean(QOL_KEYS[i], false) ? "on" : "off");
        // REWIND (0.23): turning it off frees the history, so with a game running only between frames
        final String rw = prefs.getBoolean("rewind", true) ? "on" : "off";
        if (emu == null) Native.setOption("dual_rewind", rw);
        else emu.call(new Runnable() { public void run() { Native.setOption("dual_rewind", rw); } }, 0);
    }

    // ------------------------------------------------------------------ playtest codes (hidden, Konami code)
    volatile boolean codeHp, devUsed;

    /** Runs on the emulation thread after every frame while an always-on code is enabled. */
    void applyCodes() {
        if (!Sfc.inField()) return;
        if (codeHp) for (int k = 0; k < 3; k++) fillHp(k);
    }
    /** A character's HP to its maximum (and MP, for the two who have it). Emulation thread. */
    void fillHp(int k) {
        if (!Sfc.joined(k)) return;
        int b = Sfc.CHAR + k * Sfc.CHAR_STEP, m = Sfc.u16(b + Sfc.HP_MAX);
        if (m > 0 && m < 1000) { Native.poke(b + Sfc.HP, m & 255); Native.poke(b + Sfc.HP + 1, m >> 8); }
        int mm = Native.peek(b + Sfc.MP_MAX);
        if (mm > 0 && mm < 100) Native.poke(b + Sfc.MP, mm);
    }

    /** 0.49 (the user: "ADD an exp and item drop chance multiplier to dev codes"): EXP and DROP MULTIPLIER, changes to
     *  the game the core makes at a safe frame end (native/somdev.inc); "1" is the game's own. Hidden codes are off. */
    volatile boolean codeGame;

    void loadCodes() {
        boolean unlocked = prefs.getBoolean("devUnlock", false);
        codeHp = unlocked && prefs.getBoolean("codeHp", false);
        String exp = unlocked ? prefs.getString("codeExp", "1") : "1", drop = unlocked ? prefs.getString("codeDrop", "1") : "1";
        Native.setOption("dual_dev_exp", exp);
        Native.setOption("dual_dev_drop", drop);
        codeGame = !exp.equals("1") || !drop.equals("1");
        if (codeHp || codeGame) devUsed = true;
    }

    /** One-shot playtest actions. Returns a short message for the menu. */
    String devAction(final String what) {
        if (!started) return "START A GAME FIRST";
        devUsed = true;
        final String[] msg = { "DONE" };
        if (!emu.call(new Runnable() { public void run() {
            if (what.equals("hp")) {
                for (int k = 0; k < 3; k++) fillHp(k);
                msg[0] = "HP AND MP FULL";
            } else if (what.equals("gp")) {
                int g = 999999; Native.poke(Sfc.GOLD, g & 255); Native.poke(Sfc.GOLD + 1, (g >> 8) & 255); Native.poke(Sfc.GOLD + 2, g >> 16);
                msg[0] = "999999 GP";
            }
        } }, 1000)) return "COMMAND TIMED OUT";
        return msg[0];
    }

    /** DualLayout's mode changed (a split, the side panel, a second display come or gone): a menu on show reads the screens
     *  again, so SCREENS shows SWAP SCREENS only where there are two places to swap and the foot names the mode (0.47).
     *  Posted: this comes from a layout pass. */
    void screensChanged() {
        ui.post(new Runnable() { public void run() {
            if (resumed && !isDestroyed()) updatePresentation();
            if (menu != null && menu.getVisibility() == View.VISIBLE) evalMenu("window.refresh&&refresh()");
        } });
    }

    boolean linkVisibleSomewhere() {
        return presentation != null || root.split != 0 || root.side || linkOverlay || panelOpen;
    }

    // ------------------------------------------------------------------ second display (presentation)

    void updatePresentation() {
        Display target = null;
        String split = prefs.getString("split", "auto");
        boolean local = split.equals("lr") || split.equals("tb")
                || (split.equals("auto") && root.hinge != null);
        if (resumed && prefs.getBoolean("useExternal", true) && !singleScreen() && !local) {
            Display mine = getWindowManager().getDefaultDisplay();
            for (Display d : displays.getDisplays(DisplayManager.DISPLAY_CATEGORY_PRESENTATION))
                if (d.getDisplayId() != mine.getDisplayId()) { target = d; break; }
        }
        if (presentation != null && (target == null || presentation.getDisplay().getDisplayId() != target.getDisplayId()))
            dropPresentation();
        if (target != null && presentation == null) {
            try {
                presentation = new LinkPresentation(this, target);
                // Controller focus lock: the Link display's window can be touched but never takes input focus, so tapping it doesn't
                // steal the controller from the game (Android moves focus to the last touched display otherwise).
                presentation.getWindow().addFlags(WindowManager.LayoutParams.FLAG_NOT_FOCUSABLE);
                ((ViewGroup) link.getParent()).removeView(link);
                FrameLayout box = new FrameLayout(presentation.getContext());
                box.setBackgroundColor(0xFF000000);
                box.addView(link, new FrameLayout.LayoutParams(-1, -1));
                presentation.setContentView(box);
                presentation.show();
                presBox = box;
            } catch (Exception e) {
                android.util.Log.w("SoMDual", "Second display unavailable", e);
                dropPresentation();
            }
        }
        placePanes();
        if (resumed && panelFull && !linkVisibleSomewhere()) dropFull();   // the screen the card's field was on has gone (0.52)
    }

    /** The Link window off the second display, back in this activity's own pane (and the game's pane home first, 0.47). */
    void dropPresentation() {
        if (presentation == null) return;
        gameHome();
        ViewGroup p = (ViewGroup) link.getParent();
        if (p != null) p.removeView(link);
        try { presentation.dismiss(); }
        catch (RuntimeException e) { android.util.Log.w("SoMDual", "Second display disconnected", e); }
        presentation = null;
        presBox = null;
        linkPane.addView(link, new FrameLayout.LayoutParams(-1, -1));
        root.requestLayout();
    }

    /** A local split takes precedence. The menu always stays on the main display. */
    void placePanes() {
        boolean away = presentation != null && presBox != null && prefs.getBoolean("swap", false);
        if (away != gameAway()) {
            if (away) {
                if (link.getParent() != linkPane) {
                    ViewGroup p = (ViewGroup) link.getParent();
                    if (p != null) p.removeView(link);
                    linkPane.addView(link, new FrameLayout.LayoutParams(-1, -1));
                }
                root.removeView(gamePane);
                presBox.addView(gamePane, new FrameLayout.LayoutParams(-1, -1));
            } else {
                gameHome();
                if (presBox != null) {
                    ViewGroup p = (ViewGroup) link.getParent();
                    if (p != null) p.removeView(link);
                    presBox.addView(link, new FrameLayout.LayoutParams(-1, -1));
                }
            }
        }
        root.requestLayout();
    }

    /** The game's pane is in the second display's window (SWAP SCREENS, placePanes). */
    boolean gameAway() { return gamePane.getParent() != root; }

    /** The game's pane back in this window, under Link's pane, the menu and the arrow. */
    private void gameHome() {
        if (!gameAway()) return;
        ViewGroup p = (ViewGroup) gamePane.getParent();
        if (p != null) p.removeView(gamePane);
        root.addView(gamePane, 0);
    }

    /** Presentation that hands any key or stick input it receives straight back to the game. */
    final class LinkPresentation extends Presentation {
        LinkPresentation(Context c, Display d) { super(c, d); }
        @Override public boolean dispatchKeyEvent(KeyEvent e) { return MainActivity.this.dispatchKeyEvent(e); }
        @Override public boolean dispatchGenericMotionEvent(MotionEvent e) {
            return (e.getSource() & InputDevice.SOURCE_JOYSTICK) == InputDevice.SOURCE_JOYSTICK
                    ? MainActivity.this.dispatchGenericMotionEvent(e) : super.dispatchGenericMotionEvent(e);
        }
        @Override public void onBackPressed() { MainActivity.this.dispatchKeyEvent(new KeyEvent(KeyEvent.ACTION_DOWN, KeyEvent.KEYCODE_BACK)); }
    }

    // ------------------------------------------------------------------ input

    @Override public boolean dispatchKeyEvent(KeyEvent e) {
        int code = e.getKeyCode();
        if (code == KeyEvent.KEYCODE_VOLUME_UP || code == KeyEvent.KEYCODE_VOLUME_DOWN || code == KeyEvent.KEYCODE_VOLUME_MUTE)
            return super.dispatchKeyEvent(e);
        boolean down = e.getAction() == KeyEvent.ACTION_DOWN;
        if (e.getAction() == KeyEvent.ACTION_UP && code == swallowUp) { swallowUp = -1; return true; }
        if (isGamepad(e) && !usingPad) { usingPad = true; updatePadVisibility(); }
        if (rebindTarget >= 0 && down && e.getRepeatCount() == 0) {
            int idx = rebindTarget;
            rebindTarget = -1;
            swallowUp = code;
            // Back cancels the wait and is never bound (Dual Playbook 05; 0.23-0.44 bound it). The menu hears
            // onRebind(idx, res): 1 taken, -1 cancelled, -2 the COMBO KEY pressed for a combo (a combo is two keys)
            if (code == KeyEvent.KEYCODE_BACK) { evalMenu("window.onRebind&&onRebind(" + idx + ",-1)"); return true; }
            int res = idx >= Sfc.COMBO_FIRST && code == binds.hotkey ? -2 : 1;
            binds.assign(code, idx);
            prefs.edit().putString("keyBinds", binds.save()).apply();
            evalMenu("window.onRebind&&onRebind(" + idx + "," + res + ")");
            return true;
        }
        int btn = binds.button(code);
        // the menu's own moves (0.45): with a direction, A or B cleared in CONTROLLER BUTTONS (no key), the pad's own
        // d-pad and face buttons still move it, as the defaults have them (the bottom button B back, the right one A ok)
        int navBtn = btn;
        if (menuOpen && btn < 0) {
            if (code == KeyEvent.KEYCODE_DPAD_UP) navBtn = 0; else if (code == KeyEvent.KEYCODE_DPAD_DOWN) navBtn = 1;
            else if (code == KeyEvent.KEYCODE_DPAD_LEFT) navBtn = 2; else if (code == KeyEvent.KEYCODE_DPAD_RIGHT) navBtn = 3;
            else if (code == KeyEvent.KEYCODE_BUTTON_A) navBtn = 4; else if (code == KeyEvent.KEYCODE_BUTTON_B) navBtn = 5;
        }
        int player = playerOf(e);
        if (player > 0) {                                          // players 2 and 3: the game's own buttons, nothing else
            if (menuOpen || btn < 0 || btn >= 12) return true;
            int b2 = Sfc.BUTTON_BITS[btn];
            controls.button(player, b2, down);
            return true;
        }
        // Combos (0.23; the user: "L3+L1 - Save state 1, L3 + L2 - Load Save State 1, L3 + X - Rewind, L3+R1 - Fast
        // Forward"): while the COMBO KEY is held, a combo's key does the combo instead of its own job, until it is let go.
        // The COMBO KEY's own job (L3's: the Link panel) is done when it is let go with no combo made; one that is a game
        // button goes to the game as ever. Before the menu's keys: a combo's key let go after a menu opened still ends it.
        if (!down && comboDown.get(code)) {
            comboDown.delete(code);
            int c = binds.combo.get(code, -1);
            if (c == Sfc.C_REWIND) rewindHeld = false;
            return true;
        }
        if (code == binds.hotkey) {
            boolean gameKey = btn >= 0 && btn < 12;
            if (down) {
                if (e.getRepeatCount() == 0) { hotHeld = true; hotUsed = false; }
                if (!gameKey) return true;
            } else {
                boolean tap = hotHeld && !hotUsed;
                hotHeld = false; rewindHeld = false;
                if (!gameKey) { if (tap && !menuOpen) hotkeyTap(btn); return true; }
            }
        } else if (hotHeld && down && !menuOpen) {
            int c = binds.comboOf(code);
            if (c >= 0) {
                if (e.getRepeatCount() == 0) { hotUsed = true; comboDown.put(code, true); combo(c); }
                return true;
            }
        }
        if (menuOpen) {
            if (!down) return true;
            String nav = null;
            if (navBtn == 0) nav = "up"; else if (navBtn == 1) nav = "down"; else if (navBtn == 2) nav = "left"; else if (navBtn == 3) nav = "right";
            else if (navBtn == 5 || navBtn == 11 || code == KeyEvent.KEYCODE_ENTER || code == KeyEvent.KEYCODE_DPAD_CENTER) nav = "ok";     // A, START
            else if (navBtn == 4 || navBtn == Sfc.MENU || code == KeyEvent.KEYCODE_BACK || code == KeyEvent.KEYCODE_ESCAPE) nav = "back";  // B
            // held, A and B count once (0.52: one step a press); a direction goes on
            if (nav != null) { if (e.getRepeatCount() == 0 || !(nav.equals("ok") || nav.equals("back"))) evalMenu("window.pad&&pad('" + nav + "')"); return true; }
            return code == KeyEvent.KEYCODE_BACK || super.dispatchKeyEvent(e);
        }
        if (code == KeyEvent.KEYCODE_BACK || btn == Sfc.MENU) {
            if (down && e.getRepeatCount() == 0) stepBack();
            return true;
        }
        if (btn < 0) return super.dispatchKeyEvent(e);
        if (btn == Sfc.PANEL) { if (down && e.getRepeatCount() == 0) setPanel(!panelOpen, true); return true; }
        if (btn == Sfc.FAST) { if (down && e.getRepeatCount() == 0) toggleFast(); return true; }
        if (btn < 12) controls.button(0, Sfc.BUTTON_BITS[btn], down);
        if (down && e.getRepeatCount() == 0 && started) quickKey(btn);
        return true;
    }

    /** SAVE and LOAD: the hotkeys keep their own hidden quick state, never a slot, and never ask. */
    private void quickKey(int btn) {
        if (btn == Sfc.SAVE) emu.call(new Runnable() { public void run() { boolean ok = saveSlot("quick"); game.showOsd(ok ? "QUICK SAVED" : "SAVE FAILED"); } }, 0);
        if (btn == Sfc.LOAD) emu.call(new Runnable() { public void run() {
            File f = new File(stateDir, "quick.st");
            game.showOsd(!f.exists() ? "NO QUICK SAVE YET" : stateLoad(f.getAbsolutePath()) == 0 ? "QUICK LOADED" : "LOAD FAILED");
        } }, 0);
    }

    /** The COMBO KEY let go with no combo made: its own job, as a press of it would do. */
    private void hotkeyTap(int btn) {
        if (btn == Sfc.MENU) stepBack();
        else if (btn == Sfc.PANEL) setPanel(!panelOpen, true);
        else if (btn == Sfc.FAST) toggleFast();
        else if (started) quickKey(btn);
    }

    /** Fast-forward on or off (0.29; the user: "make FF hotkey a toggle not hold", then "Button combo should toggle it as
     *  well, not require holding it"). The FAST key, the FAST combo and the Link page's FF button share ffOn. */
    private void toggleFast() {
        if (!started) return;
        ffOn = !ffOn;
        game.showOsd(ffOn ? "FAST FORWARD" : "NORMAL SPEED");
    }

    /** A combo made (Sfc.C_*). Slot 1 is the SAVE STATES sheet's first card, saved over without asking, as the quick keys. */
    private void combo(int c) {
        if (c == Sfc.C_REWIND) {
            rewindHeld = true;
            if (started && !prefs.getBoolean("rewind", true)) game.showOsd("REWIND IS OFF");
            return;
        }
        if (c == Sfc.C_FAST) { toggleFast(); return; }
        if (!started) return;
        if (c == Sfc.C_SAVE1) emu.call(new Runnable() { public void run() { game.showOsd(saveSlot("slot1") ? "SAVED TO SLOT 1" : "SAVE FAILED"); } }, 0);
        if (c == Sfc.C_LOAD1) emu.call(new Runnable() { public void run() {
            File f = new File(stateDir, "slot1.st");
            game.showOsd(!f.exists() ? "SLOT 1 IS EMPTY" : stateLoad(f.getAbsolutePath()) == 0 ? "LOADED SLOT 1" : "LOAD FAILED");
        } }, 0);
    }

    private static boolean isGamepad(KeyEvent e) {
        int s = e.getSource();
        return (s & InputDevice.SOURCE_GAMEPAD) == InputDevice.SOURCE_GAMEPAD || (s & InputDevice.SOURCE_JOYSTICK) == InputDevice.SOURCE_JOYSTICK
                || (s & InputDevice.SOURCE_KEYBOARD) == InputDevice.SOURCE_KEYBOARD && e.getDevice() != null && !e.getDevice().isVirtual();
    }

    private int lastNav;

    @Override public boolean dispatchGenericMotionEvent(MotionEvent e) {
        if ((e.getSource() & InputDevice.SOURCE_JOYSTICK) != InputDevice.SOURCE_JOYSTICK || e.getAction() != MotionEvent.ACTION_MOVE)
            return super.dispatchGenericMotionEvent(e);
        if (!usingPad) { usingPad = true; updatePadVisibility(); }
        float x = e.getAxisValue(MotionEvent.AXIS_HAT_X), y = e.getAxisValue(MotionEvent.AXIS_HAT_Y);
        float sx = e.getAxisValue(MotionEvent.AXIS_X), sy = e.getAxisValue(MotionEvent.AXIS_Y);
        if (Math.abs(sx) > Math.abs(x)) x = sx;
        if (Math.abs(sy) > Math.abs(y)) y = sy;
        int b = 0;
        if (x < -0.5f) b |= Sfc.LEFT; else if (x > 0.5f) b |= Sfc.RIGHT;
        if (y < -0.5f) b |= Sfc.UP; else if (y > 0.5f) b |= Sfc.DOWN;
        int dp = devicePlayer.get(e.getDeviceId(), 0);
        if (dp > 0) { controls.stick(dp, menuOpen ? 0 : b); return true; }         // player 2 or 3's stick
        if (menuOpen) {
            if (b != lastNav && b != 0) {
                String nav = (b & Sfc.UP) != 0 ? "up" : (b & Sfc.DOWN) != 0 ? "down" : (b & Sfc.LEFT) != 0 ? "left" : "right";
                evalMenu("window.pad&&pad('" + nav + "')");
            }
            lastNav = b;
            controls.stick(0, 0);
        } else controls.stick(0, b);
        return true;
    }

    // ------------------------------------------------------------------ JS helpers

    void evalMenu(final String js) { ui.post(new Runnable() { public void run() { menu.evaluateJavascript(js, null); } }); }
    void evalLink(final String js) { ui.post(new Runnable() { public void run() { link.evaluateJavascript(js, null); } }); }

    String romB64(int off, int len) {
        byte[] r = gfx.rom;
        if (r == null || off < 0 || len <= 0 || off >= r.length) return "";
        return Base64.encodeToString(r, off, Math.min(len, r.length - off), Base64.NO_WRAP);
    }

    JSONObject romInfo() throws Exception {
        JSONObject o = new JSONObject();
        o.put("present", gfx.rom != null);
        if (gfx.rom != null) {
            long crc = gfx.crc;
            o.put("ok", crc == Sfc.ROM_CRC);
            o.put("crc", Long.toHexString(crc));
            o.put("name", prefs.getString("romName", "rom.sfc"));
        }
        return o;
    }

    // ------------------------------------------------------------------ ROM picking

    void pickRom() {
        Intent i = new Intent(Intent.ACTION_OPEN_DOCUMENT);
        i.addCategory(Intent.CATEGORY_OPENABLE);
        i.setType("*/*");
        try { startActivityForResult(i, PICK_ROM); } catch (Exception e) {
            Intent g = new Intent(Intent.ACTION_GET_CONTENT); g.setType("*/*"); g.addCategory(Intent.CATEGORY_OPENABLE);
            try { startActivityForResult(g, PICK_ROM); } catch (Exception ignored) {}
        }
    }

    // ------------------------------------------------------------------ IMPORT SAVE (0.31)
    // Launcher only. Hold validated bytes until the player confirms replacement.
    volatile byte[] importBytes;

    void pickSave() {
        if (started || starting || quitting) return;
        Intent i = new Intent(Intent.ACTION_OPEN_DOCUMENT);
        i.addCategory(Intent.CATEGORY_OPENABLE);
        i.setType("*/*");
        try { startActivityForResult(i, PICK_SAVE); } catch (Exception e) {
            Intent g = new Intent(Intent.ACTION_GET_CONTENT); g.setType("*/*"); g.addCategory(Intent.CATEGORY_OPENABLE);
            try { startActivityForResult(g, PICK_SAVE); } catch (Exception ignored) {}
        }
    }

    /** Occupied slot mask, zero for empty, -1 if the existing file cannot be read. */
    int ownSaveFiles() {
        try { return SaveManager.occupied(sramFile); }
        catch (java.io.IOException e) { return -1; }
    }

    void readSave(final Uri u) {
        new Thread(new Runnable() { public void run() {
            String msg = null; int files = 0;
            try (InputStream in = getContentResolver().openInputStream(u)) {
                ByteArrayOutputStream bo = new ByteArrayOutputStream();
                byte[] buf = new byte[16384]; int n; long total = 0;
                while ((n = in.read(buf)) > 0) { bo.write(buf, 0, n); total += n; if (total > SaveImport.MAX_READ) break; }
                byte[] all = bo.toByteArray();
                msg = total > SaveImport.MAX_READ ? "NOT A SECRET OF MANA SAVE" : SaveImport.why(all);
                if (msg == null) { importBytes = SaveImport.take(all); files = SaveImport.count(SaveImport.files(all)); }
            } catch (Exception e) { msg = "COULD NOT READ THAT FILE"; }
            final String m = msg; final int f = files, own = ownSaveFiles();
            ui.post(new Runnable() { public void run() {
                if (m != null) { importBytes = null; evalMenu("window.toast&&toast('" + m + "')"); return; }
                if (own < 0) {
                    importBytes = null;
                    evalMenu("window.toast&&toast('CANNOT READ EXISTING SAVE')");
                    return;
                }
                if (own == 0) { String r = importSave(); evalMenu("window.refresh&&refresh();window.toast&&toast('" + r + "')"); return; }
                evalMenu("window.saveAsk&&saveAsk(" + f + "," + SaveImport.count(own) + ")");
            } });
        } }).start();
    }

    /** SaveManager backs up the last occupied battery file before replacement. */
    String importSave() {
        byte[] b = importBytes;
        importBytes = null;
        if (b == null || started || starting || quitting) return "NOTHING TO IMPORT";
        try {
            SaveManager.install(sramFile, b);
            prefs.edit().putLong("sramImportAt", System.currentTimeMillis()).apply();
            int n = SaveImport.count(SaveImport.files(b));
            return "IMPORTED " + n + (n == 1 ? " SAVED GAME" : " SAVED GAMES");
        } catch (Exception e) { return "IMPORT FAILED"; }
    }

    // ------------------------------------------------------------------ EXPORT SAVE FILE (0.51)
    // The user: "Look at PoR for layout: We need a export save option". Portrait of Ruin Dual 0.37's EXPORT: Android's
    // place to write a file (ACTION_CREATE_DOCUMENT), the save in use written there as it is. Here that is the game's 8 KB
    // battery save, which RetroArch's .srm and most emulators' .sav are byte for byte. Launcher only, as IMPORT: a running
    // game holds the battery RAM, and the file is whole only once a game has stopped (QUIT TO TITLE waits for its write).

    /** The name offered: the picked ROM's own with .srm, which RetroArch looks for beside the content. */
    String saveName() {
        String n = prefs.getString("romName", "").replaceAll("\\.[^.]*$", "").trim();
        if (n.isEmpty() || n.equalsIgnoreCase("rom")) n = "Secret of Mana (USA)";
        return n + ".srm";
    }

    void makeSave() {
        if (started || starting || quitting) { evalMenu("window.toast&&toast('THE GAME IS STILL CLOSING')"); return; }
        if (ownSaveFiles() <= 0) { evalMenu("window.toast&&toast('NO SAVED GAMES TO EXPORT')"); return; }
        Intent i = new Intent(Intent.ACTION_CREATE_DOCUMENT);
        i.addCategory(Intent.CATEGORY_OPENABLE);
        i.setType("application/octet-stream");
        i.putExtra(Intent.EXTRA_TITLE, saveName());
        try { startActivityForResult(i, MAKE_SAVE); } catch (Exception e) { evalMenu("window.toast&&toast('NO FILE PICKER HERE')"); }
    }

    /** The save is read on the UI thread (no game running, so the file is whole), then written to the picked place off it. */
    void exportSaveTo(final Uri u) {
        byte[] got = null;
        if (!started && !starting && !quitting) {
            try { got = SaveManager.battery(sramFile); } catch (Exception e) { got = null; }
        }
        if (got == null || SaveImport.files(got) == 0) {
            evalMenu("window.toast&&toast('" + (started || starting || quitting ? "THE GAME IS STILL CLOSING" : "NO SAVED GAMES TO EXPORT") + "')");
            return;
        }
        final byte[] raw = got;
        final int n = SaveImport.count(SaveImport.files(raw));
        new Thread(new Runnable() { public void run() {
            String msg;
            try {
                java.io.OutputStream o;
                try { o = getContentResolver().openOutputStream(u, "wt"); }        // "wt": a file picked again is cut first
                catch (Exception e) { o = getContentResolver().openOutputStream(u, "w"); }
                if (o == null) throw new java.io.IOException("no stream");
                try { o.write(raw); o.flush(); } finally { o.close(); }
                msg = "EXPORTED " + n + (n == 1 ? " SAVED GAME" : " SAVED GAMES");
            } catch (Exception e) { msg = "COULD NOT WRITE THE FILE"; }
            final String m = msg;
            ui.post(new Runnable() { public void run() { evalMenu("window.toast&&toast('" + m + "')"); } });
        } }).start();
    }

    /** A copier header (0x200 bytes) comes off; then it must be Secret of Mana (USA). A wrong file never replaces a good one (Mario 2 Dual). */
    @Override protected void onActivityResult(int req, int res, Intent data) {
        super.onActivityResult(req, res, data);
        if (req == PICK_SAVE && res == RESULT_OK && data != null && data.getData() != null) { readSave(data.getData()); return; }
        if (req == MAKE_SAVE) { if (res == RESULT_OK && data != null && data.getData() != null) exportSaveTo(data.getData()); return; }
        if (req != PICK_ROM || res != RESULT_OK || data == null || data.getData() == null) { evalMenu("window.refresh&&refresh()"); return; }
        final Uri u = data.getData();
        new Thread(new Runnable() { public void run() {
            String msg = null;
            try (InputStream in = getContentResolver().openInputStream(u)) {
                ByteArrayOutputStream bo = new ByteArrayOutputStream();
                byte[] buf = new byte[65536]; int n; long total = 0;
                while ((n = in.read(buf)) > 0) { bo.write(buf, 0, n); total += n; if (total > (4 << 20)) break; }
                byte[] all = bo.toByteArray();
                int off = all.length % 0x8000 == 0x200 ? 0x200 : 0;
                byte[] rom = java.util.Arrays.copyOfRange(all, off, all.length);
                if (rom.length != Sfc.ROM_SIZE) msg = "NOT A SECRET OF MANA ROM";
                else if (crcOf(rom) != Sfc.ROM_CRC) msg = "NOT SECRET OF MANA USA: CRC " + Long.toHexString(crcOf(rom)).toUpperCase();
                else {
                    SaveManager.replace(romFile, rom);
                    String name = "rom.sfc";
                    Cursor c = null;
                    try {
                        c = getContentResolver().query(u, new String[] { OpenableColumns.DISPLAY_NAME }, null, null, null);
                        if (c != null && c.moveToFirst() && c.getString(0) != null) name = c.getString(0);
                    } catch (Exception ignored) {} finally { if (c != null) c.close(); }
                    prefs.edit().putString("romName", name).apply();
                    gfx.load(romFile);
                }
            } catch (Exception e) { msg = "COULD NOT READ THAT FILE"; }
            final String m = msg;
            ui.post(new Runnable() { public void run() {
                if (m != null) evalMenu("window.toast&&toast('" + m + "')");
                pad.invalidate();
                evalLink("window.onRomPicked&&onRomPicked('')");
                evalMenu("window.refresh&&refresh()");
            } });
        } }).start();
    }

    // ------------------------------------------------------------------ bridges

    // ---- the signed end cards (0.52, Portrait of Ruin Dual 0.54 and 0.58's): the Link page keeps them (its localStorage) and
    // hands them over ready to draw (LinkBridge.saveCards); the menus' SIGNED CARDS draws them (Host.cards). One file,
    // files/cards.json, written whole.
    private static final int CARDS_MAX = 8 << 20;
    private final Object cardsLock = new Object();
    private String cardsJson;                       // null until read
    private int cardsCount;

    String cards() {
        synchronized (cardsLock) {
            if (cardsJson == null) {
                File f = new File(getFilesDir(), "cards.json");
                String s = "[]";
                try { if (f.exists()) s = new String(SaveManager.read(f, CARDS_MAX), "UTF-8"); }
                catch (Exception e) { android.util.Log.w("SoMDual", "cards.json unreadable", e); }
                takeCards(s);
            }
            return cardsJson;
        }
    }
    int cardCount() { synchronized (cardsLock) { cards(); return cardsCount; } }

    /** Takes a list of cards; anything else counts as none. */
    private void takeCards(String s) {
        try { cardsCount = new JSONArray(s).length(); cardsJson = s; }
        catch (Exception e) { cardsCount = 0; cardsJson = "[]"; }
    }
    private boolean writeCards() {
        try { SaveManager.replace(new File(getFilesDir(), "cards.json"), cardsJson.getBytes("UTF-8")); return true; }
        catch (Exception e) { android.util.Log.w("SoMDual", "cards.json not written", e); return false; }
    }
    void keepCards(String s) {
        synchronized (cardsLock) {
            if (s == null || s.length() > CARDS_MAX / 2 || s.equals(cards())) return;
            try { new JSONArray(s); } catch (Exception e) { return; }
            takeCards(s);
            writeCards();                           // failed: there until the app closes, and the page hands them over again
        }
        evalMenu("window.refresh&&refresh()");
    }

    /** SIGNED CARDS' DELETE: the card signed at that time out of the list and its file, for good. The page drops its own copy
     *  now, or as it next starts: the times deleted are kept (pref cardsGone, LinkBridge.goneCards). */
    boolean dropCard(long at) {
        synchronized (cardsLock) {
            String was = cards();
            try {
                JSONArray a = new JSONArray(was), left = new JSONArray(), gone = new JSONArray(goneCards());
                for (int i = 0; i < a.length(); i++) if (a.getJSONObject(i).optLong("at") != at) left.put(a.get(i));
                if (left.length() == a.length()) return false;
                takeCards(left.toString());
                if (!writeCards()) { takeCards(was); return false; }
                prefs.edit().putString("cardsGone", gone.put(at).toString()).apply();
            } catch (Exception e) { takeCards(was); return false; }
        }
        evalLink("window.dropCard&&dropCard(" + at + ")");
        return true;
    }
    String goneCards() { return prefs.getString("cardsGone", "[]"); }

    /** Bridge for the launcher / pause menu page (assets/menu). */
    final class Host {
        @JavascriptInterface public String cards() { return MainActivity.this.cards(); }
        /** The card's own time as text: a number through the bridge would be a double. */
        @JavascriptInterface public boolean dropCard(String at) {
            try { return MainActivity.this.dropCard(Long.parseLong(at)); } catch (NumberFormatException e) { return false; }
        }
        @JavascriptInterface public String info() {
            try {
                JSONObject o = new JSONObject();
                o.put("version", version());
                o.put("mode", started ? "pause" : "launcher");
                o.put("rom", romInfo());
                o.put("auto", new File(stateDir, "auto.st").exists());
                int own = Math.max(0, ownSaveFiles());
                o.put("saves", SaveImport.count(own));                    // the battery save's games (IMPORT SAVE, 0.31)
                // SAVE FILE's line (0.51): which of the game's four files hold a game (bit 0 the first). Not the file's time:
                // saveSession writes it at every pause and quit, changed or not
                o.put("saveFiles", own & 0xF);
                o.put("cards", cardCount());                              // the signed end cards (SIGNED CARDS, 0.52)
                if (!lastCrash.isEmpty()) {
                    JSONArray cr = new JSONArray();
                    for (String l : lastCrash) cr.put(l);
                    o.put("crash", cr);
                    o.put("crashFile", new File(Crash.outDir, "last-crash.txt").exists());
                }
                JSONObject s = new JSONObject();
                s.put("wide", prefs.getBoolean("wide", true));
                s.put("wideShape", wideShape());                         // 0.39: the shape WIDESCREEN fits here
                s.put("aspect", prefs.getString("aspect", "square"));
                s.put("integer", prefs.getBoolean("integer", false));
                s.put("touch", prefs.getString("touch", "auto"));
                s.put("padOpacity", prefs.getInt("padOpacity", 70));
                s.put("split", prefs.getString("split", "auto"));
                s.put("swap", prefs.getBoolean("swap", false));
                s.put("gap", prefs.getInt("gap", 0));
                s.put("side", prefs.getBoolean("side", false));
                s.put("useExternal", prefs.getBoolean("useExternal", true));
                s.put("layout", prefs.getString("layout", "second"));
                s.put("skipLauncher", prefs.getBoolean("skipLauncher", false));
                s.put("audio", prefs.getBoolean("audio", true));
                s.put("overclock", prefs.getBoolean("overclock", true));
                s.put("allies", prefs.getBoolean("allies", true));
                s.put("misses", prefs.getBoolean("misses", true));
                s.put("enemyHp", HpBars.mode(prefs.getString("enemyHp", HpBars.HURT)));   // 0.43
                s.put("chargeMeter", prefs.getBoolean("chargeMeter", false));            // 0.56
                s.put("rewind", prefs.getBoolean("rewind", true));
                for (String q : GFX_KEYS) s.put(q, prefs.getBoolean(q, false));          // GRAPHICS (0.59)
                s.put("screen", look());
                s.put("gfxCant", game == null ? "" : game.fxCant);
                for (String q : QOL_KEYS) s.put(q, prefs.getBoolean(q, false));
                s.put("stats", prefs.getBoolean("stats", false));
                s.put("devUnlock", prefs.getBoolean("devUnlock", false));
                s.put("codeHp", prefs.getBoolean("codeHp", false));
                s.put("codeExp", prefs.getString("codeExp", "1"));                  // 0.49
                s.put("codeDrop", prefs.getString("codeDrop", "1"));
                o.put("settings", s);
                o.put("devUsed", devUsed);
                o.put("screens", root.describe());
                o.put("linkShown", linkVisibleSomewhere());
                o.put("slots", slotsJson());
                o.put("ra", raJson());                                   // 0.33
                return o.toString();
            } catch (Exception e) { return "{}"; }
        }
        @JavascriptInterface public String rom(int off, int len) { return romB64(off, len); }
        @JavascriptInterface public void pickRom() { ui.post(new Runnable() { public void run() { MainActivity.this.pickRom(); } }); }
        // IMPORT SAVE (0.31): the picker, then (after the menu's REPLACE YOUR SAVES?) the import or not
        @JavascriptInterface public void pickSave() { ui.post(new Runnable() { public void run() { MainActivity.this.pickSave(); } }); }
        // EXPORT SAVE FILE (0.51): the place to write it, then the battery save written there
        @JavascriptInterface public void exportSave() { ui.post(new Runnable() { public void run() { makeSave(); } }); }
        @JavascriptInterface public void importSave(final boolean yes) {
            ui.post(new Runnable() { public void run() {
                if (!yes) { importBytes = null; return; }
                String r = MainActivity.this.importSave();
                evalMenu("window.refresh&&refresh();window.toast&&toast('" + r + "')");   // 0.51: SAVE FILE's line follows
            } });
        }
        @JavascriptInterface public void start(final boolean cont) { ui.post(new Runnable() { public void run() { startGame(cont); } }); }
        @JavascriptInterface public void resume() { ui.post(new Runnable() { public void run() { if (started) closeMenu(); } }); }
        @JavascriptInterface public void reset() {
            if (!emu.call(new Runnable() { public void run() { Native.reset(); } }, 1000)) return;
            ui.post(new Runnable() { public void run() { closeMenu(); } });
        }
        @JavascriptInterface public boolean save(final int slot) { return saveToSlot(slot); }
        @JavascriptInterface public boolean load(final int slot) { return loadFromSlot(slot); }
        @JavascriptInterface public String thumb(int slot) { return slotThumb(slot); }
        @JavascriptInterface public void quit() { ui.post(new Runnable() { public void run() { quitToLauncher(); } }); }
        @JavascriptInterface public void exit() { ui.post(new Runnable() { public void run() { finish(); } }); }
        @JavascriptInterface public void set(final String k, final String v) {
            ui.post(new Runnable() { public void run() {
                SharedPreferences.Editor ed = prefs.edit();
                if (v.equals("true") || v.equals("false")) ed.putBoolean(k, v.equals("true"));
                else if (k.equals("padOpacity") || k.equals("gap")) ed.putInt(k, Integer.parseInt(v));
                else ed.putString(k, v);
                ed.apply();
                if (k.equals("wide") || k.equals("overclock") || k.equals("aspect") || k.equals("allies") || k.equals("misses")
                        || k.equals("rewind") || k.startsWith("qol")) applyCoreOptions();
                if (k.equals("touch")) usingPad = false;
                if (k.equals("useExternal") || k.equals("layout") || k.equals("split")) updatePresentation();
                else if (k.equals("swap")) placePanes();
                if (k.equals("layout")) setPanel(false, false);
                applySettings();
            } });
        }
        @JavascriptInterface public String binds() { return binds.describe(); }
        // SETTINGS > RETROACHIEVEMENTS (0.33): on or off, the app's own login box (the password never comes to the page),
        // log out; the ACHIEVEMENTS page's list (Ra.achievementsJson), or "null"
        @JavascriptInterface public void raOn(final boolean on) { ui.post(new Runnable() { public void run() { ra.setOn(on); } }); }
        @JavascriptInterface public void raLogin() { ui.post(new Runnable() { public void run() { showRaLogin(); } }); }
        @JavascriptInterface public void raLogout() { ui.post(new Runnable() { public void run() { ra.logout(); } }); }
        @JavascriptInterface public String raList() { return ra == null ? "null" : ra.achievementsJson(); }
        @JavascriptInterface public void crashSeen() { ui.post(new Runnable() { public void run() { lastCrash.clear(); } }); }
        @JavascriptInterface public String dev(String what) { return prefs.getBoolean("devUnlock", false) ? devAction(what) : "LOCKED"; }
        @JavascriptInterface public void rebind(int idx) { rebindTarget = idx; }
        @JavascriptInterface public void cancelRebind() { rebindTarget = -1; }
        /** CONTROLLER BUTTONS' 4 s with no press (0.45; the user: "if no option is selected after 4 seconds, it nulls. That
         *  way if someone doesn't want a hotkey or combo it can be blank"): the row waiting is left with no key, unless a
         *  key came first (the UI thread's order decides). The menu hears onRebind(idx, -3). */
        @JavascriptInterface public void clearBind(final int idx) {
            ui.post(new Runnable() { public void run() {
                if (rebindTarget != idx) return;
                rebindTarget = -1;
                binds.clear(idx);
                prefs.edit().putString("keyBinds", binds.save()).apply();
                evalMenu("window.onRebind&&onRebind(" + idx + ",-3)");
            } });
        }
        @JavascriptInterface public void resetBinds() {
            binds.load("");
            prefs.edit().remove("keyBinds").apply();
        }
        @JavascriptInterface public void showLink(final boolean on) {
            ui.post(new Runnable() { public void run() {
                if (singleScreen()) {
                    if (on) closeMenu();
                    setPanel(on, true);
                    return;
                }
                linkOverlay = on;
                root.requestLayout();
                if (on) closeMenu();
            } });
        }
    }

    /** window.Native for the Link page (assets/link, Secret of Mana Link's page): the Link app's bridge, answered from the core.
     *  read() comes from WRAM directly in RetroArch.read()'s format; status() says PLAYING while a game runs; send() takes FAST_FORWARD.
     *  dual() tells the page it is in the Dual (app.js: no start screen, the Dual's words). */
    final class LinkBridge {
        @JavascriptInterface public String version() { return MainActivity.version(); }
        @JavascriptInterface public boolean dual() { return true; }
        @JavascriptInterface public void beat(String stage) { beatStage = stage == null ? "" : stage; beatAt = System.currentTimeMillis(); }
        @JavascriptInterface public String lastHang() { return ""; }
        // read, io and vram wait for the frame being run (the emulation thread holds CORE only while it runs frames), so the
        // page sees memory as a whole frame left it: a read in the middle of one once caught the game between its two
        // layers' cameras ($00:DC2F and $00:DCB5), and MAP dropped the sword room's water layer (0.11; the PC's test server
        // always read between frames)
        @JavascriptInterface public String read(String csv) { if (!started || csv == null) return ""; synchronized (CORE) { return started ? Native.read(csv) : ""; } }
        @JavascriptInterface public void setPace(int hotMs, int fullMs) {}
        @JavascriptInterface public void setHot(String csv) {}
        @JavascriptInterface public void setCold(String csv) {}
        @JavascriptInterface public String status() {
            String state = !started ? "" : menuOpen ? "PAUSED" : "PLAYING";
            return "{\"linked\":true,\"state\":\"" + state + "\",\"system\":\"bsnes-hd\",\"game\":\"Secret of Mana (USA)\",\"crc\":\""
                + (romOk() ? "d0176b24" : "") + "\",\"version\":\"" + VERSION + "\",\"memErr\":\"\",\"mode\":\"dual\",\"sent\":0,\"got\":0,"
                + "\"rounds\":" + (emu != null ? emu.frame : 0) + ",\"reads\":0,\"age\":0}";
        }
        @JavascriptInterface public void send(String cmd) { if ("FAST_FORWARD".equals(cmd)) ffOn = !ffOn; }
        @JavascriptInterface public String rom(int off, int len) { return romB64(off, len); }
        @JavascriptInterface public String romInfo() {
            if (gfx.rom == null) return "";
            String name = prefs.getString("romName", "rom.sfc").replace("\"", "'").replace("\\", "/");
            return "{\"name\":\"" + name + "\",\"crc\":\"" + Long.toHexString(gfx.crc) + "\",\"ok\":" + romOk() + "}";
        }
        @JavascriptInterface public void pickRom() { ui.post(new Runnable() { public void run() { MainActivity.this.pickRom(); } }); }
        // the Dual's own
        @JavascriptInterface public boolean ff(int mode) {
            if (mode == 0) ffOn = false; else if (mode == 1) ffOn = true; else if (mode == 2) ffOn = !ffOn;
            return ffOn;
        }
        @JavascriptInterface public boolean panelOn() { return singleScreen(); }
        @JavascriptInterface public void panel(final boolean open) { ui.post(new Runnable() { public void run() { setPanel(open, true); } }); }
        // the signed end card small (0.48): the page asks once it's SAVEd on one screen, and again to put it back
        @JavascriptInterface public void panelCompact(final boolean on) { ui.post(new Runnable() { public void run() { setPanelCompact(on); } }); }
        // TAP TO SIGN (0.52): the card's field the whole of the screen the page is on
        @JavascriptInterface public void panelFull(final boolean on) { ui.post(new Runnable() { public void run() { setPanelFull(on); } }); }
        // the signed cards for the menus (0.52): the page gives them ready to draw; what it was not there to hear deleted
        @JavascriptInterface public void saveCards(String json) { keepCards(json); }
        @JavascriptInterface public String signedCards() { return cards(); }
        @JavascriptInterface public String goneCards() { return MainActivity.this.goneCards(); }
        @JavascriptInterface public boolean devUsed() { return devUsed; }
        // SAVE STATES on the Link page (the Dual Playbook's cartridge calls): the same four files as the pause menu's
        @JavascriptInterface public String slots() { return slotsJson().toString(); }
        @JavascriptInterface public boolean playing() { return started; }
        // how many states have been loaded (0.20): the page's FOUND takes the bag in play again after each
        @JavascriptInterface public int loads() { return stateLoads; }
        // SHOW MISSES (0.21): the hits that did nothing in the last 3 s, "seq,k,kind,frames ago" each, newest first, for
        // the fight card's MISS (native/somfix.inc); "" with SHOW MISSES off
        @JavascriptInterface public String misses() {
            if (!started) return "";
            int[] b = new int[64]; int n;
            synchronized (CORE) { if (!started) return ""; n = Native.misses(b, 180); }
            StringBuilder s = new StringBuilder();
            for (int i = 0; i < n; i++) s.append(i > 0 ? ";" : "").append(b[i * 4]).append(',').append(b[i * 4 + 1]).append(',').append(b[i * 4 + 2]).append(',').append(b[i * 4 + 3]);
            return s.toString();
        }
        // ENEMY HP (0.43): "hurt", "always", "link" or "off". The page draws its fight card only with "link": with the bars
        // over the game the user wanted the Link screen's hidden, and "off" shows them nowhere
        @JavascriptInterface public String enemyHp() { return HpBars.mode(prefs.getString("enemyHp", HpBars.HURT)); }
        // SCREEN LOOK (0.59): the Link page wears what the game does ("off" where the effects can't run)
        @JavascriptInterface public String screen() { return game.fxCant.isEmpty() ? look() : "off"; }
        // The AI grid (0.21; the user: "Have it so you can tap and change the ai grid right there"): a tapped cell on the
        // PARTY card, made by the core as the game's ACT. screen makes it, at the next frame end in the player's hands
        @JavascriptInterface public boolean aiSet(int k, int cell) {
            if (!started) return false;
            synchronized (CORE) { return started && Native.aiSet(k, cell) == 1; }
        }
        // TAP TO CAST (0.35; the user: "see if we can add tap to cast magic in the link part of DUAL", then "Build it into
        // the Dual"): a tap on a spell's target, made by the core as player 1's presses through the game's own ring
        // (native/somfix.inc). False (the page says CAN'T CAST) with no game, the pause menu up or what the core refuses.
        @JavascriptInterface public boolean castSpell(int k, int flag, int place, int rec) {
            if (!started || menuOpen) return false;
            synchronized (CORE) { return started && !menuOpen && Native.castSpell(k, flag, place, rec) == 1; }
        }
        // The last cast taken: "busy" while its presses are made, then "made" (the target chosen) or "failed" (given up,
        // the ring closed); "" before any
        @JavascriptInterface public String castState() {
            if (!started) return "";
            int s;
            synchronized (CORE) { s = started ? Native.castState() : 0; }
            return s == 1 ? "busy" : s == 2 ? "made" : s == 3 ? "failed" : "";
        }
        @JavascriptInterface public boolean saveSlot(int slot) { return saveToSlot(slot); }
        @JavascriptInterface public boolean loadSlot(int slot) { return loadFromSlot(slot); }
        @JavascriptInterface public String thumb(int slot) { return slotThumb(slot); }
        // The map tab: the screens and colour maths of a line of the field (TM TS CGWSEL CGADSUB fixed mode), so the page
        // composes the layers as the PPU does (a mist laid over a forest, a room's surround)
        @JavascriptInterface public String io(int y) { if (!started) return ""; synchronized (CORE) { return started ? Native.lineIo(y) : ""; } }
        // The quiet screen: the title logo cut from the player's own title screen (Emu.titleLogo), as a data URL, or ""
        @JavascriptInterface public String logo() {
            java.io.File f = new java.io.File(getFilesDir(), "logo.png");
            if (!logoDone || !f.exists()) return "";
            try {
                byte[] b = new byte[(int) f.length()];
                try (java.io.FileInputStream in = new java.io.FileInputStream(f)) { int o = 0, k; while (o < b.length && (k = in.read(b, o, b.length - o)) > 0) o += k; }
                return "data:image/png;base64," + Base64.encodeToString(b, Base64.NO_WRAP);
            } catch (Exception e) { return ""; }
        }
        // The map tab: the game's video memory as it is now, for its tiles (base64; nothing kept)
        @JavascriptInterface public String vram(int off, int len) {
            if (!started || off < 0 || len <= 0 || off + len > 0x10000) return "";
            byte[] b = new byte[len];
            synchronized (CORE) { if (!started || Native.vram(off, b) != len) return ""; }
            return Base64.encodeToString(b, Base64.NO_WRAP);
        }
    }

    // ------------------------------------------------------------------ emulation thread

    final class Emu extends Thread {
        private final Object pauseLock = new Object();
        private volatile boolean paused = true, quit;
        private final ConcurrentLinkedQueue<Runnable> jobs = new ConcurrentLinkedQueue<Runnable>();
        private int fw, fh;
        private final ByteBuffer px = ByteBuffer.allocateDirect(Native.MAX_PIC_BYTES).order(ByteOrder.nativeOrder());
        private final short[] samples = new short[16384];
        private AudioOut audio;
        final VSync vsync = new VSync();
        volatile String stats = "";
        private volatile boolean comboHeld;
        private boolean rewinding, rwFast;          // REWIND held now; the states taken every third frame (fast)
        private String rwMsg = "";
        private long rwMsgAt;
        volatile long frame;

        Emu() { super("emu"); }

        void setPaused(boolean p) {
            paused = p;
            if (p) vsync.stop(); else vsync.start();
            final AudioOut a = audio;
            if (a != null) { if (p) a.pause(); else { a.resync(); a.play(); } }
            synchronized (pauseLock) { pauseLock.notifyAll(); }
        }

        void quit() { quit = true; setPaused(true); }

        /** A zero timeout posts work. Blocking callers time out only while queued. */
        boolean call(Runnable task, long timeoutMs) {
            if (quit) return false;
            if (Thread.currentThread() == this && timeoutMs > 0) { task.run(); return true; }
            EmuJob job = new EmuJob(task);
            jobs.add(job);
            synchronized (pauseLock) { pauseLock.notifyAll(); }
            if (timeoutMs <= 0 || job.await(timeoutMs)) return true;
            jobs.remove(job);
            android.util.Log.w("SoMDual", "Emulation command timed out");
            return false;
        }

        void newSession() {
            frame = 0; fw = fh = 0; packN = 0;
            double rate = Native.rate();
            if (audio != null) { audio.release(); audio = null; }
            audio = new AudioOut((int) Math.round(rate > 0 ? rate : 48000));
            if (!paused) audio.play();
        }

        /** The picture just run, for a save slot's thumbnail. On the emulation thread. */
        Bitmap lastFrame() {
            if (fw == 0) return null;
            Bitmap b = Bitmap.createBitmap(fw, fh, Bitmap.Config.RGB_565);
            px.clear(); px.limit(fw * fh * 2); b.copyPixelsFromBuffer(px); px.clear();
            return b;
        }

        /*
         * Pacing: one emulated frame per display refresh (or per N refreshes on 120/144 Hz screens) when the display is within 2% of
         * the SNES rate, so every frame is shown exactly once. Otherwise (e.g. 90 Hz) an accumulator decides how many frames to run on
         * each refresh. Audio is resampled to follow (AudioOut). Without vsync ticks (window hidden) it falls back to a timer.
         */
        @Override public void run() {
            // Above ordinary threads, as a display's should be (the core's line-drawing workers are set alike in somcore.cpp)
            try { android.os.Process.setThreadPriority(android.os.Process.THREAD_PRIORITY_DISPLAY); } catch (Exception ignored) {}
            long seen = 0, next = System.nanoTime(), statT = System.nanoTime(), runNs = 0;
            int runN = 0;
            double acc = 0;
            int statFrames = 0, vsyncsSinceRun = 0;
            while (!quit || !jobs.isEmpty()) {
                Runnable j;
                while ((j = jobs.poll()) != null) synchronized (CORE) { j.run(); }
                if (paused || !started) {
                    synchronized (pauseLock) {
                        if ((paused || !started) && jobs.isEmpty() && !quit) {
                            try { pauseLock.wait(200); } catch (InterruptedException ignored) {}
                        }
                    }
                    seen = vsync.count(); next = System.nanoTime(); acc = 0;
                    continue;
                }
                double coreFps = Native.fps(); if (coreFps <= 0) coreFps = 60.0988;
                double hz = vsync.hz();
                int runs;
                double effFps;
                long v = vsync.waitAfter(seen, 50);
                if (v < 0) {                                    // no vsync: timer pacing
                    next += (long) (1e9 / coreFps);
                    long wait = next - System.nanoTime();
                    if (wait > 0) { try { Thread.sleep(wait / 1000000, (int) (wait % 1000000)); } catch (InterruptedException ignored) {} }
                    else if (wait < -100000000) next = System.nanoTime();
                    runs = 1; effFps = coreFps;
                } else {
                    long ticks = Math.min(v - seen, 4);
                    seen = v;
                    next = System.nanoTime();
                    int m = (int) Math.round(hz / coreFps);
                    if (m >= 1 && Math.abs(hz / m - coreFps) / coreFps < 0.02) {
                        vsyncsSinceRun += ticks;
                        runs = vsyncsSinceRun / m;              // normally 1; 2 after a missed refresh
                        vsyncsSinceRun -= runs * m;
                        effFps = hz / m;
                    } else {
                        acc += ticks * coreFps / hz;
                        runs = (int) acc; acc -= runs;
                        effFps = coreFps;
                    }
                    if (runs > 2) runs = 2;
                }
                if (runs == 0) continue;
                boolean rew = rewindHeld && prefs.getBoolean("rewind", true);
                boolean fast = !rew && ffOn;
                if (fast) runs *= 3;
                boolean audioOn = prefs.getBoolean("audio", true);
                int r = 0;
                synchronized (CORE) {
                if (!started || paused) continue;
                // REWIND (0.23): while fast, a state every third frame, so a refresh's three frames take one
                if (fast != rwFast) { rwFast = fast; Native.setOption("dual_rewind_every", fast ? "3" : "1"); }
                if (rew != rewinding) { rewinding = rew; stateLoads++; rwMsg = ""; }   // the page takes it as a load, start and end
                for (int i = 0; i < runs; i++) {
                    if (rew) {                                  // a step back (somrewind.inc), drawn by a frame with no buttons
                        int s = Native.rewindStep();
                        if (s < 0) break;                       // nothing kept yet (just loaded)
                        long t0 = System.nanoTime();
                        Native.setPads(0, 0, 0);
                        int rr = Native.runFrame(0, px);
                        runNs += System.nanoTime() - t0; runN++;
                        if (rr != 0) r = rr;
                        frame++;
                        Native.audio(samples);                  // no sound going back
                        String m = s == 0 ? "NO FURTHER BACK" : "REWIND";
                        if (!m.equals(rwMsg) || frame - rwMsgAt >= 60) { rwMsg = m; rwMsgAt = frame; game.showOsd(m); }
                        continue;
                    }
                    int held = controls.held(0) | pad.bits;
                    // SELECT+START opens the pause menu (the game has no use for the pair)
                    if ((held & (Sfc.SELECT | Sfc.START)) == (Sfc.SELECT | Sfc.START)) {
                        if (!comboHeld) { comboHeld = true; ui.post(new Runnable() { public void run() { if (!menuOpen) stepBack(); } }); }
                        held &= ~(Sfc.SELECT | Sfc.START);
                    } else if ((held & (Sfc.SELECT | Sfc.START)) == 0) comboHeld = false;
                    if (comboHeld) held &= ~(Sfc.SELECT | Sfc.START);
                    long t0 = System.nanoTime();
                    Native.setPads(controls.held(1), controls.held(2), 0);
                    int rr = Native.runFrame(held, px);
                    runNs += System.nanoTime() - t0; runN++;
                    if (codeHp) applyCodes();
                    if (rr != 0) r = rr;
                    frame++;
                    int n = Native.audio(samples);
                    if (!fast && audioOn && audio != null) audio.write(samples, n, coreFps / effFps);
                    if (frame % 600 == 0) saveSram(false);
                }
                if (r != 0) { overlay(); packN = gfxPacks ? Native.gfx(gfxPack) : 0; }
                }
                if (r != 0) publish(r >> 16, r & 0xFFFF);
                if (frame % 30 == 0 && !logoDone) titleLogo();
                statFrames += runs;
                long now = System.nanoTime();
                if (now - statT >= 1000000000L) {
                    // EMU: the core's own time a frame (16.6 is the most that keeps 60)
                    stats = String.format("%.1f FPS  %.0f HZ  AUD %d%%  EMU %.1f MS", statFrames * 1e9 / (now - statT), hz,
                            audio != null ? (int) (audio.fill * 100) : 0, runN > 0 ? runNs / 1e6 / runN : 0.0);
                    float gm = game.effectsMs();                // GFX (0.59): GRAPHICS' own time a picture, on its own thread
                    if (gm >= 0) stats += String.format("  GFX %.1f MS", gm);
                    statFrames = 0; statT = now; runNs = 0; runN = 0;
                    if (game.showStats) game.postInvalidate();
                }
            }
            if (audio != null) audio.release();
            vsync.stop();
        }

        private void publish(int w, int h) {
            fw = w; fh = h;
            game.post(px, w, h, over, gfxPack, packN);
        }
        // GRAPHICS (0.59): the last picture's packet for the effects (Native.gfx), taken with the core held
        private final ByteBuffer gfxPack = ByteBuffer.allocateDirect(Gfx.PACK_BYTES).order(ByteOrder.nativeOrder());
        private int packN;
        /** The last picture once more, a setting or the view's size having changed while no new one comes. Emulation thread. */
        void again() {
            if (fw == 0 || !started || !paused) return;
            if (gfxPacks && packN == 0) {                       // an effect switched on in the pause menu: one frame, no buttons, to know what each pixel is
                Native.setPads(0, 0, 0);
                int r = Native.runFrame(0, px);
                Native.audio(samples); frame++;
                if (r != 0) { fw = r >> 16; fh = r & 0xFFFF; overlay(); packN = Native.gfx(gfxPack); }
            }
            game.post(px, fw, fh, over, gfxPack, gfxPacks ? packN : 0);
        }

        /* What GameView draws over the picture, read with the core held after the frames of a picture, and handed over
         * with it (FrameQueue.Over, 0.43): the widescreen's bands and its sprite shift at a map's edge, ENEMY HP's
         * monsters (native/somfix.inc hpFrame), and SHOW MISSES (0.21): the misses still showing, each where its monster
         * stands now. A monster gone from its slot (killed, or the slot reused) leaves its MISS where it last stood. */
        private final FrameQueue.Over over = new FrameQueue.Over();
        private final int[] missBuf = new int[64];
        private final int[] missSeqAt = new int[16];
        private final float[] missPx = new float[16], missPy = new float[16];
        private void overlay() {
            over.wide = Native.wide();
            over.shift = Native.spriteShift();
            over.hpN = Native.hpBars(over.hp);
            over.chN = game.chargeOn ? Native.charge(over.ch) : 0;               // CHARGE METER (0.56)
            int n = Native.misses(missBuf, GameView.MISS_LIFE), m = 0;
            for (int i = 0; i < n && m < FrameQueue.Over.MISS_MAX; i++) {
                int seq = missBuf[i * 4], k = missBuf[i * 4 + 1], sp = missBuf[i * 4 + 2], b = Sfc.CHAR + k * Sfc.CHAR_STEP;
                int slot = seq & 15;
                if (Native.peek(b + 0x180) == sp && Sfc.u16(b + Sfc.HP) > 0) {
                    missPx[slot] = (short) Sfc.u16(b + 0x20);
                    missPy[slot] = (short) Sfc.u16(b + 0x22);
                    missSeqAt[slot] = seq;
                } else if (missSeqAt[slot] != seq) continue;              // never placed: nothing to show it by
                over.missX[m] = missPx[slot]; over.missY[m] = missPy[slot]; over.missAge[m] = missBuf[i * 4 + 3]; over.missK[m] = k; m++;
            }
            over.missN = m;
            over.loads = stateLoads;
            over.set = true;
        }

        /* The game's own title logo, for the Link page's quiet screen (the user, 0.5: "Was there no logo in the files for the
         * dimmed portion?"). Cut from the player's own title screen once, kept in the app's files, never shipped: while the
         * title program runs ($CFB8 holds 0x030CAD03, map 0), the gold pixels of the frame's top half are boxed; when the
         * box is the logo's size and the same three checks running (the title, not the attract loop's scenes, which move),
         * the box is cut out, its black made clear, the doubled columns halved.
         * 0.13: no longer also wants the map ($DC) 0. The tests power on with WRAM zeroed, where it is; the app powers on
         * with it random (bsnes_entropy Low), and the title's first showing leaves it as it was, so the logo was only cut
         * after a whole attract loop (about 67 s at the title; the user: "logo doesn't seem to be popping up on dim"). In
         * play $CFB8 holds the orbs found (0-8 each), never the signature. The box is at most 50 high (the logo is 43; the
         * title with its menu under it is 53). */
        private int[] logoBox; private int logoSame;
        void titleLogo() {
            if (fw == 0 || fh == 0) return;
            int sig = Native.peek(0xCFB8) | Native.peek(0xCFB9) << 8 | Native.peek(0xCFBA) << 16 | Native.peek(0xCFBB) << 24;
            if (sig != 0x030CAD03) { logoSame = 0; logoBox = null; return; }
            int w = fw, h = fh, x0 = w, y0 = h, x1 = -1, y1 = -1, n = 0;
            for (int y = 0; y < h / 2; y++) for (int x = 0; x < w; x++) {
                int v = (px.get((y * w + x) * 2) & 0xFF) | (px.get((y * w + x) * 2 + 1) & 0xFF) << 8;
                int rr = (v >> 11) << 3, gg = ((v >> 5) & 63) << 2, bb = (v & 31) << 3;
                if (rr > 150 && gg > 90 && bb < 140 && rr > bb + 60) { n++; if (x < x0) x0 = x; if (x > x1) x1 = x; if (y < y0) y0 = y; if (y > y1) y1 = y; }
            }
            int bw = x1 - x0 + 1, bh = y1 - y0 + 1, dbl = w >= 512 ? 2 : 1;
            boolean shaped = n > 400 && bw / dbl >= 90 && bw / dbl <= 200 && bh >= 24 && bh <= 50 && y0 >= 16;
            int[] box = { x0, y0, x1, y1 };
            if (!shaped) { logoSame = 0; logoBox = null; return; }
            logoSame = logoBox != null && java.util.Arrays.equals(box, logoBox) ? logoSame + 1 : 0;
            logoBox = box;
            if (logoSame < 2) return;
            int cx0 = Math.max(0, x0 - 2 * dbl), cy0 = Math.max(0, y0 - 2), cx1 = Math.min(w - 1, x1 + 2 * dbl), cy1 = Math.min(h - 1, y1 + 2);
            int ow = (cx1 - cx0) / dbl + 1, oh = cy1 - cy0 + 1;
            int[] out = new int[ow * oh];
            for (int y = 0; y < oh; y++) for (int x = 0; x < ow; x++) {
                int sx = cx0 + x * dbl, sy = cy0 + y, i = (sy * w + sx) * 2;
                int v = (px.get(i) & 0xFF) | (px.get(i + 1) & 0xFF) << 8;
                int rr = (v >> 11) << 3, gg = ((v >> 5) & 63) << 2, bb = (v & 31) << 3;
                out[y * ow + x] = rr < 24 && gg < 24 && bb < 24 ? 0 : 0xFF000000 | (rr | rr >> 5) << 16 | (gg | gg >> 6) << 8 | (bb | bb >> 5);
            }
            try (java.io.FileOutputStream o = new java.io.FileOutputStream(new java.io.File(getFilesDir(), "logo.png"))) {
                Bitmap.createBitmap(out, ow, oh, Bitmap.Config.ARGB_8888).compress(Bitmap.CompressFormat.PNG, 100, o);
                logoDone = true;
            } catch (Exception e) { logoDone = true; }            // can't write it: don't try every half second
        }
    }

    // ------------------------------------------------------------------ key bindings

    /** keycode -> button index (Sfc.BUTTON_NAMES). Setting a key that's already used swaps the two. Since 0.23 also the
     *  combos: the COMBO KEY, and keycode -> combo (Sfc.C_*) for a key pressed while it is held. */
    static final class Binds {
        final android.util.SparseIntArray map = new android.util.SparseIntArray();
        int hotkey;
        final android.util.SparseIntArray combo = new android.util.SparseIntArray();

        /** By position: the pad's bottom face button is the SNES's B, right A, left Y, top X. */
        void defaults() {
            map.clear();
            map.put(KeyEvent.KEYCODE_DPAD_UP, 0); map.put(KeyEvent.KEYCODE_DPAD_DOWN, 1);
            map.put(KeyEvent.KEYCODE_DPAD_LEFT, 2); map.put(KeyEvent.KEYCODE_DPAD_RIGHT, 3);
            map.put(KeyEvent.KEYCODE_BUTTON_A, 4); map.put(KeyEvent.KEYCODE_BUTTON_B, 5);
            map.put(KeyEvent.KEYCODE_BUTTON_X, 6); map.put(KeyEvent.KEYCODE_BUTTON_Y, 7);
            map.put(KeyEvent.KEYCODE_BUTTON_L1, 8); map.put(KeyEvent.KEYCODE_BUTTON_R1, 9);
            map.put(KeyEvent.KEYCODE_BUTTON_SELECT, 10); map.put(KeyEvent.KEYCODE_BUTTON_START, 11);
            map.put(KeyEvent.KEYCODE_BUTTON_MODE, Sfc.MENU); map.put(KeyEvent.KEYCODE_BUTTON_THUMBR, Sfc.FAST);
            map.put(KeyEvent.KEYCODE_BUTTON_L2, Sfc.SAVE); map.put(KeyEvent.KEYCODE_BUTTON_R2, Sfc.LOAD);
            map.put(KeyEvent.KEYCODE_BUTTON_THUMBL, Sfc.PANEL);
            map.put(KeyEvent.KEYCODE_Z, 4); map.put(KeyEvent.KEYCODE_X, 5); map.put(KeyEvent.KEYCODE_A, 6); map.put(KeyEvent.KEYCODE_S, 7);
            map.put(KeyEvent.KEYCODE_Q, 8); map.put(KeyEvent.KEYCODE_W, 9);
            map.put(KeyEvent.KEYCODE_SHIFT_RIGHT, 10); map.put(KeyEvent.KEYCODE_ENTER, 11);
            map.put(KeyEvent.KEYCODE_ESCAPE, Sfc.MENU); map.put(KeyEvent.KEYCODE_TAB, Sfc.FAST);
            map.put(KeyEvent.KEYCODE_F5, Sfc.SAVE); map.put(KeyEvent.KEYCODE_F7, Sfc.LOAD);
            comboDefaults();
        }

        /** The user's (0.23): L3 and L1 save slot 1, L3 and L2 load it, L3 and X rewind, L3 and R1 fast forward. X is the
         *  top face button, the SNES's X by position as above. */
        void comboDefaults() {
            hotkey = KeyEvent.KEYCODE_BUTTON_THUMBL;
            combo.clear();
            combo.put(KeyEvent.KEYCODE_BUTTON_L1, Sfc.C_SAVE1); combo.put(KeyEvent.KEYCODE_BUTTON_L2, Sfc.C_LOAD1);
            combo.put(KeyEvent.KEYCODE_BUTTON_Y, Sfc.C_REWIND); combo.put(KeyEvent.KEYCODE_BUTTON_R1, Sfc.C_FAST);
        }

        void load(String json) {
            defaults();
            if (json == null || json.isEmpty()) return;
            try {
                JSONObject o = new JSONObject(json);
                map.clear();
                Iterator<String> it = o.keys();
                while (it.hasNext()) {
                    String k = it.next();
                    if (k.equals("hotkey") || k.equals("combo")) continue;
                    map.put(Integer.parseInt(k), o.getInt(k));
                }
                if (o.has("hotkey") && o.has("combo")) {        // saved before 0.23: neither, so the defaults stay
                    hotkey = o.getInt("hotkey");
                    combo.clear();
                    JSONObject c = o.getJSONObject("combo");
                    Iterator<String> ci = c.keys();
                    while (ci.hasNext()) { String k = ci.next(); combo.put(Integer.parseInt(k), c.getInt(k)); }
                }
            } catch (Exception e) { defaults(); }
        }

        String save() {
            try {
                JSONObject o = new JSONObject();
                for (int i = 0; i < map.size(); i++) o.put(String.valueOf(map.keyAt(i)), map.valueAt(i));
                JSONObject c = new JSONObject();
                for (int i = 0; i < combo.size(); i++) c.put(String.valueOf(combo.keyAt(i)), combo.valueAt(i));
                o.put("hotkey", hotkey);
                o.put("combo", c);
                return o.toString();
            } catch (Exception e) { return ""; }
        }

        int button(int code) { return map.get(code, -1); }

        /** The combo a key makes while the COMBO KEY is held, or -1. */
        int comboOf(int code) { return code == hotkey ? -1 : combo.get(code, -1); }

        void assign(int code, int idx) {
            if (idx == Sfc.COMBO_KEY) { hotkey = code; combo.delete(code); return; }
            if (idx >= Sfc.COMBO_FIRST) {
                if (code == hotkey) return;                     // a combo is two keys
                int c = idx - Sfc.COMBO_FIRST, was = combo.get(code, -1);
                if (was == c) return;
                List<Integer> old = new ArrayList<Integer>();
                for (int i = 0; i < combo.size(); i++) if (combo.valueAt(i) == c) old.add(combo.keyAt(i));
                if (was >= 0 && !old.isEmpty()) combo.put(old.get(0), was);           // swap
                else for (int k : old) if (isPadKey(k) == isPadKey(code)) combo.delete(k);
                combo.put(code, c);
                return;
            }
            int prev = map.get(code, -1);
            if (prev == idx) return;
            List<Integer> old = new ArrayList<Integer>();
            for (int i = 0; i < map.size(); i++) if (map.valueAt(i) == idx) old.add(map.keyAt(i));
            if (prev >= 0 && !old.isEmpty()) {
                map.put(old.get(0), prev);          // swap
            } else {
                for (int k : old) if (isPadKey(k) == isPadKey(code)) map.delete(k);
            }
            map.put(code, idx);
        }

        /** No key for a row (0.45, CONTROLLER BUTTONS' 4 s with no press): a button's every key, the COMBO KEY (the combos
         *  then do nothing: hotkey -1, saved so), or a combo's every key. */
        void clear(int idx) {
            if (idx == Sfc.COMBO_KEY) { hotkey = -1; return; }
            android.util.SparseIntArray m = idx >= Sfc.COMBO_FIRST ? combo : map;
            int v = idx >= Sfc.COMBO_FIRST ? idx - Sfc.COMBO_FIRST : idx;
            for (int i = m.size() - 1; i >= 0; i--) if (m.valueAt(i) == v) m.removeAt(i);
        }

        static boolean isPadKey(int k) { return KeyEvent.isGamepadButton(k) || (k >= KeyEvent.KEYCODE_DPAD_UP && k <= KeyEvent.KEYCODE_DPAD_CENTER); }

        /** A key's name in the menu. Since 0.23 the pad's face buttons by position, as the SNES's (Android's A, the bottom
         *  one, is B; its Y, the top one, is X), as a Nintendo-style pad prints them; the sticks' clicks L3 and R3. Since
         *  0.45 a few keyboard names shorter (ESC, R SHIFT) and the d-pad's D-PAD UP. */
        static String keyName(int k) {
            switch (k) {
                case KeyEvent.KEYCODE_BUTTON_A: return "B";
                case KeyEvent.KEYCODE_BUTTON_B: return "A";
                case KeyEvent.KEYCODE_BUTTON_X: return "Y";
                case KeyEvent.KEYCODE_BUTTON_Y: return "X";
                case KeyEvent.KEYCODE_BUTTON_THUMBL: return "L3";
                case KeyEvent.KEYCODE_BUTTON_THUMBR: return "R3";
                case KeyEvent.KEYCODE_ESCAPE: return "ESC";
                case KeyEvent.KEYCODE_SHIFT_RIGHT: return "R SHIFT";
                case KeyEvent.KEYCODE_SHIFT_LEFT: return "L SHIFT";
                case KeyEvent.KEYCODE_CTRL_RIGHT: return "R CTRL";
                case KeyEvent.KEYCODE_CTRL_LEFT: return "L CTRL";
                default: return KeyEvent.keyCodeToString(k).replace("KEYCODE_", "").replace("BUTTON_", "").replace("DPAD_", "D-PAD_").replace("_", " ");
            }
        }

        /** The menu's CONTROLLER BUTTONS: each button's keys, then (0.23) the COMBO KEY under a COMBOS heading and each
         *  combo as "L3 & L1". The rows' order is the index rebind() takes. Since 0.45 a row's controller keys come first
         *  and "pad" says how many there are: the rest are a keyboard's, which the menu shows grey (until 0.44 they came in
         *  key code order, so the keyboard's letters came first: "Z B" for B, "A Y" for Y). A COMBO KEY cleared has no key,
         *  and the combos then show their own key alone ("& L1"). */
        String describe() {
            try {
                JSONArray a = new JSONArray();
                for (int b = 0; b < Sfc.BUTTON_NAMES.length; b++) {
                    JSONObject o = new JSONObject();
                    o.put("name", Sfc.BUTTON_NAMES[b]);
                    List<Integer> ks = new ArrayList<Integer>();
                    for (int i = 0; i < map.size(); i++) if (map.valueAt(i) == b) ks.add(map.keyAt(i));
                    putKeys(o, ks, "");
                    a.put(o);
                }
                JSONObject h = new JSONObject();
                h.put("name", "COMBO KEY");
                h.put("head", "COMBOS");
                List<Integer> hk = new ArrayList<Integer>();
                if (hotkey >= 0) hk.add(hotkey);
                putKeys(h, hk, "");
                a.put(h);
                for (int c = 0; c < Sfc.COMBO_NAMES.length; c++) {
                    JSONObject o = new JSONObject();
                    o.put("name", Sfc.COMBO_NAMES[c]);
                    List<Integer> ks = new ArrayList<Integer>();
                    for (int i = 0; i < combo.size(); i++) if (combo.valueAt(i) == c && combo.keyAt(i) != hotkey) ks.add(combo.keyAt(i));
                    putKeys(o, ks, hotkey >= 0 ? keyName(hotkey) + " & " : "& ");
                    a.put(o);
                }
                return a.toString();
            } catch (Exception e) { return "[]"; }
        }

        /** A row's keys, the controller's first (in key code order), then a keyboard's; "pad" the controller's count. */
        private static void putKeys(JSONObject o, List<Integer> ks, String pre) throws org.json.JSONException {
            JSONArray keys = new JSONArray();
            int pad = 0;
            for (int k : ks) if (isPadKey(k)) { keys.put(pre + keyName(k)); pad++; }
            for (int k : ks) if (!isPadKey(k)) keys.put(pre + keyName(k));
            o.put("keys", keys);
            o.put("pad", pad);
        }
    }

    // ------------------------------------------------------------------ battery save (the game's own saves)

    /** Runs on the emulation thread. */
    boolean saveSram(boolean force) {
        if (Native.sramSave(sramFile.getAbsolutePath(), force) >= 0) return true;
        reportSaveFailure("BATTERY SAVE FAILED");
        return false;
    }

    // ------------------------------------------------------------------ RetroAchievements (0.33, softcore only)
    // Portrait of Ruin Dual 0.28-0.29's way: Ra.java drives native/ra.c (the login, the set at each game, the network, the
    // messages); this gives it the native calls, the preferences and the messages, and the login box. The frames are
    // runFrame's own (somjni.c), and progress goes beside each state there.

    Ra ra;
    /** The Activity is in front (rc_client's pings and retries run from raTick while not in play). */
    volatile boolean resumed;

    /** The ROM in play: the Dual takes one ROM, so its file is enough (a new pick gets a new time), and a set isn't
     *  fetched again for the same file. */
    String romKey() { return Long.toHexString(gfx.crc) + ":" + romFile.length() + ":" + romFile.lastModified(); }

    final Ra.Core raCore = new Ra.Core() {
        public boolean init() { return Native.raInit(); }
        public void login(byte[] u, byte[] s, boolean token) { Native.raLogin(u, s, token); }
        public void logout() { Native.raLogout(); }
        public void load(String rom) { Native.raLoad(rom); }
        public void unload() { Native.raUnload(); }
        public void reset() { Native.raReset(); }
        public void idle() { Native.raIdle(); }
        public String[] next(int ms) { return Native.raNext(ms); }
        public void reply(int id, int status, byte[] body) { Native.raReply(id, status, body); }
        public byte[] poll() { return Native.raPoll(); }
        public byte[] user() { return Native.raUser(); }
        public byte[] game() { return Native.raGame(); }
        public byte[] list() { return Native.raList(); }
        public String agentClause() { return Native.raUserAgent(); }
    };

    final Ra.Store raStore = new Ra.Store() {
        public boolean flag(String k) { return prefs.getBoolean(k, false); }
        public void flag(String k, boolean v) { prefs.edit().putBoolean(k, v).apply(); }
        public String str(String k) { return prefs.getString(k, null); }
        public void str(String k, String v) {
            if (v == null) prefs.edit().remove(k).apply(); else prefs.edit().putString(k, v).apply();
        }
    };

    final Ra.Ui raUi = new Ra.Ui() {
        /** Cards over the game: only while a game runs (the menu says the rest). */
        public void card(String head, String title, String desc, String image) { if (started) game.showCard(head, title, desc, image); }
        public void say(String m) { evalMenu("window.say&&say(" + JSONObject.quote(Ra.plain(m)) + ")"); }
        public void refresh() { evalMenu("window.refresh&&refresh()"); }
    };

    /** Five times a second, the events as messages; once a second rc_client's pings and retries while no frames run
     *  (the menu, paused, the launcher, the app behind another). */
    int raTicks;
    final Runnable raTick = new Runnable() { public void run() {
        ra.pump();
        if (++raTicks % 5 == 0 && !(started && !menuOpen && resumed)) ra.idle();
        ui.postDelayed(this, 200);
    } };

    android.app.AlertDialog raDialog;

    /** SETTINGS > RETROACHIEVEMENTS > LOG IN: the player's RetroAchievements.org name and password, typed here (the
     *  password field never reaches the menu page). The password goes to Ra.login once and the field is cleared. */
    void showRaLogin() {
        if (raDialog != null) return;
        float dp = getResources().getDisplayMetrics().density;
        int padPx = (int) (20 * dp);
        android.widget.LinearLayout box = new android.widget.LinearLayout(this);
        box.setOrientation(android.widget.LinearLayout.VERTICAL);
        box.setPadding(padPx, padPx / 2, padPx, 0);
        android.widget.TextView note = new android.widget.TextView(this);
        note.setText("Your RetroAchievements.org account. The password is sent once, to retroachievements.org, and "
                + "not kept: the app keeps the login token it gets back. Softcore only.");
        note.setPadding(0, 0, 0, padPx / 2);
        final android.widget.EditText name = new android.widget.EditText(this);
        name.setHint("User name");
        name.setSingleLine(true);
        name.setInputType(android.text.InputType.TYPE_CLASS_TEXT | android.text.InputType.TYPE_TEXT_FLAG_NO_SUGGESTIONS);
        name.setAutofillHints(View.AUTOFILL_HINT_USERNAME);
        name.setText(ra.savedName());
        final android.widget.EditText pass = new android.widget.EditText(this);
        pass.setHint("Password");
        pass.setSingleLine(true);
        pass.setInputType(android.text.InputType.TYPE_CLASS_TEXT | android.text.InputType.TYPE_TEXT_VARIATION_PASSWORD);
        pass.setAutofillHints(View.AUTOFILL_HINT_PASSWORD);
        box.addView(note);
        box.addView(name);
        box.addView(pass);
        final android.app.AlertDialog d = new android.app.AlertDialog.Builder(this,
                android.R.style.Theme_DeviceDefault_Dialog_Alert)
                .setTitle("RetroAchievements")
                .setView(box)
                .setPositiveButton("Log in", null)
                .setNegativeButton("Cancel", null)
                .create();
        d.setOnShowListener(new android.content.DialogInterface.OnShowListener() {
            public void onShow(android.content.DialogInterface di) {
                d.getButton(android.app.AlertDialog.BUTTON_POSITIVE).setOnClickListener(new View.OnClickListener() {
                    public void onClick(View v) {
                        String n = name.getText().toString().trim();
                        android.text.Editable e = pass.getText();
                        if (n.isEmpty() || e.length() == 0) return;
                        char[] pw = new char[e.length()];
                        e.getChars(0, e.length(), pw, 0);
                        e.clear();
                        ra.login(n, pw);   // wipes pw
                        d.dismiss();
                    }
                });
                (name.length() == 0 ? name : pass).requestFocus();
            }
        });
        d.setOnDismissListener(new android.content.DialogInterface.OnDismissListener() {
            public void onDismiss(android.content.DialogInterface di) {
                pass.getText().clear();
                raDialog = null;
                immersive();
                if (menuOpen) menu.requestFocus();
            }
        });
        d.getWindow().setSoftInputMode(WindowManager.LayoutParams.SOFT_INPUT_STATE_VISIBLE);
        raDialog = d;
        d.show();
    }

    /** The menu's view of RetroAchievements (Host.info's "ra"), its text in the game's letters (Ra.plain). Any thread. */
    JSONObject raJson() throws Exception {
        JSONObject r = new JSONObject();
        if (ra == null) return r;
        r.put("on", ra.on());
        String[] u = ra.userInfo();
        r.put("user", u != null ? Ra.plain(u[0]) : "");
        r.put("points", u != null ? u[1] : "");
        r.put("saved", Ra.plain(ra.savedName()));
        r.put("state", ra.user == Ra.USER_LOGGING_IN ? "busy" : ra.user == Ra.USER_FAILED ? "failed"
                : ra.user == Ra.USER_IN ? "in" : "none");
        r.put("err", Ra.plain(ra.userErr));
        String[] g = ra.gameInfo();
        if (g != null) { r.put("game", Ra.plain(g[0])); r.put("unlocked", g[1]); r.put("total", g[2]); }
        r.put("loading", ra.game == Ra.GAME_LOADING);
        r.put("noSet", ra.game == Ra.GAME_NO_SET);
        r.put("gameErr", ra.game == Ra.GAME_FAILED ? Ra.plain(ra.gameErr) : "");
        return r;
    }
}
