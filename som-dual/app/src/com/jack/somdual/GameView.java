package com.jack.somdual;

import android.content.Context;
import android.graphics.Bitmap;
import android.graphics.Canvas;
import android.graphics.Paint;
import android.graphics.Rect;
import android.graphics.RectF;
import android.view.View;
import java.nio.ByteBuffer;

/** Draws the SNES picture: 256 x 224, or wider with WIDESCREEN (the core adds the bands), centred with black around it.
 *  The core gives every row twice over (somcore dual_hx: the game's text is hires), so a frame 512 or more wide is drawn
 *  at half its width in game pixels. */
final class GameView extends View {
    final Object lock = new Object();
    // The emulation thread only hands over pixels (post). Bitmaps are written here on the UI thread, just before they're drawn:
    // Android's render thread reads a Bitmap on its own schedule, so writing one from the emulation thread could show half a
    // new frame. One picture per draw, oldest first, keeps the steps even while scrolling (FrameQueue, from Shantae Dual).
    private final FrameQueue queue = new FrameQueue(Native.MAX_PIC_BYTES);
    private final Bitmap[] frames = new Bitmap[3];
    private int bmpIdx;
    private Bitmap frame;
    /** "square": SNES pixels drawn square (an 8:7 picture); "4:3": 8:7 pixels, as on a TV; "stretch": the whole view. */
    String aspect = "square";
    boolean integer = false, showStats = false;
    MainActivity host;
    volatile String osd = "";
    volatile long osdUntil;
    RomGfx gfx;

    private final Paint pix = new Paint(), fill = new Paint();
    private final Rect src = new Rect();
    final RectF dst = new RectF();

    GameView(Context c) {
        super(c);
        pix.setFilterBitmap(false);
        pix.setDither(false);
        setBackgroundColor(0xFF000000);
    }

    /** The emulation thread's new picture: px is w x h RGB565. */
    void post(ByteBuffer px, int w, int h) {
        synchronized (lock) { queue.put(px, w, h); }
        postInvalidateOnAnimation();
    }
    void clearFrame() {
        synchronized (lock) { frame = null; queue.clear(); }
    }
    /** Under lock, on the UI thread: the next picture into bitmaps the render thread isn't drawing from. */
    private void takePending() {
        FrameQueue.Slot q = queue.take();
        if (q == null) return;
        bmpIdx = (bmpIdx + 1) % 3;
        Bitmap b = frames[bmpIdx];
        if (b == null || b.getWidth() != q.w || b.getHeight() != q.h) b = frames[bmpIdx] = Bitmap.createBitmap(q.w, q.h, Bitmap.Config.RGB_565);
        q.pic.rewind(); b.copyPixelsFromBuffer(q.pic);
        frame = b;
    }

    /** 0.39: WIDESCREEN's width follows this view's shape (MainActivity.wideFit). */
    @Override protected void onSizeChanged(int w, int h, int ow, int oh) {
        super.onSizeChanged(w, h, ow, oh);
        if (host != null) host.gameSized();
    }

    void layoutGame(int w, int h) {
        float W = getWidth(), H = getHeight();
        if (W <= 0 || H <= 0) return;
        if (aspect.equals("stretch")) { dst.set(0, 0, W, H); return; }
        float par = aspect.equals("4:3") ? 8f / 7f : 1f;      // SNES pixels are 8:7 on a TV
        float pw = (w >= 512 ? w / 2f : w) * par;            // rows doubled for the hires text: game pixels are two columns
        float s = Math.min(W / pw, H / (float) h);
        if (integer && s >= 1) s = (float) Math.floor(s);
        float gw = pw * s, gh = h * s;
        float x = (W - gw) / 2f, y = (H - gh) / 2f;
        dst.set(Math.round(x), Math.round(y), Math.round(x + gw), Math.round(y + gh));
    }

    @Override protected void onDraw(Canvas c) {
        Bitmap f;
        synchronized (lock) {
            takePending();
            if (queue.waiting()) postInvalidateOnAnimation();   // the next refresh has one to show as well
            f = frame;
            c.drawColor(0xFF000000);
            if (f == null) return;
            src.set(0, 0, f.getWidth(), f.getHeight());
            layoutGame(f.getWidth(), f.getHeight());
            c.drawBitmap(f, src, dst, pix);
            drawMisses(c, f.getWidth(), f.getHeight());
        }
        drawStats(c);
        drawOsd(c);
        drawCard(c);
    }

