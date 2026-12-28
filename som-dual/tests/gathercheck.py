#!/usr/bin/env python3
"""The party in one place (Dual 0.68, native/somfix.inc gatherFrame and native/somqol.inc QOL_CAMERA).

Two faults of 0.67 and before, both from an option letting somebody be where the game's own box never lets them:
  - a scene that gathers the party ("everyone to player 1": every whip post, many switches, before a boss) never ended when an ally
    stood above or left of the picture as it began (ALLIES KEEP UP), or the leader outside the box (CENTERED CAMERA);
  - with CENTERED CAMERA an ally's steps scrolled the picture, away from a leader who stood still.
Parts:
  scenes  from states in the middle of such a gathering (three as they came in play, and one of them with an ally or the leader put
          above, below, left or right of the picture, or in WIDESCREEN's side strips): the scene ends within 10 s, everybody on the
          leader's spot, and the game goes on (the hands free, or the scene's next step); with every option on, and with all off;
  drift   the leader stands for 40 s while the allies fight: the picture doesn't move and the leader stays in the game's box;
  walk    the leader walks at random with the option on: outside the game's box only where a door has just changed the map;
  own     gatherings as the game makes them, everybody inside the box: none is ended by the core, and with --old DRIVE (a driver of
          0.67 or before) the same work memory at every look as there. CENTERED CAMERA off here: after the scene 0.67's own fault
          (the picture going along with an ally) would tell the two apart.
    python3 tests/gathercheck.py [scenes] [drift] [walk] [own] [--old DRIVE]     (about 2 minutes)
States: ~/som-work/states/scenes/gather_*.st, drift_*.st (from the rehearsal of Dec 27; local only).
"""
import hashlib, os, random, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import dualdrive  # noqa: E402
from dualdrive import Drive, W  # noqa: E402

ST = os.path.join(W, 'states', 'scenes')
OLD = sys.argv[sys.argv.index('--old') + 1] if '--old' in sys.argv else None
PARTS = [a for a in sys.argv[1:] if a in ('scenes', 'drift', 'walk', 'own')] or ['scenes', 'drift', 'walk', 'own']
QOL = ('swing', 'aim', 'ring', 'chest', 'mp', 'magic', 'run', 'fix', 'camera')
fails = []


def check(ok, what):
    print(('ok   ' if ok else 'FAIL ') + what, flush=True)
    if not ok:
        fails.append(what)


def s16(v):
    return v - 0x10000 if v > 0x7FFF else v


def start(state, on=True, drive=None, **kw):
    v = 'on' if on else 'off'
    o = dict({'dual_oc': v, 'dual_wide': v, 'dual_allies': v, 'dual_misses': v}, **{'dual_qol_' + q: v for q in QOL})
    if on:
        o['bsnes_mode7_widescreen'] = '72px'
    o.update(kw)
    was = dualdrive.DRIVE
    dualdrive.DRIVE = drive or was
    d = Drive(opts=o)
    dualdrive.DRIVE = was
    d.load(state if os.path.isabs(state) else os.path.join(ST, state + '.st')); d.run(2); d.sync()
    return d


def leader(d):
    return {1: 0, 2: 1, 4: 2}.get(d.u8(0xD9) & 7, 0)


def rec(k):
    return 0xE000 + 0x200 * k


def put(d, k, sx, sy):
    """Hero k at (sx, sy) of the game's own 256 x 224 picture."""
    x, y = (d.u16(0xA8) + sx) & 0xFFFF, (d.u16(0xAA) + sy) & 0xFFFF
    d.poke(rec(k) + 2, x & 255, x >> 8, y & 255, y >> 8)


def gather(d, most=1200):
    """Frames until the gathering the state is in has ended (None: it didn't), and whether all stood on the leader's spot then."""
    n = 0
    while d.u8(0x4E) and n < most:
        d.run(2); d.sync(); n += 2
    lead = d.u16(0xD4)
    l = d.peek(0xE002 + lead, 4)
    there = all(d.peek(rec(k) + 2, 4) == l for k in range(3) if d.u8(rec(k)) and not d.u8(rec(k)) & 0x80)
    return (None if n >= most else n), there


