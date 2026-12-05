package com.jack.somdual;

import android.content.Context;
import android.graphics.Canvas;
import android.graphics.Paint;
import android.graphics.RectF;
import android.view.MotionEvent;
import android.view.View;

/** On-screen SNES pad, in the colours of the game's own window (lavender frame, gold), labels in its HUD font.
 *  Multi-touch; the D-pad allows diagonals and sliding. From River King Dual's, with Y, X, L and R. */
final class TouchPadView extends View {
    interface Listener { void onMenu(); }
    volatile int bits;
    int opacity = 70;
    RomGfx gfx;
    Listener listener;

    private final Paint p = new Paint(Paint.ANTI_ALIAS_FLAG);
    private float dcx, dcy, dr, bR, bcx, bcy, sep, ssY, ssW, ssH, selX, stX, mX, mY, mR, shW, shH;
    private final int[] ptrBits = new int[16];
    private final RectF rL = new RectF(), rR = new RectF();

    TouchPadView(Context c) { super(c); }

    @Override protected void onSizeChanged(int w, int h, int ow, int oh) {
        float u = Math.min(w, h) / 100f;
        if (w < h) u = w / 72f;
        dr = 17 * u;
        dcx = dr + 6 * u; dcy = h - dr - 10 * u;
        bR = 6.5f * u; sep = 2.1f * bR;                      // the face buttons in a diamond: X top, B bottom, Y left, A right
        bcx = w - sep - bR - 4 * u; bcy = h - sep - bR - 6 * u;
        ssW = 15 * u; ssH = 5 * u; ssY = h - ssH - 4 * u;
        selX = w / 2f - ssW - 3 * u; stX = w / 2f + 3 * u;
        shW = 22 * u; shH = 7 * u;
        rL.set(2 * u, 2 * u + 12 * u, 2 * u + shW, 2 * u + 12 * u + shH);
        rR.set(w - 2 * u - shW, 2 * u + 12 * u, w - 2 * u, 2 * u + 12 * u + shH);
        mR = 5 * u; mX = mR + 4 * u; mY = mR + 4 * u;
    }

    private int frame() { return gfx != null && gfx.ready() ? gfx.lavender : 0xFFC8C0F8; }
    private int face() { return gfx != null && gfx.ready() ? gfx.gold : 0xFFF8C840; }

    @Override protected void onDraw(Canvas c) {
        int a = opacity * 255 / 100, fr = frame() & 0xFFFFFF, gd = face() & 0xFFFFFF;
        int on = bits;
        p.setStyle(Paint.Style.FILL);
        float arm = dr * 0.36f;
        p.setColor(0x000000 | (a * 3 / 4 << 24));
        c.drawRoundRect(new RectF(dcx - arm, dcy - dr, dcx + arm, dcy + dr), arm / 3, arm / 3, p);
        c.drawRoundRect(new RectF(dcx - dr, dcy - arm, dcx + dr, dcy + arm), arm / 3, arm / 3, p);
        p.setColor(gd | (a << 24));
        if ((on & Sfc.UP) != 0) c.drawRect(dcx - arm, dcy - dr, dcx + arm, dcy - arm, p);
        if ((on & Sfc.DOWN) != 0) c.drawRect(dcx - arm, dcy + arm, dcx + arm, dcy + dr, p);
        if ((on & Sfc.LEFT) != 0) c.drawRect(dcx - dr, dcy - arm, dcx - arm, dcy + arm, p);
        if ((on & Sfc.RIGHT) != 0) c.drawRect(dcx + arm, dcy - arm, dcx + dr, dcy + arm, p);
        p.setStyle(Paint.Style.STROKE); p.setStrokeWidth(Math.max(2, dr / 20));
        p.setColor(fr | (a << 24));
        c.drawRoundRect(new RectF(dcx - arm, dcy - dr, dcx + arm, dcy + dr), arm / 3, arm / 3, p);
        c.drawRoundRect(new RectF(dcx - dr, dcy - arm, dcx + dr, dcy + arm), arm / 3, arm / 3, p);
        button(c, bcx, bcy - sep, "X", (on & Sfc.X) != 0, a, fr, gd);
        button(c, bcx, bcy + sep, "B", (on & Sfc.B) != 0, a, fr, gd);
        button(c, bcx - sep, bcy, "Y", (on & Sfc.Y) != 0, a, fr, gd);
        button(c, bcx + sep, bcy, "A", (on & Sfc.A) != 0, a, fr, gd);
        shoulder(c, rL, "L", (on & Sfc.L) != 0, a, fr, gd);
        shoulder(c, rR, "R", (on & Sfc.R) != 0, a, fr, gd);
        shoulder(c, new RectF(selX, ssY, selX + ssW, ssY + ssH), "SELECT", (on & Sfc.SELECT) != 0, a, fr, gd);
        shoulder(c, new RectF(stX, ssY, stX + ssW, ssY + ssH), "START", (on & Sfc.START) != 0, a, fr, gd);
        p.setStyle(Paint.Style.FILL);                       // menu: three bars
        p.setColor(0x000000 | (a / 2 << 24));
        c.drawCircle(mX, mY, mR, p);
        p.setColor(gd | (a << 24));
        for (int i = -1; i <= 1; i++) c.drawRect(mX - mR * 0.5f, mY + i * mR * 0.35f - mR * 0.08f, mX + mR * 0.5f, mY + i * mR * 0.35f + mR * 0.08f, p);
    }