    // RetroAchievements' cards (0.33, Portrait of Ruin Dual 0.28's): an unlock, the set loaded, offline and back, one at a
    // time for CARD_MS, at the top of the picture (the game's HUD is at its foot): a heading in lavender, the title in
    // gold (two lines at most), the description in white (four), in the game's letters (Ra.plain: what the font has).
    // 0.34 (Portrait of Ruin Dual 0.29's): RA's badge, or the game's icon, at the card's left, 32 game pixels (RA's are 64).
    static final long CARD_MS = 4500;
    private final java.util.ArrayDeque<String[]> cards = new java.util.ArrayDeque<String[]>();
    private String[] card;
    private long cardUntil;
    private final Paint cardEdge = new Paint();
    { cardEdge.setStyle(Paint.Style.STROKE); }
    private Bitmap cardImg;
    private final RectF cardImgAt = new RectF();
    private final Paint cardImgPaint = new Paint(Paint.FILTER_BITMAP_FLAG | Paint.ANTI_ALIAS_FLAG);

    /** Any thread. At most 8 wait; more are dropped. image: a kept picture's path (Ra.imagePath), or null. */
    void showCard(String head, String title, String desc, String image) {
        synchronized (cards) { if (cards.size() < 8) cards.add(new String[] { Ra.plain(head), Ra.plain(title), Ra.plain(desc), image }); }
        postInvalidate();
    }
    /** The card showing now (tests, and the menu's view of it), or null. */
    String[] cardNow() { return card != null && android.os.SystemClock.uptimeMillis() < cardUntil ? card : null; }

    /** Words to lines of at most n letters (a longer word is cut), at most max lines, the last ending "..." if cut. */
    static java.util.List<String> wrapCols(String s, int n, int max) {
        java.util.List<String> out = new java.util.ArrayList<String>();
        String line = "";
        for (String w : s.trim().split(" ")) {
            if (w.isEmpty()) continue;
            while (w.length() > n) { if (!line.isEmpty()) { out.add(line); line = ""; } out.add(w.substring(0, n)); w = w.substring(n); }
            String t = line.isEmpty() ? w : line + " " + w;
            if (t.length() <= n) { line = t; continue; }
            out.add(line);
            line = w;
        }
        if (!line.isEmpty()) out.add(line);
        if (out.size() > max) {
            java.util.List<String> cut = new java.util.ArrayList<String>(out.subList(0, max));
            String last = cut.get(max - 1);
            if (last.length() + 3 > n) last = last.substring(0, Math.max(0, n - 3)).trim();
            cut.set(max - 1, last + "...");
            return cut;
        }
        return out;
    }

    private void drawCard(Canvas c) {
        long now = android.os.SystemClock.uptimeMillis();
        if (card == null || now >= cardUntil) {
            synchronized (cards) { card = cards.poll(); }
            if (cardImg != null) { cardImg.recycle(); cardImg = null; }
            if (card == null) return;
            cardUntil = now + CARD_MS;
            if (card[3] != null) {   // decoded once per card; a file that won't decode: no picture
                try { cardImg = android.graphics.BitmapFactory.decodeFile(card[3]); } catch (Throwable e) { cardImg = null; }
            }
        }
        postInvalidateDelayed(cardUntil - now + 20);   // gone (or the next one up) even while no frame comes
        if (gfx == null || !gfx.ready() || dst.height() <= 0) return;
        float px = dst.height() / 224f;                  // one game pixel
        float w = Math.min(dst.width() - 16 * px, 248 * px), pad = 8 * px;
        float img = cardImg != null ? 32 * px : 0, gap = cardImg != null ? 7 * px : 0;
        int cols = Math.max(8, (int) ((w - 2 * pad - img - gap) / (8 * px)));
        java.util.List<String> head = wrapCols(card[0], cols, 1), title = wrapCols(card[1], cols, 2), desc = wrapCols(card[2], cols, 4);
        float th = (head.size() + title.size() + desc.size()) * 13 * px - px;
        float h = 2 * pad + Math.max(th, img);
        float left = (dst.left + dst.right) / 2f - w / 2f, top = dst.top + 8 * px;
        fill.setColor(0xE8101018);
        c.drawRect(left, top, left + w, top + h, fill);
        cardEdge.setColor(gfx.gold);
        cardEdge.setStrokeWidth(Math.max(1f, px));
        c.drawRect(left + px / 2, top + px / 2, left + w - px / 2, top + h - px / 2, cardEdge);
        if (cardImg != null) {
            cardImgAt.set(left + pad, top + pad, left + pad + img, top + pad + img);
            c.drawBitmap(cardImg, null, cardImgAt, cardImgPaint);
        }
        float x = left + pad + img + gap, y = top + pad;
        for (String s : head) { gfx.text(c, s, x, y, px, gfx.lavender); y += 13 * px; }
        for (String s : title) { gfx.text(c, s, x, y, px, gfx.gold); y += 13 * px; }
        for (String s : desc) { gfx.text(c, s, x, y, px, gfx.white); y += 13 * px; }
    }

