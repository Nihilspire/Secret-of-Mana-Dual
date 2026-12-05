#!/usr/bin/env python3
"""The quiet screen's logo from the ROM (som-link/page/rom.js unpack and titleLogo; Dual 0.17, Link 0.13), against the
title screen's own pixels, in both apps' modes, before any title has shown (the user, Dec 2, on Dual 0.16: "Logo still
isn't showing in dimmed scene": the Dual cut it only from the title, which CONTINUE skips, and the Link had none).
  1. The title from power-on on the driver (the logo stands from frame 690; frame 720): its frame, columns halved (the core's rows are
     twice as wide), the logo's 16 x 6 tiles at (64, 56) on the BG, row 55 of the frame (it starts at line 1).
  2. The page in the Dual's mode and the Link's, a field state loaded, N.logo() empty: __som.logoPixels() must come from
     the ROM, every clear pixel black on the title and every other one its colour there (within the 5-to-8-bit rounding);
     nothing of the logo outside the cut.
  3. The quiet screen with it (a scene made to run, $D0): pictures, game art, to OUT under ..\\Renders.
    python3 tests/logocheck.py OUT
"""
import base64, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import page_live_server as pls  # noqa: E402
from dualdrive import Drive  # noqa: E402

OUT = sys.argv[1]
os.makedirs(OUT, exist_ok=True)
fails = []


def check(ok, what):
    print(('ok   ' if ok else 'FAIL ') + what, flush=True)
    if not ok:
        fails.append(what)


# 1. the title's own picture
t = Drive()
t.run(720)                                   # the logo stands from 690; later the title moves on
w, h, px = t.shot_ppm('/tmp/logocheck.ppm')
t.close()
dbl = 2 if w >= 512 else 1


def title(x, y):
    i = (y * w + x * dbl) * 3
    return px[i], px[i + 1], px[i + 2]


TOP = 55                                     # the logo's tiles start at BG line 56; the core's frame starts at line 1
ink = [(x, y) for y in range(TOP, TOP + 48) for x in range(64, 192) if title(x, y) != (0, 0, 0)]
check(len(ink) > 1500, 'the title shows the logo (%d lit pixels in its 128 x 48)' % len(ink))

# 2. the page's logo, both modes
for link in (False, True):
    mode = 'Link' if link else 'Dual'
    srv = pls.Server(link=link)
    with srv.browser([(640, 480)]) as pages:
        pg = pages[0][2]
        srv.load_state('1_Potos_s1')
        pg.wait_for_timeout(1500)
        lp = pg.evaluate('__som.logoPixels()')
        check(bool(lp) and lp['src'] == 'rom', '%s: the logo comes from the ROM (%s)' % (mode, lp and (lp['w'], lp['h'], lp['src'])))
        if lp:
            rgba = base64.b64decode(lp['rgba'])
            bad, worst, covered = 0, 0, set()
            for y in range(lp['h']):
                for x in range(lp['w']):
                    r, g, b, a = rgba[(y * lp['w'] + x) * 4:(y * lp['w'] + x) * 4 + 4]
                    sx, sy = 64 + lp['ox'] + x, TOP + lp['oy'] + y
                    covered.add((sx, sy))
                    tr = title(sx, sy)
                    if a == 0:
                        if tr != (0, 0, 0):
                            bad += 1
                    else:
                        dm = max(abs(r - tr[0]), abs(g - tr[1]), abs(b - tr[2]))
                        worst = max(worst, dm)
                        if dm > 8:
                            bad += 1
            outside = sum(1 for p in ink if p not in covered)
            check(bad == 0 and outside == 0, '%s: %d x %d, every pixel as the title has it (%d differ, the most %d off; %d of the '
                  'title\'s lit pixels outside the cut)' % (mode, lp['w'], lp['h'], bad, worst, outside))
        # 3. the quiet screen with it
        with srv.lock:
            srv.d.poke(0xD0, 0x81)
        pg.wait_for_timeout(900)
        q = pg.evaluate('__som.logo()')
        check(bool(q) and q[2] == 'rom', '%s: the quiet screen has the logo (%s)' % (mode, q))
        pg.screenshot(path=os.path.join(OUT, 'quiet_%s_640x480.png' % mode.lower()))
        with srv.lock:
            srv.d.poke(0xD0, 0)
    errs = srv.close()
    for e in errs:
        print('ERROR', e)
        fails.append(e)
print('LOGO', 'FAIL: %d' % len(fails) if fails else 'PASS')
sys.exit(1 if fails else 0)
