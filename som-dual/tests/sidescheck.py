#!/usr/bin/env python3
"""The sides where the game has nothing to show (Dual 0.2, the user's pick from ..\\Renders\\sides-0.1):
  - a room narrower than the wide picture: every column past the room equals the map's edge column (16 game px) carried
    on, as the mock-up drew it, and none is black; with `dual_edge off` they are all black (0.1);
  - the drawing only: WRAM after 300 frames of the same random walking, and VRAM at the end, the same with the fill on and off;
  - the same in the middle of a fade (the PPU draws the fill, so it dims with the room);
  - the game select screen: the columns beside the middle equal its BG1 backdrop decoded here in Python, line by line
    (within the RGB565 rounding), and none is black; with `dual_leaves off` they are.
  - a mode 7 room in somwide.inc's OWN_ROOMS (0.15: the Lime Slime's, 0x1E9, which was one of the nine narrow places up
    to 0.14): drawn as the core draws it (`sides` flag 8), nothing blacked or carried on, with `dual_edge` on or off.
  - (0.39) `--ws N`: the same at N game pixels a side (WIDESCREEN fitted to the screen: 40 on a 3:2 screen, 48 with TV
    4:3 pixels on 16:9; default 72, 16:9). A room as wide as the picture or wider is no longer narrow: the picture stays on
    it, nothing past it, nothing blacked.
    python3 tests/sidescheck.py [--ws N] [MAP ...]      (hex; default: nine narrow places and the Lime Slime's room)
"""
import os, random, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from dualdrive import Drive, W  # noqa: E402
from warp import warp  # noqa: E402
from sides_mockups import grab, bg1_layer, layer_wide, cg  # noqa: E402

fails = []
OWN = {0x0FD, 0x1E9, 0x1E8}   # somwide.inc OWN_ROOMS: mode 7 rooms over the HUD, drawn as the core draws them (0.14, 0.15)
WS = 72                       # game pixels a side (--ws)


def wopts(**more):
    o = {'dual_wide': 'on', 'dual_oc': 'on', 'bsnes_mode7_widescreen': '%dpx' % WS}
    o.update(more)
    return o


def check(ok, what):
    print(('ok   ' if ok else 'FAIL ') + what, flush=True)
    if not ok:
        fails.append(what)


def edge_ref(p, cam, mapw, ml, mr):
    """The mock-up's rule: output columns past the map take the 32-column (16 game px) strip at the map's edge, repeated."""
    e0 = (WS - cam) * 2
    e1 = e0 + mapw * 2
    out = {}
    for y in range(p.h):
        for x in range(ml * 2):
            out[(x, y)] = p.px[y][e0 + ((x - e0) % 32)]
        for x in range(p.w - mr * 2, p.w):
            out[(x, y)] = p.px[y][e1 - 32 + ((x - e1) % 32)]
    return out


def compare(p, ref):
    same = sum(1 for (x, y), c in ref.items() if p.px[y][x] == c)
    black = sum(1 for (x, y) in ref if p.px[y][x] == (0, 0, 0))
    return same, black, len(ref)


