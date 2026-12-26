#!/usr/bin/env python3
"""CENTERED CAMERA (Dual 0.55, native/somqol.inc qolCamera): the user, Dec 23: "Add it. Test all boss rooms".

bosses  Every map record whose object is a boss (species 87-127: 39 maps, from the ROM), each room reached from the Potos inn
        (warp.py) with the record's story flag set, as the boss audit did (docs/widescreen.md). With the option off and on, a
        bot walks the room up and down (some of it running, some across, swinging now and then), then goes for the boss, put
        on 1 HP, until it falls (one still up is put on 0), then plays on past the fall. The party's HP is held full.
          1 the numbers in the ROM are the closer ones exactly when they should be, never in the boss's room;
          2 the whole game is the same: work memory's hash every 8 frames, off against on, for as long as the map is the room;
          3 the boss is met, seen, falls, and what follows ends in the same place.
        The option tried in the boss rooms (0.55's first way, before this rule) pushed bosses off the picture's top with the
        leader at the south wall, and showed Frost Gigas' top wall again under its floor.
maps    Every other map a door leads to: the same walk, a shorter one, off and on:
          1 the numbers as above, edge by edge;
          2 the picture never moves more in a frame than with it off (4 px allowed), and never shows rows past the map's top or
            bottom that it doesn't show with it off (2 px allowed);
          3 where the closer edges are in, nothing scrolls before the leader is at 104 or 136, and past them the picture follows
            every step (a door can set the party down past them already: it scrolls from there, with no jump);
          4 the leader never off the picture; the map's tiles in video memory whole, by the core's own count.
        Only settled frames count for 2-4: not those where a door is changing the map's size or the party's place (the map's number
        changes first, so the old map's camera shows under the new number, off as well as on).
more    Two players (a second person joined: the game's numbers stay), the ring open, the option turned off and on in the middle
        of a walk (no jump), a state loaded in the middle of a walk (the same game again, frame for frame); and the scene on the Mana Tree's stairs (tethercheck.py's) off and on: its camera never further
        apart than the box's edges allow, no picture of empty sky, the same end.
    python3 tests/camcheck.py OUT bosses|maps|more [--map 104,122] [--part I/N] [--seed N] [--opts k=v,...]
    (WIDESCREEN or ALLIES KEEP UP off: maps --opts dual_wide=off,dual_allies=off)
(a minute or two each; OUT gets a sheet a room, off over on: game art, so under Renders)
"""
import hashlib, json, os, sys, time, traceback
from multiprocessing import Pool
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from dualdrive import Drive, W  # noqa: E402
import warp as WP  # noqa: E402

arg = lambda k, d=None: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
SEED = int(arg('--seed', '0'))
XO = dict(kv.split('=') for kv in filter(None, (arg('--opts') or '').split(',')))
WALK, FIGHT, AFTER = 1500, 1300, 1500
ROMS = ['c9%s00b0079009c9%s00' % (u, v) for v in ('b0', '88') for u in ('48', '68')]          # by wanted(): bit 0 up, bit 1 down
TMP = os.path.join(W, 'camcheck')
MORE = {0x1AE: [(0x41, 1)]}                                  # Snap Dragon: with 41 at 0 a scene sends the party out before the fight
UP = {0x06F: (14, 17)}                                       # Blue Spike: the doors in lead to the floor below, so arrive on this tile of its own

LEGS = {0x06F: [('U', 60), ('L', 60), ('R', 120), ('D', 30), ('L', 60)]}      # and the stairs down lead out: short walks


def names():
    out, o = [], 0x0AA1CA
    for _ in range(128):
        s = ''
        while WP.ROM[o]:
            c = WP.ROM[o]
            o += 1
            s += ' ' if c == 0x80 else chr(c - 0x81 + 97) if 0x81 <= c <= 0x9A else chr(c - 0x9B + 65) if 0x9B <= c <= 0xB4 else "'"
        o += 1
        out.append(s)
    return out


def rooms():
    """The first boss record of every map that has one: {map: (name, flag, value or None)}."""
    nm, out = names(), {}
    for m in range(0x1F0):
        a, b = WP.w16(0x087000 + 2 * m), WP.w16(0x087000 + 2 * (m + 1))
        if b <= a or b - a > 1024:
            continue
        for k in range(a + 8, b - 7, 8):
            r = WP.ROM[0x080000 + k:0x080000 + k + 8]
            if 87 <= r[5] <= 127 and m not in out:
                out[m] = (nm[r[5]], r[0], None if r[1] == 0x0F else r[1] >> 4)       # 0-F: there from the start
    return out


