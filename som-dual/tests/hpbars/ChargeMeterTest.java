package com.jack.somdual;

/** CHARGE METER (0.56): the app's own ChargeMeter.java on the PC's JVM (tests/hpbars/hpbars.sh). */
public final class ChargeMeterTest {
    static int n, bad;
    static void ok(boolean c, String what) { n++; if (!c) { bad++; System.out.println("FAIL " + what); } }

    public static void main(String[] a) {
        ChargeMeter m = new ChargeMeter();
        ok(!m.set(1, 0, 0, 0, 0, 4, 100, 60) && !m.set(1, 0, 0, 1, 0, 4, 100, 60), "nothing while ready and not charging");
        ok(!m.set(0, 0, 0, 20, 2, 4, 100, 60) && !m.set(0, 40, 73, 0, 0, 4, 100, 60), "none in a scene, dialogue or a load");
        ok(!m.set(3, 0, 0, 20, 2, 4, 100, 60), "none with the ring open");
        ok(!m.set(1, 0, 0, 20, 0, 0, 100, 60), "none for a weapon that can't charge");
        ok(m.set(1, 73, 73, 1, 0, 4, 100, 60) && m.color == ChargeMeter.GREY && m.fill == 0 && m.level == 0, "just swung: grey, empty");
        ok(m.set(1, 36, 72, 1, 0, 0, 100, 60) && m.color == ChargeMeter.GREY && m.fill == 8, "half ready, with no charge level too");
        ok(m.left == 91 && m.top == 54, "centred on the feet, its foot 2 over the sprite: " + m.left + "," + m.top);
        ok(m.set(1, 0, 73, 22, 0, 4, 100, 60) && m.color == ChargeMeter.BLUE && m.fill == 8 && m.level == 0 && m.left == 91, "to level 1: blue, no number");
        ok(m.set(1, 0, 73, 0, 2, 4, 100, 60) && m.color == ChargeMeter.BLUE && m.fill == 0 && m.level == 2 && m.levelColor == ChargeMeter.WHITE, "level 2 just reached");
        ok(m.left == 94 && m.numLeft() == 90 && m.numTop() == 53, "the number left of the bar");
        ok(m.numLeft() + 3 + 1 <= m.left, "the number's edge clear of the bar");
        ok(m.set(1, 0, 73, 44, 4, 4, 100, 60) && m.color == ChargeMeter.GOLD && m.fill == 16 && m.level == 4 && m.levelColor == ChargeMeter.GOLD, "the top level: gold, full");
        ok(m.set(1, 0, 73, 44, 8, 8, 100, 60) && m.level == 8, "level 8");
        ok(m.set(1, 0, 73, 10, 1, 4, 100, 3) && m.top == 2 && m.numTop() - 1 >= 0, "kept inside the picture's top");
        int[] want = { 0, 8, 11, 11, 9, 11, 12, 7, 13 };
        for (int d = 1; d <= 8; d++) {
            int c = 0; for (int y = 0; y < 5; y++) for (int x = 0; x < 3; x++) if (ChargeMeter.ink(d, x, y)) c++;
            ok(c == want[d], "digit " + d + ": " + c + " pixels");
        }
        ok(ChargeMeter.edge(1, 0, 0) && !ChargeMeter.edge(1, 1, 0) && !ChargeMeter.edge(8, 9, 9), "the edge");
        System.out.println("ChargeMeterTest: " + n + " checks, " + bad + " failed");
        System.exit(bad == 0 ? 0 : 1);
    }
}
