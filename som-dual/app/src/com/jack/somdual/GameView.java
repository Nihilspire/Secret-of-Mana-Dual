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

    /** The emulation thread's new picture: px is w x h RGB565; over what is drawn over it (copied), or null. */
    void post(ByteBuffer px, int w, int h, FrameQueue.Over over) {
        synchronized (lock) { queue.put(px, w, h, over); }
        postInvalidateOnAnimation();
    }
    void clearFrame() {
        synchronized (lock) { frame = null; queue.clear(); over.clear(); overNew = true; }
    }
    /** Under lock, on the UI thread: the next picture into bitmaps the render thread isn't drawing from, with what goes over it. */
    private void takePending() {
        FrameQueue.Slot q = queue.take();
        if (q == null) return;
        bmpIdx = (bmpIdx + 1) % 3;
        Bitmap b = frames[bmpIdx];
        if (b == null || b.getWidth() != q.w || b.getHeight() != q.h) b = frames[bmpIdx] = Bitmap.createBitmap(q.w, q.h, Bitmap.Config.RGB_565);
        q.pic.rewind(); b.copyPixelsFromBuffer(q.pic);
        frame = b;
        over.copyFrom(q.over); overNew = true;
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
            drawOver(c, f.getWidth(), f.getHeight());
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
     * feet), the widescreen band beside it. 0.43: less the sprite shift at a map's edge (the patch draws sprites x - it;
     * 0.21-0.42 left it out, so near a map's edge MISS was up to the band's width beside its monster), and over a monster
     * with an ENEMY HP bar, above the bar. */
    static final int MISS_LIFE = 48;

    // ENEMY HP (0.43; HpBars says which and when): a slim bar over each monster (the user's pick, A of the mock-ups), the
    // bosses' bars at the top right. Each picture's bars come with it (FrameQueue.Over), read after the same frames.
    volatile String hpMode = HpBars.HURT;
    private final FrameQueue.Over over = new FrameQueue.Over();
    private boolean overNew;
    private final HpBars bossBars = new HpBars();
    private final Paint bossEdge = new Paint();
    { bossEdge.setStyle(Paint.Style.STROKE); }
    // the bosses' keys, HP, full HP and names for HpBars.set
    private final int[] bKey = new int[HpBars.MOST * 4], bHp = new int[HpBars.MOST * 4], bMax = new int[HpBars.MOST * 4];
    private final String[] bName = new String[HpBars.MOST * 4];

    /** Under lock, after the picture: the monsters' bars, MISS, the bosses' bars. */
    private void drawOver(Canvas c, int fw, int fh) {
        float pw = fw >= 512 ? fw / 2f : fw, s = dst.width() / pw, sv = dst.height() / (float) fh;
        long now = android.os.SystemClock.uptimeMillis();
        if (overNew) { overNew = false; feedBosses(now); }
        c.save();
        c.clipRect(dst);
        drawMonsterBars(c, s, sv);
        drawMisses(c, s, sv);
        c.restore();
        drawBosses(c, sv, now);
    }

    /** The bar over monster i of the picture, {left, top} in game pixels of the wide picture, or null where none shows. */
    private int[] barOf(int i) {
        int o = 1 + i * 8;
        if (!HpBars.showsOver(hpMode, over.hp[0], over.hp[o + 2], over.hp[o + 3], over.hp[o + 6])) return null;
        return HpBars.overAt(over.wide + over.hp[o + 4], over.hp[o + 5]);
    }

    private void drawMonsterBars(Canvas c, float s, float sv) {
        for (int i = 0; i < over.hpN; i++) {
            int[] at = barOf(i);
            if (at == null) continue;
            int o = 1 + i * 8, hp = over.hp[o + 2], mx = over.hp[o + 3];
            float x = dst.left + at[0] * s, y = dst.top + at[1] * sv, w = HpBars.OVER_W;
            if (x + (w + 2) * s < dst.left || x > dst.right) continue;
            fill.setColor(0xFF080810);                                  // the frame
            c.drawRect(x, y, x + (w + 2) * s, y + 4 * sv, fill);
            fill.setColor(0xFF282830);                                  // the track
            c.drawRect(x + s, y + sv, x + (w + 1) * s, y + 3 * sv, fill);
            int fl = Math.max(1, Math.min(HpBars.OVER_W, Math.round(w * hp / (float) mx)));
            fill.setColor(HpBars.color(hp, mx));                        // the fill, a lighter top line
            c.drawRect(x + s, y + sv, x + (1 + fl) * s, y + 3 * sv, fill);
            fill.setColor(0x4CFFFFFF);
            c.drawRect(x + s, y + sv, x + (1 + fl) * s, y + 2 * sv, fill);
        }
    }

    /** Each MISS showing, where its monster stands now as the picture has it. */
    private void drawMisses(Canvas c, float s, float sv) {
        if (over.missN == 0 || gfx == null || !gfx.ready()) return;
        for (int i = 0; i < over.missN; i++) {
            if (over.missAge[i] >= MISS_LIFE) continue;
            float rise = 8f * over.missAge[i] / MISS_LIFE, top = over.missY[i] - 36;
            for (int j = 0; j < over.hpN; j++) {
                if (over.hp[1 + j * 8] != over.missK[i]) continue;
                int[] at = barOf(j);
                if (at != null) top = HpBars.missTop((int) over.missY[i], at[1]);
            }
            float x = dst.left + (over.wide + over.missX[i] - over.shift - 16) * s, y = dst.top + (top - rise) * sv;
            gfx.text(c, "MISS", x, y, s, gfx.blue);
        }
    }

    /** A new picture's bosses to the bars at the top right: shown while the bars float and the game is in the player's
     *  hands (gone in a scene, dialogue or a load, as the bars over monsters); slot 3 (the boss) first. */
    private void feedBosses(long now) {
        int n = 0;
        if (HpBars.floating(hpMode) && (over.hp[0] & HpBars.ST_PLAY) != 0 && gfx != null && gfx.ready()) {
            for (int i = 0; i < over.hpN && n < bKey.length; i++) {
                int o = 1 + i * 8;
                if ((over.hp[o + 6] & HpBars.FL_BOSS) == 0) continue;
                int k = over.hp[o], sp = over.hp[o + 1];
                bKey[n] = k << 8 | sp; bHp[n] = over.hp[o + 2]; bMax[n] = over.hp[o + 3]; bName[n] = gfx.enemyName(sp);
                n++;
            }
        }
        bossBars.set(bKey, bHp, bMax, bName, n, now);
    }

    /** The bosses' bars at the top right (Portrait of Ruin Dual's way): a dark box edged gold, the name in gold on its
     *  first line, the bar under it with the HP in white to its right (DEFEATED in lavender in their place at 0), the HP
     *  just lost pale until it drains. In game pixels of the picture's height, as the RetroAchievements cards. */
    private void drawBosses(Canvas c, float px, long now) {
        bossBars.tick(now);
        if (bossBars.isEmpty() || gfx == null || !gfx.ready() || px <= 0) return;
        if (bossBars.busy(now)) postInvalidateDelayed(40);  // the animations run on while no picture comes (paused)
        int picW = (int) (dst.width() / px), row = 0;
        bossEdge.setStrokeWidth(Math.max(1f, px));
        for (HpBars.Bar b : bossBars.bars) {
            int[] bx = HpBars.box(picW, row++);
            float a = b.alpha(now);
            if (a <= 0f) continue;
            float L = dst.left + bx[0] * px, T = dst.top + bx[1] * px, R = dst.left + bx[2] * px, B = dst.top + bx[3] * px;
            int sc = a < 1f ? c.saveLayerAlpha(L - px, T - px, R + px, B + px, (int) (a * 255)) : -1;
            fill.setColor(0xC8101018);
            c.drawRect(L, T, R, B, fill);
            bossEdge.setColor(gfx.gold);
            c.drawRect(L + px / 2, T + px / 2, R - px / 2, B - px / 2, bossEdge);
            String nm = b.name;
            int pad = HpBars.PAD, inner = bx[2] - bx[0] - 2 * pad;
            while (nm.length() > 1 && gfx.widthTight(nm) > inner) nm = nm.substring(0, nm.length() - 1).trim();
            gfx.textTight(c, nm, L + (pad - 1) * px, T + HpBars.NAME_Y * px, px, gfx.gold);
            if (b.hp == 0) gfx.textTight(c, b.label(), L + (pad - 1) * px, T + HpBars.LINE_Y * px, px, gfx.lavender);
            else {
                String num = b.label();
                int numW = gfx.widthTight(num), fullW = gfx.widthTight(String.valueOf(b.max));
                gfx.textTight(c, num, R - (pad + numW - 1) * px, T + HpBars.LINE_Y * px, px, gfx.white);
                // the bar: kit.bar's well and frame lines, the pale stretch just lost, the fill in the HP's colour, a
                // lighter top line; it ends 4 before the widest the HP can be
                float bl = L + pad * px, br = R - (pad + fullW + 4) * px, bt = T + HpBars.BAR_Y * px, bb = bt + HpBars.BAR_H * px;
                float w = br - bl - 2 * px;
                fill.setColor(0xFF080810); c.drawRect(bl, bt, br, bb, fill);
                fill.setColor(0xFF3A3A42); c.drawRect(bl, bt, br, bt + px, fill); c.drawRect(bl, bb - px, br, bb, fill);
                float hpX = bl + px + w * b.hpShare(now), trX = bl + px + w * b.trailShare(now);
                if (trX > hpX) { fill.setColor(0xFFF0D8A0); c.drawRect(hpX, bt + px, trX, bb - px, fill); }
                if (hpX > bl + px) {
                    fill.setColor(HpBars.color(b.hp, b.max)); c.drawRect(bl + px, bt + px, hpX, bb - px, fill);
                    fill.setColor(0x59FFFFFF); c.drawRect(bl + px, bt + px, hpX, bt + 2 * px, fill);
                }
            }
            if (sc >= 0) c.restoreToCount(sc);
        }
    }
    /** The bosses' bars showing now (the OSD goes under them). */
    int bossRows() { return bossBars.size(); }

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
        if (bossBars.size() > 0) y = Math.max(y, dst.top + HpBars.below(bossBars.size()) * dst.height() / 224f);   // 0.43: under the bosses' bars
        fill.setColor(0xC0000000);
        c.drawRect(x, y, x + tw, y + 16 * spx, fill);
        gfx.text(c, t, x + 4 * spx, y + 2 * spx, spx, gfx.gold);
        postInvalidateDelayed(200);
    }
}