if 'scenes' in PARTS:
    for name in ('gather_lofty', 'gather_ally_above', 'gather_leader_low'):
        for on in (True, False):
            d = start(name, on)
            busy = d.u8(0xD0) == 0x80 and d.u8(0x4E) == 0x80
            n, there = gather(d)
            d.run(30); d.sync(); on2 = d.u8(0xD0) != 0x80 or d.u8(0x4E) == 0
            check(busy and n is not None and n <= 600 and there and on2,
                  'scenes: %s, the options %s: ends after %s frames, all on the leader\'s spot: %s' % (name, 'on' if on else 'off', n, there))
            d.close()
    PLACES = {'above': (128, -23), 'below': (128, 250), 'left': (-30, 120), 'right': (290, 120), 'in the left strip': (-40, 128), 'in the right strip': (300, 128),
              'above and left': (-20, -20)}
    for who in ('an ally', 'the leader', 'both allies'):
        for place, (sx, sy) in PLACES.items():
            d = start('gather_lofty')
            lead = d.u16(0xD4) >> 9
            al = [k for k in range(3) if k != lead]
            for k in range(3):
                put(d, k, 120 + 8 * k, 120)
            for k in ([al[0]] if who == 'an ally' else [lead] if who == 'the leader' else al):
                put(d, k, sx, sy)
            d.poke(0x4E, 0x80); d.poke(0xD0, 0x80)
            n, there = gather(d)
            check(n is not None and n <= 600 and there, 'scenes: %s %s of the picture: ends after %s frames' % (who, place, n))
            d.close()

if 'drift' in PARTS:
    for name in ('drift_courage', 'drift_palace'):
        d = start(name)
        k = leader(d); y0 = d.u16(rec(k) + 4); c0 = d.u16(0xAA); lo, hi, mv, n = 999, -999, 0, 0
        for _ in range(300):
            d.run(8); d.sync()
            if d.u8(0xD9) & 0x80 or d.u16(rec(k) + 4) != y0:
                continue
            sy = s16(d.u16(rec(k) + 0x22)); lo, hi = min(lo, sy), max(hi, sy); mv = max(mv, abs(s16(d.u16(0xAA)) - s16(c0))); n += 1
        check(n > 100 and mv == 0 and 72 <= lo and hi <= 175, 'drift: %s: the leader at y %d to %d, the picture moved %d px (%d looks)' % (name, lo, hi, mv, n))
        d.close()

if 'walk' in PARTS:
    for name in ('drift_courage', 'drift_palace'):
        for seed in (1, 2, 3):
            rnd = random.Random(seed); d = start(name); f, out, seen, since, was = 0, 0, 0, 999, d.u16(0xDC)
            while f < 3600:
                b = rnd.choice(('U', 'D', 'L', 'R', 'U', 'D', 'UA', 'DA', '')); t = rnd.randrange(16, 64)
                for _ in range(0, t, 8):
                    d.run(8, b); d.sync(); f += 8
                    m = d.u16(0xDC)
                    since = 0 if m != was or d.u8(0xD9) & 0x80 or d.u8(0xD0) or not d.u16(0xC2) else since + 8
                    was = m
                    if since < 180:                    # a door: the map's number changes first, then its size, the camera and the party's place
                        continue
                    k = leader(d); sy = s16(d.u16(rec(k) + 0x22)); cy, h = s16(d.u16(0xAA)), d.u16(0xC2)
                    if sy < 72 and cy <= 6 or sy > 175 and cy + 224 >= h - 6:
                        continue                       # the picture at the map's edge
                    seen += 1; out += not 66 <= sy <= 182
            check(seen > 100 and out == 0, 'walk: %s, seed %d: %d of %d looks outside the game\'s box' % (name, seed, out, seen))
            d.close()

if 'own' in PARTS:
    # everybody inside the box, each at a place of their own: the game ends the gathering itself, and the guard is never needed
    for seed in range(8):
        res = {}
        for what, drv in (('new', None), ('old', OLD)):
            if what == 'old' and not OLD:
                continue
            rnd = random.Random(seed); d = start('gather_lofty', drive=drv, dual_qol_camera='off')
            for k in range(3):
                put(d, k, rnd.randrange(64, 192), rnd.randrange(80, 168))
            d.poke(0x4E, 0x80); d.poke(0xD0, 0x80)
            h, n = [], 0
            for _ in range(60):
                d.run(10); d.sync(); n += 10; h.append(hashlib.md5(d.peek(0, 0x10000)).hexdigest())
            res[what] = (h, d.u8(0x4E), [int(x) for x in d.cmd('allies', True).split()][2:4] if what == 'new' else None)
            d.close()
        new = res['new']
        same = None if 'old' not in res else sum(a == b for a, b in zip(new[0], res['old'][0]))
        check(new[1] == 0 and new[2][0] == 0 and same in (None, 60),
              'own: seed %d: ended by itself, by the core %d times, the longest stillness %d frames%s' % (seed, new[2][0], new[2][1], '' if same is None else ', work memory as on the old core at %d of 60 looks' % same))

print('GATHER', 'FAIL: %d' % len(fails) if fails else 'PASS')
sys.exit(1 if fails else 0)