def room(m, rnd_seed):
    d = Drive(opts=wopts(dual_allies='off'))
    e = Drive(opts=wopts(dual_allies='off', dual_edge='off'))
    for dd in (d, e):
        dd.load(os.path.join(W, 'states', 'srm', '1_Potos_s1.st')); dd.run(5)
    got = [warp(dd, m, verbose=False) for dd in (d, e)]
    if got[0] != m:
        print('     %03x not reached (%d)' % (m, got[0])); d.close(); e.close(); return
    p, s, light = grab(d, 'chk')
    if m in OWN:
        cols = list(range(2 * WS)) + list(range(p.w - 2 * WS, p.w))
        lit = sum(1 for y in range(p.h) for x in cols if p.px[y][x] != (0, 0, 0))
        check(bool(s[3] & 8) and s[0] == 0 and s[1] + s[2] == 0,
              '%03x: drawn as the core draws it (sides %s), nothing blacked or carried on; %d of %d side pixels lit' % (
                  m, ' '.join(map(str, s)), lit, len(cols) * p.h))
        q, t, _ = grab(e, 'chk_off')
        check(bool(t[3] & 8) and t[0] == 0, '%03x with dual_edge off: the same (sides %s)' % (m, ' '.join(map(str, t))))
    else:
        wi = [int(x) for x in d.cmd('wideinfo', True).split()]
        cam, mapw, ml, mr = wi[4] + wi[5], d.u16(0xC0), s[1], s[2]
        check(p.w == (256 + 2 * WS) * 2, '%03x: the picture is %d wide (%d a side)' % (m, p.w, WS))
        if mapw >= 256 + 2 * WS:
            # 0.39: at a narrower picture this room isn't narrow; the picture stays on it
            check(s[0] == 0 and ml + mr == 0 and s[3] & 1,
                  '%03x (%d px wide, picture %d): not narrow here, the picture on the map, nothing past it (sides %s)' % (
                      m, mapw, 256 + 2 * WS, ' '.join(map(str, s))))
            q, t, _ = grab(e, 'chk_off')
            check(t[0] == 0, '%03x with dual_edge off: nothing black either (%d)' % (m, t[0]))
        else:
            ref = edge_ref(p, cam, mapw, ml, mr)
            same, black, n = compare(p, ref)
            check(n > 0 and s[0] == 0 and (s[3] & 4) and same >= 0.98 * n,
                  '%03x (%d px wide): %d+%d columns past the room, %d of %d pixels as the edge carried on, %d blacked' % (m, mapw, ml, mr, same, n, s[0]))
            q, t, _ = grab(e, 'chk_off')
            check(t[0] == t[1] + t[2] == ml + mr, '%03x with dual_edge off: %d columns black (0.1)' % (m, t[0]))
    # the drawing only: the same random walk in both, then all of WRAM and VRAM
    rnd = random.Random(rnd_seed)
    for _ in range(25):
        b, k = rnd.choice(['U', 'D', 'L', 'R', 'UL', 'DR', 'B', '']), rnd.choice([6, 12, 20])
        for dd in (d, e):
            dd.run(k, b)
    md, me = d.dump('/tmp/som_chk_a.bin'), e.dump('/tmp/som_chk_b.bin')
    w_diff = [i for i in range(0x20000) if md[i] != me[i] and not (0x0800 <= i < 0x0A20) and i >= 0x20]
    v_diff = sum(1 for i in range(0x20000, 0x30000) if md[i] != me[i])
    check(not w_diff and v_diff == 0, '%03x: WRAM and VRAM the same with the fill on and off after a walk (%d WRAM, %d VRAM bytes differ)' % (m, len(w_diff), v_diff))
    d.close(); e.close()
    if m in OWN:
        return
    # a fade: from the arrival point, walk down out of the room and catch a frame half way through its fade
    f = Drive(opts=wopts(dual_allies='off'))
    f.load(os.path.join(W, 'states', 'srm', '1_Potos_s1.st')); f.run(5)
    warp(f, m, verbose=False)
    done = False
    for k in range(240):
        f.run(1, 'D')
        lv = f.ppu()[5] >> 4 & 15
        s2 = [int(x) for x in f.cmd('sides', True).split()]
        if 5 <= lv <= 10 and s2[3] & 4 and s2[1] + s2[2]:
            p2, s2, l2 = grab(f, 'fade')
            wi2 = [int(x) for x in f.cmd('wideinfo', True).split()]
            same2, black2, n2 = compare(p2, edge_ref(p2, wi2[4] + wi2[5], f.u16(0xC0), s2[1], s2[2]))
            check(same2 >= 0.98 * n2, '%03x half way through its fade (light %d of 15): %d of %d side pixels the edge carried on, dimmed with the room' % (m, lv, same2, n2))
            done = True
            break
    if not done:
        print('     %03x: no fade reached by walking down' % m)
    f.close()


def select_screen():
    out = []
    for leaves in ('on', 'off'):
        d = Drive(opts=wopts(dual_leaves=leaves))
        d.run(1500); d.tap('T', 10)
        for _ in range(40):
            d.run(30)
            q = d.ppu()
            if q[5] & 0x100 == 0 and (q[5] & 7) == 5 and (q[5] >> 4 & 15) == 15:
                break
        d.run(30)
        p, s, light = grab(d, 'sel_' + leaves)
        dump = d.dump('/tmp/som_chk_sel.bin')
        b1 = d.bg(0)
        d.close()
        out.append((p, s, dump, b1))
    (p, s, dump, b1), (p0, s0, _, _) = out
    ref = layer_wide(bg1_layer(dump, b1[1], b1[0]), b1[4], b1[5], cg(dump, 0), WS)
    cols = list(range(0, 2 * WS)) + list(range(p.w - 2 * WS, p.w))
    n = len(cols) * 224
    near = black = 0
    for y in range(224):
        for x in cols:
            a, b = p.px[y][x], ref.px[y][x]
            near += abs(a[0] - b[0]) <= 8 and abs(a[1] - b[1]) <= 4 and abs(a[2] - b[2]) <= 8
            black += a == (0, 0, 0)
    check(near == n and (s[3] & 2) and s[0] == 0, 'game select screen: %d of %d side pixels its backdrop (Python decode, within RGB565 rounding), %d black' % (near, n, black))
    check(s0[0] == 2 * WS, 'game select screen with dual_leaves off: %d columns black (0.1)' % s0[0])


if __name__ == '__main__':
    args = sys.argv[1:]
    if args[:1] == ['--ws']:
        WS = int(args[1]); args = args[2:]
    print('sides at %d game pixels a side (%d x 224)' % (WS, 256 + 2 * WS), flush=True)
    maps = [int(a, 16) for a in args] or [0x157, 0x164, 0x17F, 0x174, 0x10B, 0x11A, 0x018, 0x033, 0x0A6, 0x1E9]
    for i, m in enumerate(maps):
        room(m, i)
    select_screen()
    print('SIDES', 'FAIL: %d' % len(fails) if fails else 'PASS')
    sys.exit(1 if fails else 0)
