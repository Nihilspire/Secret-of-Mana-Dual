#!/usr/bin/env python3
"""Widescreen changes the drawing, not the game: two drivers run the same states with the same random walking, swings and
menu presses, one with WIDESCREEN on (the bands' tiles, the moved picture, the sprite culls widened) and one with it off,
both with NO SLOWDOWN on and ALLIES KEEP UP off (that one changes the game on purpose). All of WRAM is compared every
30 frames, but the drawing's own buffers: the OAM buffer $0800-$0A1F the sprite builders fill (wider culls put more pieces
in it), and the direct page's scratch the builders use ($00-$1F).
    python3 tests/widetwin.py [FRAMES_PER_STATE] [STATE ...]
"""
import os, random, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from dualdrive import Drive, W  # noqa: E402

args = [a for a in sys.argv[1:]]
FR = int(args[0]) if args and args[0].isdigit() else 1500
STATES = [a for a in args if not a.isdigit()] or ['3_Haunted_Forest_s1', '7_The_Upper_Land_s3', '9_Ice_Country_s1',
                                                   '13_Lofty_Mountain_pt_2_s3', '15_Pure_Land_s1', '1_Potos_s1']
SKIP = set(range(0x0800, 0x0A20)) | set(range(0x00, 0x20))


def wram(d):
    out = b''
    for part in range(0, 0x20000, 0x8000):    # the driver's reply holds under 64 KB of data: 32 KB a call
        blocks = d.mem(','.join('%x:1024' % a for a in range(part, part + 0x8000, 1024)))
        out += bytes.fromhex(''.join(blocks.split(',')))
    return out


fails = 0
total = 0
for st in STATES:
    a = Drive(opts={'dual_wide': 'on', 'dual_oc': 'on', 'dual_allies': 'off'})
    b = Drive(opts={'dual_wide': 'off', 'dual_oc': 'on', 'dual_allies': 'off'})
    for d in (a, b):
        d.load(os.path.join(W, 'states', 'srm', st + '.st'))
    rnd = random.Random(st)
    f = 0
    diffs = {}
    while f < FR:
        n = rnd.choice([8, 12, 20, 30])
        btn = rnd.choice(['U', 'D', 'L', 'R', 'UL', 'UR', 'DL', 'DR', 'B', 'RB', 'LB', '', 'A'])
        for d in (a, b):
            d.run(n, btn)
        f += n
        if f % 30 < n:
            wa, wb = wram(a), wram(b)
            total += 1
            bad = [i for i in range(0x20000) if wa[i] != wb[i] and i not in SKIP]
            if bad:
                for i in bad:
                    diffs[i >> 4] = diffs.get(i >> 4, 0) + 1
    a.close(); b.close()
    if diffs:
        fails += 1
        rows = sorted(diffs.items())[:12]
        print('FAIL %s: %d 16-byte rows differ, e.g. %s' % (st, len(diffs), ', '.join('$%05X0x%d' % (k, v) for k, v in rows)))
    else:
        print('ok   %s: WRAM equal at every check over %d frames' % (st, f))
print('WIDETWIN', 'PASS' if not fails else 'FAIL', '(%d checks)' % total)
sys.exit(1 if fails else 0)