def s16(b, o):
    v = b[o] | b[o + 1] << 8
    return v - 65536 if v > 32767 else v


def wanted(z, e):
    """The rule, written again from its words (somqol.inc qolCamWant)."""
    ctl, m = z[0xD9], z[0xDC] | z[0xDD] << 8
    lead = 0 if ctl & 1 else 1 if ctl & 2 else 2 if ctl & 4 else -1
    if ctl & 0x80 or lead < 0 or not m or z[0xDA] & 7 or e[lead * 512 + 0x0E] & 0x80 or m in BOSSMAPS:
        return 0
    if any(e[k * 512] and 87 <= e[k * 512 + 0x180] <= 127 for k in range(3, 15)):
        return 0
    h, y = z[0xC2] | z[0xC3] << 8, z[0xAA] | z[0xAB] << 8
    if not 232 <= h <= 2048:
        return 0
    above = y > h - 112                                       # the camera wrapped above the map's top
    return (1 if y >= 4 and not above else 0) | (2 if above or y <= h - 228 else 0)


def play(a):
    try:
        return a, room(*a)
    except Exception:
        return a, {'error': traceback.format_exc()[-900:]}


def room(m, on):
    WP.doors_into = DOORS
    name, flag, val = RM.get(m, ('', 0, None))
    boss = m in BOSSMAPS
    walk, after = (WALK, AFTER) if boss else (900, 0)
    tag = '%03x_%d_%d' % (m, on, os.getpid())
    o = {'dual_oc': 'on', 'dual_allies': 'on', 'dual_wide': 'on', 'bsnes_mode7_widescreen': '72px', 'dual_threads': '0'}
    o.update(XO)
    o['dual_qol_camera'] = 'off'                              # on as the party goes through the door: not in the inn, where 2 px of
    # scrolling on the way out would make one load a frame shorter, and the fight another fight
    d = Drive(opts=o, savedir=os.path.join(TMP, tag))
    if m == 0xFD:                                             # the Mana Beast: endcard.py's state, through the ending's events
        d.load(os.path.join(W, 'states', 'ending', 'beast.st'))
        d.run(5)
    else:
        d.load(os.path.join(W, 'states', 'srm', '1_Potos_s1.st'))
        d.run(5)
        if val is not None:
            d.poke(0xCF00 + flag, val)
        for q, v in MORE.get(m, ()):
            d.poke(0xCF00 + q, v)
        if m in UP:
            g = dict(WP.doors_into(m)[0])
            g['raw'] = bytes([g['raw'][0], g['raw'][1] & 1 | UP[m][0] << 1, g['raw'][2] & 1 | UP[m][1] << 1, g['raw'][3]])
            WP.doors_into = lambda _: [g]
        WP.warp(d, m, pick=int(os.environ.get('PICK', '0')), settle=0, verbose=False)
    d.opt('dual_qol_camera', 'on' if on else 'off')
    d.run(200)
    R = {'name': name, 'reached': d.u16(0xDC), 'rows': [], 'rom_bad': 0, 'rom_on': 0, 'shots': [], 'seen': 0, 'live': 0,
         'fell': None, 'own': False, 'hash': [], 'rings': []}
    z, e = d.peek(0, 0x110), d.peek(0xE000, 0x1E00)
    f, phase, t = 0, 'enter', 0
    rng = np.random.RandomState(1000 * SEED + m)
    legs, leg, ll = [], '', 0
    gone = 0

    def bosses():
        return [k for k in range(3, 15) if e[k * 512] and 87 <= e[k * 512 + 0x180] <= 127]

    def alive():
        return [k for k in bosses() if e[k * 512 + 0x182] | e[k * 512 + 0x183]]

    while True:
        ctl = z[0xD9]
        lead = 0 if ctl & 1 else 1 if ctl & 2 else 2 if ctl & 4 else -1
        free = not ctl & 0x80 and lead >= 0 and not z[0xD0] and not z[0x7D]
        if phase == 'enter' and (free and f > 30 or f > (1500 if boss else 400)):
            phase, t = 'walk', 0
        elif phase == 'walk' and t >= walk:
            if not boss:
                break
            phase, t = 'fight', 0
        elif phase == 'fight' and (t >= FIGHT or gone > 150):
            R['own'] = t < FIGHT
            for k in alive():
                d.poke(0xE000 + k * 512 + 0x182, 0, 0)
            phase, t = 'after', 0
        elif phase == 'after' and t >= after:
            break
        if f % 8 == 0:
            for k in range(3):
                if e[k * 512 + 0x184] | e[k * 512 + 0x185]:
                    d.poke(0xE182 + k * 512, 0xE7, 3, 0xE7, 3)
        if phase == 'enter':
            b = 'B' if f % 20 < 2 else ''
        elif phase == 'walk':
            if not ll:
                if not legs:
                    legs = list(LEGS[m]) if m in LEGS else [(x, 170) for x in 'DUDU'] + [(x, int(rng.randint(30, 90))) for x in 'LR']
                    if SEED:
                        legs = [legs[i] for i in rng.permutation(len(legs))]
                leg, ll = legs.pop(0)
            ll -= 1
            b = 'B' if t % 61 < 2 else leg + ('A' if (t // 340) % 2 else '')
        elif phase == 'fight':
            if t % 60 == 0:
                for k in alive():
                    d.poke(0xE000 + k * 512 + 0x182, 1, 0)
            b, L = '', alive()
            if L and lead >= 0:
                p = lead * 512
                dx, dy = min(((s16(e, k * 512 + 2) - s16(e, p + 2), s16(e, k * 512 + 4) - s16(e, p + 4)) for k in L), key=lambda q: abs(q[0]) + abs(q[1]))
                b = ('R' if dx > 6 else 'L' if dx < -6 else '') + ('D' if dy > 6 else 'U' if dy < -6 else '')
            if t % 400 > 300:                                 # caught on something: walk round it
                b = 'UDLR'[(t // 25) % 4]
            if t % 50 < 2:
                b = 'B'
        else:
            b = 'B' if t % 24 < 2 else ('D' if (t // 200) % 2 else 'U') if t % 24 > 8 else ''
        want = wanted(z, e) if on else 0
        d.run(1, b)
        R['rom_bad'] += d.rompeek(0xD951, 10).hex() != ROMS[want]
        R['rom_on'] += want > 0
        if boss and f % 8 == 0:
            R['hash'].append(hashlib.md5(d.cmd('peek 0 131072', True).encode()).digest())
        z, e = d.peek(0, 0x110), d.peek(0xE000, 0x1E00)
        f += 1
        t += 1
        lv = alive()
        if lv:
            R['live'] += 1
            R['seen'] += any(-16 < s16(e, k * 512 + 0x20) < 272 and 0 < s16(e, k * 512 + 0x22) < 240 for k in lv)
        gone = 0 if bosses() else gone + 1                    # the Gigas are wisps for a while: gone is gone for good
        if bosses():
            R['fell'] = None
        elif R['fell'] is None and R['live']:
            R['fell'] = f
        p = max(lead, 0) * 512
        w = lambda q: z[q] | z[q + 1] << 8
        R['rows'].append((w(0xDC), 'ewfa'.index(phase[0]), int(free), w(0xA8), w(0xAA), w(0xC0), w(0xC2), s16(e, p + 2), s16(e, p + 4),
                          s16(e, p + 0x20), s16(e, p + 0x22), max(lead, 0), want))
        if f % 16 == 0:
            v = [int(x) for x in d.cmd('view', True).split()]
            if v[4] >= 0:
                R['rings'].append((len(R['rows']) - 1, v[5], v[6]))
        if phase == 'walk' and t in (165, 335, 900) or phase == 'fight' and t == 5 or phase == 'after' and t == 1490:
            fn = os.path.join(TMP, '%s_%d.ppm' % (tag, len(R['shots'])))
            pw, ph, px = d.shot_ppm(fn)
            os.remove(fn)
            q = np.frombuffer(px, np.uint8).reshape(ph, pw, 3)
            R['shots'].append(q[:, ::2] if pw >= 512 else q)
    R['rows'] = np.array(R['rows'], np.int32)
    d.close()
    return R


def settled(q, m):
    """Which frames have map m, its own size, and no jump of the leader's place or map change within 12 frames."""
    ok = q[:, 0] == m
    if not ok.any():
        return ok
    hs, n = np.unique(q[ok][:, 5] * 65536 + q[ok][:, 6], return_counts=True)
    ok = ok & (q[:, 5] * 65536 + q[:, 6] == hs[n.argmax()])
    d = np.abs(np.diff(q[:, [0, 5, 6, 7, 8, 11]], axis=0))
    for i in np.nonzero((d[:, :3] > 0).any(1) | (d[:, 3:5] > 12).any(1) & (d[:, 5] == 0))[0]:
        ok[max(0, i - 12):i + 14] = False
    return ok


def facts(m, R):
    """What the rows say, in the boss's room only."""
    q = R['rows']
    F = {'end': int(q[-1][0]), 'endfree': int(q[-240:, 2].any())}
    calm = settled(q, m)
    F['ring'] = [max([r[i] for r in R['rings'] if calm[r[0]]], default=0) for i in (1, 2)]
    F['ringany'] = [max([r[i] for r in R['rings']], default=0) for i in (1, 2)]
    ok = calm[q[:, 0] == m]
    q = q[q[:, 0] == m]
    F['n'] = len(q)
    if len(q) < 3:
        return F
    H, Wd = np.maximum(q[1:, 6], 1), np.maximum(q[1:, 5], 1)
    dy = (np.diff(q[:, 4]) + H // 2) % H - H // 2
    dx = (np.diff(q[:, 3]) + Wd // 2) % Wd - Wd // 2
    fr = (q[1:, 2] == 1) & (q[:-1, 2] == 1) & (q[1:, 11] == q[:-1, 11]) & ok[1:] & ok[:-1]
    F['step'] = (int(np.abs(dy[fr]).max(initial=0)), int(np.abs(dx[fr]).max(initial=0)))
    y, h = q[:, 4], q[:, 6]
    top, past = np.where(y > h - 112, h - y, 0), np.where(y > h - 112, 0, np.maximum(y + 224 - h, 0))
    F['past'] = (int(top[ok].max(initial=0)), int(past[ok].max(initial=0)))             # rows shown above the map's first, under its last
    F['size'] = (int(q[-1, 5]), int(q[-1, 6]))
    ly, sy, wn = np.diff(q[:, 8]), q[1:, 10], q[1:, 12]
    for k, s, bit in (('up', fr & (dy < 0) & (ly < 0), 1), ('down', fr & (dy > 0) & (ly > 0), 2)):
        F[k] = (int(s.sum()), int(np.median(sy[s])) if s.any() else None)
        s = s & (wn & bit > 0)
        F[k + 'in'] = (int(s.sum()), int(np.median(sy[s])) if s.any() else None)
    # A scroll is the leader stepping in the world and not on the screen: some maps' picture drifts a pixel by itself (the 1920 x 1920
    # ones, whose own scroll is 4 and 5 px a frame, off as well as on). Early: scrolled with the leader short of the line. Late:
    # walked on past it with the picture still, unless that runs into a door or stairs, where the game walks the leader out itself.
    sd = np.diff(q[:, 10])
    F['drift'] = bool((fr & (ly == 0) & (sd == 0) & (dy != 0)).sum() > 20)
    roll = np.abs(sd) < np.abs(ly)
    F['early'] = (int((fr & roll & (dy < 0) & (ly < 0) & (wn & 1 > 0) & (sy > 108)).sum()), int((fr & roll & (dy > 0) & (ly > 0) & (wn & 2 > 0) & (sy < 132)).sum()))
    late = []
    for s in (fr & ~roll & (dy >= 0) & (ly < 0) & (wn & 1 > 0) & (sy < 100), fr & ~roll & (dy <= 0) & (ly > 0) & (wn & 2 > 0) & (sy > 140)):
        n = 0
        for i in np.nonzero(s)[0]:                            # a door: it comes before the picture moves again
            k = next((k for k in range(i + 1, len(s)) if not ok[k + 1] or roll[k] and dy[k]), None)
            walkin = not ok[max(0, i - 40):i + 1].all()       # the game's own dozen frames in through a door, the picture held
            n += not walkin and (0 <= sy[i] <= 224 if k is None else bool(ok[k + 1]))
        late.append(n)
    F['late'] = tuple(late)
    ff = q[(q[:, 2] == 1) & ok]
    F['free'] = len(ff)
    F['lead'] = (int(ff[:, 10].min()), int(ff[:, 10].max())) if len(ff) else None
    return F


UPPER, PURE = [os.path.join(W, 'states', 'srm', s + '.st') for s in ('7_The_Upper_Land_s3', '15_Pure_Land_s1')]      # walks that stay on their map


def mk(tag, **o):
    q = {'dual_oc': 'on', 'dual_allies': 'on', 'dual_wide': 'on', 'bsnes_mode7_widescreen': '72px', 'dual_threads': '0', 'dual_qol_camera': 'on'}
    q.update(o)
    return Drive(opts=q, savedir=os.path.join(TMP, 'more_' + tag))


def edges(d):
    return ROMS.index(d.rompeek(0xD951, 10).hex())


def walk(d, plan):
    """[(leader's screen y, the camera, the closer edges in, the leader's y)] a frame."""
    o = []
    for b, n in plan:
        for _ in range(n):
            d.run(1, b)
            z = 0xE000 + ({1: 0, 2: 1, 4: 2}.get(d.u8(0xD9) & 7, 0)) * 512
            o.append((d.u16(z + 0x22), d.u16(0xAA), edges(d), d.u16(z + 4)))
    return o


UD = [('D', 130), ('U', 190), ('D', 120)]


def m_two(_):
    d = mk('two')
    d.load(PURE)
    d.run(60)
    a = max(x[2] for x in walk(d, UD))
    d.cmd('pad 2 T')
    d.run(3)
    d.cmd('pad 2')
    d.run(60)
    who = d.u8(0xDA) & 7
    r = walk(d, UD)
    d.close()
    return [(a == 3 and who > 0 and not any(x[2] for x in r), 'two players: in alone (%d), a second joined (character %d): the game\'s own numbers at all %d frames' % (a, who, len(r)))]


def m_ring(_):
    d = mk('ring')
    d.load(UPPER)
    d.run(60)
    a = edges(d)
    d.run(3, 'Y')
    d.run(60)
    c, s = d.u8(0xD9) >> 7 or d.u8(0x7D), edges(d)
    d.run(3, 'Y')
    d.run(90)
    e = edges(d)
    d.close()
    return [(a and e == a and c, 'the ring: opened and shut, the closer edges back after (%d, %d, %d)' % (a, s, e))]


def m_flip(_):
    d = mk('flip')
    d.load(os.path.join(W, 'states', 'srm', '1_Potos_s1.st'))
    d.run(5)
    WP.warp(d, 0x10D, settle=200, verbose=False)
    st, seen, last, wait, moved = 0, set(), None, 0, 0
    for f in range(900):
        if f % 45 == 0:
            d.opt('dual_qol_camera', 'off' if (f // 45) % 2 else 'on')
        d.run(1, 'D' if (f // 170) % 2 == 0 else 'U')
        now = (d.u16(0xAA), d.u16(0xE004), d.u16(0xDC), d.u16(0xC2))
        if last and (now[2:] != last[2:] or abs(now[1] - last[1]) > 12):
            wait = 130                                        # a door
        wait = max(0, wait - 1)
        if last and not wait:
            st = max(st, abs(now[0] - last[0]))
            moved += now[0] != last[0]
        last = now
        seen.add(edges(d))
    d.opt('dual_qol_camera', 'off')
    d.run(2)
    own = edges(d) == 0
    d.close()
    return [(st <= 4 and own and seen >= {0, 3} and moved > 60, 'turned off and on every 45 frames of a walk: the picture moves %d px a frame at most, %d frames of scrolling; off, the game\'s own numbers' % (st, moved))]


def m_state(s):
    d = mk('state' + str(len(s)))
    d.load(s)
    d.run(60)
    walk(d, [('D', 60)])
    p = os.path.join(TMP, 'more%d.st' % len(s))
    d.save(p)
    h = lambda: hashlib.md5(d.cmd('peek 0 131072', True).encode()).digest()
    A = []
    for _ in range(2):
        d.load(p)
        q = []
        for b, n in UD:
            for i in range(n // 10):
                d.run(10, b)
                q.append(h())
        A.append(q)
    d.close()
    return [(A[0] == A[1], os.path.basename(s) + ': a state loaded in the middle of a walk, twice: the same game at all %d readings' % len(A[0]))]


def m_scene(on):
    d = mk('scene%d' % on, dual_qol_camera='on' if on else 'off')
    d.load(os.path.join(W, 'states', 'scenes', 'mana_tree_stairs.st'))
    d.run(5)
    for _ in range(60):
        d.run(4, 'U')
        if d.u8(0xD0):
            break
    d.run(150)
    d.run(1, 'R')
    d.run(20)
    d.run(1, 'B')
    d.run(30)
    cam, end, sky, bad = [], None, 0, 0
    for f in range(8500):
        d.run(1, 'B' if f % 24 == 12 else 'A' if f % 24 == 0 else '')
        z = d.peek(0xA8, 0x40)
        m = z[0x34] | z[0x35] << 8
        if m == 0xC6:
            end = f
            break
        cam.append((z[0] | z[1] << 8, z[2] | z[3] << 8))
        if f % 8 == 0 and z[0x31] & 0x80:
            bad += edges(d) != 0 and d.u8(0xD9) >> 7
        if f % 60 == 0:
            pw, ph, px = d.shot_ppm(os.path.join(TMP, 'scene%d.ppm' % on))
            c = np.frombuffer(px, np.uint8).reshape(-1, 3)[::7]
            sky += (c == (0xEE, 0x79, 0x5A)).all(1).mean() > 0.5
    d.close()
    return cam, end, sky, bad


def more(a):
    try:
        return a, globals()['m_' + a[0]](a[1])
    except Exception:
        return a, traceback.format_exc()[-700:]


RM = rooms()
BOSSMAPS = set(RM)
DOORS = WP.doors_into
if __name__ == '__main__':
    from PIL import Image
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    os.makedirs(TMP, exist_ok=True)
    what = sys.argv[2]
    if what == 'more':
        t0, bad = time.time(), 0
        J = [('two', 0), ('ring', 0), ('flip', 0), ('state', UPPER), ('state', PURE), ('scene', 0), ('scene', 1)]
        with Pool(len(J)) as p:
            Q = dict(p.map(more, J, chunksize=1))
        L = [x for k, v in Q.items() if k[0] != 'scene' for x in (v if isinstance(v, list) else [(False, v)])]
        a, b = Q[('scene', 0)], Q[('scene', 1)]
        if isinstance(a, str) or isinstance(b, str):
            L.append((False, str(a)[-700:] + str(b)[-700:]))
        else:
            s = lambda v: (v + 0x8000) % 0x10000 - 0x8000
            dd = [max(abs(s(x[0] - y[0])), abs(s(x[1] - y[1]))) for x, y in zip(a[0], b[0])]
            L.append((max(dd) <= 40 and not a[2] and not b[2] and not b[3] and a[1] and b[1] and abs(a[1] - b[1]) <= 60,
                      'the Mana Tree\'s scene: the picture at most %d px from where it is with it off (%d at its end), sky frames %d and %d, ends at frame %s and %s, the closer edges in it %d times' % (max(dd), dd[-1], a[2], b[2], a[1], b[1], b[3])))
        for ok, w in L:
            bad += not ok
            print('ok  ' if ok else 'FAIL', w)
        print('%d failed, %d s' % (bad, time.time() - t0))
        sys.exit(1 if bad else 0)
    todo = [int(x, 16) for x in arg('--map').split(',')] if arg('--map') else list(RM) if what == 'bosses' else \
        [m for m in range(1, 0x1F0) if m not in BOSSMAPS and WP.doors_into(m)]
    if arg('--part'):
        i, n = map(int, arg('--part').split('/'))
        todo = todo[i::n]
    t0 = time.time()
    with Pool(int(arg('--jobs', '18'))) as p:
        res = dict(p.imap_unordered(play, [(m, o) for m in todo for o in (0, 1)], chunksize=1))
    fails, table, none = 0, [], []
    for m in todo:
        a, b = res[(m, 0)], res[(m, 1)]
        t = '%03X %-14s' % (m, RM[m][0] if m in RM else '')
        if 'error' in a or 'error' in b:
            fails += 1
            print('FAIL', t, a.get('error') or b.get('error'))
            continue
        if what == 'maps' and a['reached'] != m:
            none.append('%03X' % m)
            continue
        A, B, bad = facts(m, a), facts(m, b), []

        def ck(ok, w):
            if not ok:
                bad.append(w)
        ck(a['reached'] == b['reached'] == m, 'reached %03x/%03x' % (a['reached'], b['reached']))
        ck(not a['rom_bad'] and not b['rom_bad'], '1: numbers wrong at %d/%d frames' % (a['rom_bad'], b['rom_bad']))
        if what == 'bosses':
            k = next((i for i, x in enumerate(b['rows']) if x[0] != m), len(b['rows']))
            same = 8 * next((i for i, (x, y) in enumerate(zip(a['hash'], b['hash'])) if x != y), len(b['hash']))
            ck(same >= k - 8, '2: work memory differs from frame %d of %d in the room' % (same, k))
            ck(b['live'] and b['seen'], '3: boss not seen')
            ck(a['fell'] == b['fell'] and A['end'] == B['end'] and A['endfree'] == B['endfree'], '3: fell %s/%s, ends %03x/%03x' % (a['fell'], b['fell'], A['end'], B['end']))
            say = 'in the room %d frames, the same for %d of %d | seen %d%% | fell %s%s | ends on %03x' % (
                k, same, 8 * len(b['hash']), 100 * b['seen'] // max(1, b['live']), b['fell'], ', hit' if b['own'] else '', B['end'])
        else:
            if A['n'] > 2 and B['n'] > 2:
                ck(all(y <= max(7 if A.get('drift') else 4, x) for x, y in zip(A['step'], B['step'])), '2: steps %s, off %s' % (B['step'], A['step']))
                ck(all(y <= x + 2 for x, y in zip(A['past'], B['past'])), '2: rows past the map %s, off %s' % (B['past'], A['past']))
                ck(max(B['early']) <= 2, '3: scrolled before the line, up/down %s' % (B['early'],))
                ck(max(B['late']) <= 2, '3: past the line and not followed, up/down %s' % (B['late'],))
                if A['lead'] and B['lead']:
                    ck(B['lead'][0] >= min(0, A['lead'][0]) and B['lead'][1] <= max(224, A['lead'][1]), '4: leader at %s, off %s' % (B['lead'], A['lead']))
            ck(all(y <= x for x, y in zip(A['ring'], B['ring'])), '4: tiles %s, off %s' % (B['ring'], A['ring']))
            say = '%s free %d/%d | up %s -> %s down %s -> %s | past %s %s | ring %s %s' % (A.get('size'), A.get('free', 0), B.get('free', 0), A.get('up'), B.get('up'), A.get('down'), B.get('down'),
                                                                               A.get('past'), B.get('past'), A['ringany'], B['ringany'])
        fails += bool(bad)
        if bad or what == 'bosses':
            print('ok  ' if not bad else 'FAIL', t, say, '## ' + '; '.join(bad) if bad else '')
        table.append({'map': '%03X' % m, 'name': RM[m][0] if m in RM else '', 'off': A, 'on': B, 'bad': bad})
        n = min(len(a['shots']), len(b['shots']))
        if n and (what == 'bosses' or bad):
            ww = max(x.shape[1] for x in a['shots'] + b['shots'])
            sh = np.full((2 * 228, n * (ww + 4), 3), 90, np.uint8)
            for r, S in enumerate((a['shots'], b['shots'])):
                for i, x in enumerate(S[:n]):
                    sh[r * 228:r * 228 + x.shape[0], i * (ww + 4):i * (ww + 4) + x.shape[1]] = x
            Image.fromarray(sh).save(os.path.join(out, '%03X %s.png' % (m, t[4:].strip())))
    json.dump(table, open(os.path.join(out, '%s%s.json' % (what, (arg('--part') or '').replace('/', '-'))), 'w'), indent=1)
    if what == 'maps':
        sc = [x for x in table if x['on'].get('upin', (0,))[0] + x['on'].get('downin', (0,))[0] >= 20]
        print('%d maps walked, %d scrolled with the closer edges; not reached: %s' % (len(table), len(sc), ' '.join(none)))
    print('%d done, %d failed, %d s' % (len(todo), fails, time.time() - t0))
    sys.exit(1 if fails else 0)
