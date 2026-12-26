#!/usr/bin/env python3
"""GRAPHICS (0.59): frames with the core's packet for gfxbench.py, into ~/som-work/gfx/pk: the driver's "gfx FILE" with dual_gfx
on, at a spread of test states and warped maps, WIDESCREEN 72 a side, NO SLOWDOWN on.
    python3 tests/gfx/gfxframes.py [NAME ...]        about 20 s, 5 drivers at a time (330 MB each)
A file: 32 ints (magic, the picture's width and height in game pixels, flags, the map, its place in the world, focus, light),
a byte a game pixel (its class in the top three bits: native/somgfx.inc), then the picture, RGB565 as the app gets it."""
import concurrent.futures as cf, os, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(HERE))
from dualdrive import Drive  # noqa: E402
import warp  # noqa: E402
S = os.path.expanduser('~/som-work/states/'); O = os.path.expanduser('~/som-work/gfx/pk'); os.makedirs(O, exist_ok=True)
STATES = {'way': 'opening/op_way_10-3', 'potos_o': 'opening/op_potos_10-3', 'river': 'opening/op_river_10-0', 'upper': 'srm/7_The_Upper_Land_s3',
          'haunted': 'srm/3_Haunted_Forest_s1', 'lofty': 'srm/13_Lofty_Mountain_pt_2_s3', 'waterp': 'srm/6_Water_Palace_s1', 'pure': 'srm/15_Pure_Land_s1',
          'talk': 'potos_talk', 'ring': 'srm/7_The_Upper_Land_s3', 'beast': 'ending/beast', 'last': 'ending/last', 'flammie': 'flammie/predrum',
          'select': 'select', 'shop': 'shop/neko_buy_item', 'tree': 'scenes/mana_tree_stairs', 'inn': 'srm/1_Potos_s1'}
MAPS = (0x083, 0x090, 0x010, 0x043, 0x04d, 0x051, 0x0a8, 0x030, 0x0c3, 0x071, 0x088, 0x0a0, 0x059, 0x085, 0x11f, 0x146, 0x109, 0x0c6, 0x0d6, 0x018, 0x031, 0x036, 0x0e0, 0x097)
JOBS = dict(STATES); JOBS.update(('w%03x' % m, m) for m in MAPS)


def one(n):
    j = JOBS[n]
    d = Drive(opts={'dual_wide': 'on', 'bsnes_mode7_widescreen': '72px', 'dual_oc': 'on', 'dual_gfx': 'on'}, savedir='/tmp/gfxs_' + n)
    try:
        d.run(2)
        if isinstance(j, str):
            d.load(S + j + '.st'); d.run(12)
        else:                                             # a map by its number, a few steps each way
            d.load(S + 'srm/1_Potos_s1.st'); d.run(5); got = warp.warp(d, j, verbose=False); d.run(60)
            if got != j:
                return n, 'not reached (%03x)' % got
            for b in 'UDLR':
                d.run(14, b)
        if n == 'ring':
            d.tap('Y', 50)
        return n, d.cmd('gfx %s/%s.gfx' % (O, n), True)
    finally:
        d.close()


t = time.time()
with cf.ThreadPoolExecutor(5) as ex:
    for r in ex.map(one, sys.argv[1:] or list(JOBS)):
        print(*r)
print('%.0f s' % (time.time() - t))
