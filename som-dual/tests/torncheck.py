#!/usr/bin/env python3
"""torncheck.py: MAP keeps a blended layer 2 through a stray read of its camera (Dual 0.11, Link 0.10).

The user, on Dual 0.10: "mini-map is still messed up in mana sword room. Missing trees and water is red". The Dual's bridge
read the game without waiting for the frame being run, so a read could land between the game's writes of layer 1's camera
($00:DC2F) and layer 2's ($00:DCB5). MAP then took the sword room's water (a blended layer 2) for a drifting mist, left it
out, and showed the red riverbed under it. 0.11's bridge waits for the frame; the page (app.js l2Watch) takes layer 2 as
apart from layer 1 only when two polls running say so.

Here the test server answers every other hot poll with $AE 16 off while MAP is rebuilt every 20 ms: layer 2 must stay in
every build. Then every poll is off for a while, as a real drift is: the blended layer must be left out (the Haunted Forest's
mist rule still works), and come back when the polls agree again.
    python3 tests/torncheck.py [--link] [STATE]   (default op_river_10-0, the sword's river room)
"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import page_live_server as pls  # noqa: E402

LINK = '--link' in sys.argv
args = [a for a in sys.argv[1:] if not a.startswith('--')]
st = args[0] if args else 'op_river_10-0'
srv = pls.Server(link=LINK, opts={'dual_wide': 'on', 'dual_oc': 'on', 'dual_allies': 'on', 'dual_hx': 'on'})
fails = []


def l2(pg):
    m = pg.evaluate('__som.mapPixels(0, 0, 1, 1)')
    return None if not m else (m['l2'], int(m['io'].split()[3]))


with srv.browser([(640, 480)]) as pages:
    pg = pages[0][2]
    pg.evaluate("__som.set('tab', 'map')")
    flags, mp = srv.load_state(st)
    pg.wait_for_timeout(2500)
    first = l2(pg)
    print('%s map %d: layer 2 %s, CGADSUB %s' % (st, mp, first and first[0], first and first[1]))
    if not first or not first[0] or not first[1] & 2:
        fails.append('%s: no blended layer 2 to start with (%s)' % (st, first))
    else:
        # one stray poll in two, for about 3 s, MAP rebuilt every 20 ms (the Link waits 0.7 s for its blocks, so fewer builds)
        srv.torn = [True, False] * 24
        seen, builds = {}, 0
        for i in range(150):
            pg.evaluate("__som.set('remap')")
            pg.wait_for_timeout(20)
            g = l2(pg)
            if g:
                builds += 1
                seen[g[0]] = seen.get(g[0], 0) + 1
        left = len(srv.torn)
        srv.torn = []
        print('stray polls: %d builds, layer 2 %s (%d stray polls not reached)' % (builds, seen, left))
        if seen.get(False):
            fails.append('layer 2 left out in %d builds after a stray poll' % seen[False])
        if left > 4:
            fails.append('the page polled too little: %d stray answers not given' % left)
        # every poll off, as a drift: left out; then back
        srv.torn = [True] * 60
        pg.wait_for_timeout(1500)
        pg.evaluate("__som.set('remap')")
        pg.wait_for_timeout(1200)
        g = l2(pg)
        print('every poll off: layer 2 %s' % (g and g[0]))
        if not g or g[0]:
            fails.append('a layer 2 apart in every poll was kept (%s)' % (g,))
        srv.torn = []
        pg.wait_for_timeout(1500)
        pg.evaluate("__som.set('remap')")
        pg.wait_for_timeout(1200)
        g = l2(pg)
        print('back with layer 1: layer 2 %s' % (g and g[0]))
        if not g or not g[0]:
            fails.append('layer 2 not back once the polls agreed (%s)' % (g,))
errs = srv.close()
for e in errs:
    print('ERROR', e); fails.append(e)
print('TORNCHECK', 'FAIL: %s' % fails if fails else 'PASS')
sys.exit(1 if fails else 0)