    /* SHOW MISSES (0.21; the user, on Dual 0.20: "Let's also work on a visual for when you miss. Right now you can hit an
     * enemy but do no damage because you "missed" a roll"): "MISS" in the game's letters, light blue as on the Link page,
     * over a monster whose hit did nothing, rising 8 px over 0.8 s as the game's own numbers rise. Found by
     * native/somfix.inc; MainActivity.Emu hands
     * over the ones showing after each picture, at the monster's place on the game's 256 x 224 screen (+$020/+$022, its
     * feet), the widescreen band beside it. */
    static final int MISS_LIFE = 48;
    private final float[] missX = new float[16], missY = new float[16];
    private final int[] missAge = new int[16];
    private int missN, missWide;
    void setMisses(float[] x, float[] y, int[] age, int n, int wide) {
        synchronized (lock) {
            missN = Math.min(n, 16); missWide = wide;
            for (int i = 0; i < missN; i++) { missX[i] = x[i]; missY[i] = y[i]; missAge[i] = age[i]; }
        }
    }
    /** Under lock, after the picture: each MISS showing. */
    private void drawMisses(Canvas c, int fw, int fh) {
        if (missN == 0 || gfx == null || !gfx.ready()) return;
        float pw = fw >= 512 ? fw / 2f : fw, s = dst.width() / pw, sv = dst.height() / (float) fh;
        for (int i = 0; i < missN; i++) {
            if (missAge[i] >= MISS_LIFE) continue;
            float rise = 8f * missAge[i] / MISS_LIFE;
            float x = dst.left + (missWide + missX[i] - 16) * s, y = dst.top + (missY[i] - 36 - rise) * sv;
            gfx.text(c, "MISS", x, y, s, gfx.blue);
        }
    }

    private void drawStats(Canvas c) {
        if (showStats && host != null && host.emu != null) {
            float spx = Math.max(1, getHeight() / 240f);
            fill.setColor(0xB0000000);
            String st = host.emu.stats;
            c.drawRect(0, 0, (st.length() * 8 + 4) * spx, 16 * spx, fill);
            if (gfx != null && gfx.ready()) gfx.text(c, st, 2 * spx, 2 * spx, spx, gfx.white);
        }
    }

    /** Short message centred near the top of the picture, in the game's HUD font. */
    void showOsd(String text) { osd = text; osdUntil = System.currentTimeMillis() + 1500; postInvalidate(); }
    private void drawOsd(Canvas c) {
        if (System.currentTimeMillis() >= osdUntil || gfx == null || !gfx.ready()) return;
        float spx = Math.max(1, Math.round(getHeight() / 200f));
        String t = osd;
        float tw = (t.length() * 8 + 8) * spx, x = (getWidth() - tw) / 2f, y = dst.top + 28 * spx;
        fill.setColor(0xC0000000);
        c.drawRect(x, y, x + tw, y + 16 * spx, fill);
        gfx.text(c, t, x + 4 * spx, y + 2 * spx, spx, gfx.gold);
        postInvalidateDelayed(200);
    }
}
