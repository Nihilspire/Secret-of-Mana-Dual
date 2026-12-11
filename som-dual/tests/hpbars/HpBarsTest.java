package com.jack.somdual;

/** ENEMY HP (0.43): the app's own HpBars.java on the PC's JVM (tests/hpbars/hpbars.sh). The setting's four values, which
 *  bars show over the game when, MISS's place over a bar, and the bosses' bars at the top right as Portrait of Ruin Dual's:
 *  popping up, filling, the pale trail and its drain, DEFEATED and its hold, a boss gone, at most three, the box. */
public final class HpBarsTest {
    static int fails, checks;
    static void ok(boolean c, String what) { checks++; if (!c) { fails++; System.out.println("FAIL " + what); } }

    public static void main(String[] a) {
        // the setting
        ok(HpBars.mode(null).equals("hurt") && HpBars.mode("").equals("hurt") && HpBars.mode("x").equals("hurt"), "default ONCE HURT");
        for (String m : new String[] { "hurt", "always", "link", "off" }) ok(HpBars.mode(m).equals(m), "mode " + m + " kept");
        ok(HpBars.floating("hurt") && HpBars.floating("always") && !HpBars.floating("link") && !HpBars.floating("off"), "floating");

        // over a monster: state 1 = in the player's hands, 2 = the ring open; flags 1 = boss, 2 = placed
        ok(HpBars.showsOver("hurt", 1, 50, 100, 2), "hurt: a hurt monster");
        ok(!HpBars.showsOver("hurt", 1, 100, 100, 2), "hurt: none at full HP");
        ok(HpBars.showsOver("always", 1, 100, 100, 2), "always: at full HP");
        ok(!HpBars.showsOver("link", 1, 50, 100, 2) && !HpBars.showsOver("off", 1, 50, 100, 2), "link, off: none over the game");
        ok(!HpBars.showsOver("always", 0, 50, 100, 2), "none in a scene, dialogue or a load");
        ok(!HpBars.showsOver("always", 3, 50, 100, 2), "none with the ring open");
        ok(!HpBars.showsOver("always", 1, 50, 100, 3), "none over a boss");
        ok(!HpBars.showsOver("always", 1, 50, 100, 0), "none over a monster not drawn");
        ok(!HpBars.showsOver("always", 1, 0, 100, 2), "none at 0 HP");
        int[] at = HpBars.overAt(100, 60);
        ok(at[0] == 91 && at[1] == 54, "the bar 18 wide centred on the feet, its frame's foot 2 above the sprite: " + at[0] + "," + at[1]);
        ok(HpBars.overAt(100, 3)[1] == 1, "kept inside the picture's top");
        ok(HpBars.missTop(120, 54) == 40, "MISS over the bar: " + HpBars.missTop(120, 54));
        ok(HpBars.missTop(120, 100) == 84, "MISS where it was when the bar is lower");
        ok(HpBars.color(60, 100) == 0xFF58D850 && HpBars.color(50, 100) == 0xFFF8D030 && HpBars.color(25, 100) == 0xFFF84830, "colours as the page's");

        // the bosses' bars
        HpBars b = new HpBars();
        int[] k = { 3 << 8 | 89, 4 << 8 | 103, 5 << 8 | 103, 6 << 8 | 103 };
        String[] nm = { "Tropicallo", "Brambler", "Brambler", "Brambler" };
        long t = 1000;
        b.set(k, new int[] { 315, 78, 78, 78 }, new int[] { 315, 78, 78, 78 }, nm, 4, t);
        ok(b.size() == 3, "at most three bars: " + b.size());
        ok(b.bars.get(0).name.equals("Tropicallo"), "the boss first");
        HpBars.Bar boss = b.bars.get(0);
        ok(boss.alpha(t) == 0f && Math.abs(boss.alpha(t + 100) - 0.5f) < 0.01f && boss.alpha(t + 200) == 1f, "pops up over 200 ms");
        ok(boss.hpShare(t) == 0f && boss.hpShare(t + 350) > 0.5f && boss.hpShare(t + 350) < 1f && boss.hpShare(t + 700) == 1f, "fills over 700 ms, eased");
        ok(b.busy(t + 100), "busy while filling");
        b.tick(t + 800);
        ok(!b.busy(t + 800), "still once filled");
        // a hit: the pale trail where the HP was, held 450 ms, then drained at 0.6 of the bar a second
        t = 3000;
        b.set(k, new int[] { 215, 78, 78, 78 }, new int[] { 315, 78, 78, 78 }, nm, 4, t);
        ok(boss.hp == 215 && boss.trail == 315, "the trail at the HP before the hit");
        ok(boss.label().equals("215"), "the HP as the label");
        b.tick(t + 100); b.tick(t + 400);
        ok(boss.trail == 315, "held while the hits come");
        // a second hit within 450 ms keeps the trail from the first
        b.set(k, new int[] { 180, 78, 78, 78 }, new int[] { 315, 78, 78, 78 }, nm, 4, t + 400);
        ok(boss.trail == 315, "a second hit soon after keeps the first's trail");
        long tt = t + 400;
        for (int i = 1; i <= 10; i++) b.tick(tt + 450 + i * 20);
        ok(boss.trail < 315 && boss.trail > 180, "drains after 450 ms: " + boss.trail);
        for (int i = 11; i <= 100; i++) b.tick(tt + 450 + i * 20);
        ok(boss.trail == 180, "drained to the HP: " + boss.trail);
        // HP up (a state loaded): the bar moves at once, no trail
        b.set(k, new int[] { 300, 78, 78, 78 }, new int[] { 315, 78, 78, 78 }, nm, 4, t + 5000);
        ok(boss.hp == 300 && boss.trail == 300, "HP up: no trail");
        // DEFEATED: 2.2 s, the last 0.5 fading, then gone, and no new bar while the record stays at 0
        t = 10000;
        b.set(k, new int[] { 0, 78, 78, 78 }, new int[] { 315, 78, 78, 78 }, nm, 4, t);
        ok(boss.label().equals("DEFEATED") && boss.deadAt == t, "DEFEATED at 0");
        ok(boss.alpha(t + 1000) == 1f && boss.alpha(t + 1950) < 1f && boss.alpha(t + 1950) > 0f, "held, then fading");
        for (int i = 1; i <= 25; i++) { b.set(k, new int[] { 0, 78, 78, 78 }, new int[] { 315, 78, 78, 78 }, nm, 4, t + i * 100); b.tick(t + i * 100); }
        ok(!b.bars.contains(boss), "gone after 2.2 s");
        boolean back = false;
        for (HpBars.Bar x : b.bars) if (x.key == k[0]) back = true;
        ok(!back, "no new bar for a boss still at 0");
        // the third Brambler, kept out before, gets a row once one is free
        boolean third = false;
        for (HpBars.Bar x : b.bars) if (x.key == k[3]) third = true;
        ok(third && b.size() == 3, "a waiting boss gets the free row");
        // gone (a scene, the room left): faded in 350 ms
        t = 20000;
        b.set(k, new int[0], new int[0], new String[0], 0, t);
        ok(b.size() == 3 && b.bars.get(0).goneAt == t, "gone: fading");
        b.tick(t + 400);
        ok(b.isEmpty(), "gone after 350 ms");
        // the box: the top right, 124 wide, 28 high, rows 30 apart
        int[] bx = HpBars.box(400, 0), b2 = HpBars.box(400, 2), bn = HpBars.box(256, 0);
        ok(bx[2] == 396 && bx[0] == 272 && bx[1] == 4 && bx[3] == 32, "the first box " + bx[0] + "," + bx[1] + "," + bx[2] + "," + bx[3]);
        ok(b2[1] == 64, "the third row 30 x 2 lower");
        ok(bn[2] == 252 && bn[2] - bn[0] == 124, "on 4:3 the same width at the right");
        ok(HpBars.below(0) == 0 && HpBars.below(1) == 36 && HpBars.below(3) == 96, "the OSD below the bars");
        // the second line: the digits' 9 rows from LINE_Y, the bar's middle row theirs, its foot clear of the box's edge
        ok(HpBars.BAR_Y + HpBars.BAR_H / 2 == HpBars.LINE_Y + 4, "the bar mid-height of the digits");
        ok(HpBars.LINE_Y + 9 + 1 < HpBars.ROW - 1, "the HP's shadow clear of the box's foot");
        System.out.println(checks + " checks, " + fails + " failed");
        System.exit(fails == 0 ? 0 : 1);
    }
}
