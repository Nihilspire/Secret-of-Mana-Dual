package com.jack.somdual;

import java.nio.ByteBuffer;
import java.nio.ByteOrder;

/**
 * Finished pictures on their way from the emulation thread to the screen. The emulator runs one frame per refresh and so does the
 * UI thread, and the two wake at about the same moment. With only "the latest picture", a draw that comes just before the emulator
 * finishes shows nothing new and the next one skips a frame: on screen a double step, then a hold (a recording from a device showed
 * about 6 double steps in 100 frames while scrolling). Taking one picture per draw, oldest first, lets either thread be a little early or late. It costs at most
 * one frame of delay. Not thread-safe: the caller holds its lock.
 * 0.43: each picture carries what is drawn over it (Over: ENEMY HP's bars, SHOW MISSES' MISS, the sprite shift), read after
 * the same frames, so a bar never shows a frame off its monster (until 0.42 MISS was handed over apart from the picture).
 */
final class FrameQueue {
    /** What GameView draws over one picture, from the core after its frames (MainActivity.Emu.overlay). */
    static final class Over {
        static final int HP_MAX = 12, MISS_MAX = 16;
        /** Game pixels each side of the 256 (Native.wide) and the sprite shift at a map's edge (Native.spriteShift). */
        int wide, shift;
        /** Native.hpBars: [0] the state, then 8 ints a monster; hpN of them. */
        final int[] hp = new int[1 + HP_MAX * 8];
        int hpN;
        /** CHARGE METER (0.56): Native.charge, 8 ints a hero, chN of them (0 with the option off). */
        final int[] ch = new int[3 * 8];
        int chN;
        /** SHOW MISSES: where each MISS showing is (its monster's feet on the game's 256, unshifted), its age in frames, its slot. */
        final float[] missX = new float[MISS_MAX], missY = new float[MISS_MAX];
        final int[] missAge = new int[MISS_MAX], missK = new int[MISS_MAX];
        int missN;
        /** A picture the emulation made (not a cleared view). */
        boolean set;
        /** GRAPHICS (0.59): how many states had been loaded by this picture (Gfx: a new number is another place, nothing to ease from). */
        int loads;

        void copyFrom(Over o) {
            wide = o.wide; shift = o.shift; hpN = o.hpN; missN = o.missN; set = o.set; loads = o.loads;
            System.arraycopy(o.hp, 0, hp, 0, 1 + hpN * 8);
            chN = o.chN; System.arraycopy(o.ch, 0, ch, 0, chN * 8);
            System.arraycopy(o.missX, 0, missX, 0, missN); System.arraycopy(o.missY, 0, missY, 0, missN);
            System.arraycopy(o.missAge, 0, missAge, 0, missN); System.arraycopy(o.missK, 0, missK, 0, missN);
        }
        void clear() { hpN = 0; chN = 0; missN = 0; hp[0] = 0; set = false; }
    }

    static final class Slot {
        final ByteBuffer pic;
        int w, h;
        final Over over = new Over();
        /** GRAPHICS (0.59): the core's packet for the effects (Native.gfx), packN bytes of it, 0 without one. */
        final ByteBuffer pack = ByteBuffer.allocateDirect(Gfx.PACK_BYTES).order(ByteOrder.nativeOrder());
        int packN;
        Slot(int picBytes) { pic = ByteBuffer.allocateDirect(picBytes).order(ByteOrder.nativeOrder()); }
    }

    private final Slot[] slots = new Slot[2];
    private int head, count;

    FrameQueue(int picBytes) {
        for (int i = 0; i < slots.length; i++) slots[i] = new Slot(picBytes);
    }

    /** px is w x h RGB565; over (or null) what is drawn over it; pack its packet for the effects, packN bytes (or 0).
     *  When the queue is full the oldest picture goes. */
    void put(ByteBuffer px, int w, int h, Over over, ByteBuffer pack, int packN) {
        if (count == slots.length) { head = (head + 1) % slots.length; count--; }
        Slot s = slots[(head + count) % slots.length];
        px.clear(); px.limit(w * h * 2); s.pic.clear(); s.pic.put(px); px.clear(); s.pic.rewind();
        s.w = w; s.h = h;
        if (over != null) s.over.copyFrom(over); else s.over.clear();
        s.packN = packN;
        if (packN > 0) { pack.clear(); pack.limit(packN); s.pack.clear(); s.pack.put(pack); pack.clear(); s.pack.rewind(); }
        count++;
    }

    /** The oldest picture, or null. It stays valid until the next put. */
    Slot take() {
        if (count == 0) return null;
        Slot s = slots[head];
        head = (head + 1) % slots.length; count--;
        return s;
    }

    boolean waiting() { return count > 0; }
    void clear() { head = count = 0; }
}