    private void button(Canvas c, float x, float y, String label, boolean down, int a, int fr, int gd) {
        p.setStyle(Paint.Style.FILL);
        p.setColor((down ? gd : 0x000000) | ((down ? a : a * 3 / 4) << 24));
        c.drawCircle(x, y, bR, p);
        p.setStyle(Paint.Style.STROKE);
        p.setColor(fr | (a << 24));
        c.drawCircle(x, y, bR, p);
        label(c, label, x, y, bR * 0.12f, a);
    }

    private void shoulder(Canvas c, RectF r, String label, boolean down, int a, int fr, int gd) {
        p.setStyle(Paint.Style.FILL);
        p.setColor((down ? gd : 0x000000) | ((down ? a : a * 3 / 4) << 24));
        c.drawRoundRect(r, r.height() / 2, r.height() / 2, p);
        p.setStyle(Paint.Style.STROKE);
        p.setColor(fr | (a << 24));
        c.drawRoundRect(r, r.height() / 2, r.height() / 2, p);
        label(c, label, r.centerX(), r.centerY(), r.height() / 12f, a);
    }

    private void label(Canvas c, String s, float cx, float cy, float px, int a) {
        if (gfx != null && gfx.ready()) {
            gfx.text(c, s, cx - s.length() * 4 * px, cy - 6 * px, px, (gfx.white & 0x00FFFFFF) | (a << 24));
        } else {
            p.setStyle(Paint.Style.FILL); p.setColor(0xFCFCFC | (a << 24)); p.setTextSize(px * 9);
            p.setTextAlign(Paint.Align.CENTER); c.drawText(s, cx, cy + px * 3, p);
        }
    }

    private int hit(float x, float y) {
        float dx = x - dcx, dy = y - dcy;
        if (dx * dx + dy * dy < dr * dr * 1.8f) {
            if (Math.hypot(dx, dy) < dr * 0.18f) return 0;
            int b = 0;
            double ang = Math.toDegrees(Math.atan2(dy, dx));
            if (ang > -157.5 && ang < -22.5) b |= Sfc.UP;
            if (ang > 22.5 && ang < 157.5) b |= Sfc.DOWN;
            if (ang > 112.5 || ang < -112.5) b |= Sfc.LEFT;
            if (ang > -67.5 && ang < 67.5) b |= Sfc.RIGHT;
            return b;
        }
        float rr = bR * bR * 1.6f;
        if (sq(x - bcx) + sq(y - (bcy - sep)) < rr) return Sfc.X;
        if (sq(x - bcx) + sq(y - (bcy + sep)) < rr) return Sfc.B;
        if (sq(x - (bcx - sep)) + sq(y - bcy) < rr) return Sfc.Y;
        if (sq(x - (bcx + sep)) + sq(y - bcy) < rr) return Sfc.A;
        if (grow(rL).contains(x, y)) return Sfc.L;
        if (grow(rR).contains(x, y)) return Sfc.R;
        if (y > ssY - ssH && y < ssY + ssH * 2) {
            if (x > selX - ssH && x < selX + ssW + ssH / 2) return Sfc.SELECT;
            if (x > stX - ssH / 2 && x < stX + ssW + ssH) return Sfc.START;
        }
        return 0;
    }
    private RectF grow(RectF r) { return new RectF(r.left - r.height() / 2, r.top - r.height() / 2, r.right + r.height() / 2, r.bottom + r.height() / 2); }
    private static float sq(float v) { return v * v; }

    @Override public boolean onTouchEvent(MotionEvent e) {
        int act = e.getActionMasked();
        if (act == MotionEvent.ACTION_DOWN || act == MotionEvent.ACTION_POINTER_DOWN) {
            int i = e.getActionIndex();
            float x = e.getX(i), y = e.getY(i);
            if (sq(x - mX) + sq(y - mY) < mR * mR * 2.5f) { if (listener != null) listener.onMenu(); return true; }
        }
        for (int i = 0; i < ptrBits.length; i++) ptrBits[i] = 0;
        for (int i = 0; i < e.getPointerCount(); i++) {
            if ((act == MotionEvent.ACTION_POINTER_UP && i == e.getActionIndex()) || act == MotionEvent.ACTION_UP || act == MotionEvent.ACTION_CANCEL) continue;
            int id = e.getPointerId(i);
            if (id < ptrBits.length) ptrBits[id] = hit(e.getX(i), e.getY(i));
        }
        int b = 0;
        for (int v : ptrBits) b |= v;
        if (b != bits) { bits = b; invalidate(); }
        return true;
    }
}
