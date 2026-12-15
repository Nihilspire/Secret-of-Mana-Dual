package com.jack.somdual;

/** UI thread writes, emulation thread samples. Keep buttons independent of sticks. */
final class ControllerState {
    private final int[] buttons = new int[3], sticks = new int[3];

    synchronized void button(int player, int bit, boolean down) {
        if (down) buttons[player] |= bit;
        else buttons[player] &= ~bit;
    }

    synchronized void stick(int player, int bits) { sticks[player] = bits; }

    synchronized int held(int player) { return buttons[player] | sticks[player]; }

    synchronized void clear() {
        java.util.Arrays.fill(buttons, 0);
        java.util.Arrays.fill(sticks, 0);
    }
}
