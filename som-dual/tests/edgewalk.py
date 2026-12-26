#!/usr/bin/env python3
"""WIDESCREEN at a map's left and right edges (0.57; the user, on 0.56: "Check scrolling on pandora Ruins entry way. When
moving from the left to right the wall shifts"). Every map a door leads to that is wider than the picture is walked left
and right. A frame at a time, the picture's place on the map (the drawn camera and its shift, `wideinfo`):
  - it never moves more than 4 px further in a frame than the camera did (6 while a looping map's edge is let go);
  - in a map not marked as looping it never leaves the map;
  - it never slides while the room's camera stands still for a second.
  - (0.58) the camera it is drawn with is the game's own, to 8 px, across and down, in narrow maps too. Until 0.57 the test
    took the core's word for it, and the core's was 16 px out in the entry way once the camera had gone round its 528.
--doors: every door into each map, and a second walk (up first, then right), for the maps where the camera can be matched
to the tile ring instead of the map (RING: a side within 32 px of a multiple of 512 across or 256 down), or those of --map.
In the fog rooms (FOG: layer 1 is drifting fog, the room is layer 2) the room's layer is the one measured.
Doors and loads are left out: 6 frames each side of a changed map, size, control, or a camera moved over 16 px.
    python3 tests/edgewalk.py [--part I/N] [--map 0a1,...] [--ws N]        SOM_DRIVE=an older driver, for a control
"""
import os, sys
from multiprocessing import Pool
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import warp as WP  # noqa: E402
from dualdrive import Drive, W  # noqa: E402

arg = lambda k, d=None: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
WS = int(arg('--ws', '72'))


FOG = {0x0A2, 0x0A3, 0x0A4, 0x0A7, 0x191, 0x192, 0x193, 0x194, 0x195, 0x198}


def near(a, w):
    if w <= 0:
        return 0
    return (a + w // 2) % w - w // 2


PLANS = [(('L', 240), ('R', 420), ('U', 50), ('R', 100), ('L', 420), ('D', 80), ('L', 60), ('R', 200)),
         (('U', 200), ('R', 200), ('L', 260), ('D', 260), ('R', 200), ('U', 260), ('L', 200))]


def ring(a, n):
    return 0 < abs(near(a, n)) <= 32


def walk(job):
    m, pick, plan = job
    tag = '%03x_%d_%d' % (m, WS, os.getpid())
    d = Drive(opts={'dual_oc': 'on', 'dual_allies': 'on', 'dual_wide': 'on', 'bsnes_mode7_widescreen': '%dpx' % WS, 'dual_threads': '0'},
              savedir=os.path.join(W, 'edgewalk', tag))
    try:
        d.load(os.path.join(W, 'states', 'srm', '1_Potos_s1.st'))
        d.run(5)
        if WP.warp(d, m, settle=90, verbose=False, **({} if pick is None else {'pick': pick})) != m:
            return m, 'not reached', []
        thin = d.u16(0xC0) < 256 + 2 * WS
        if pick is not None and not arg('--map') and not any(ring(d.u16(0xC0 + k), 512) or ring(d.u16(0xC2 + k), 256) for k in (0, 4)):
            return m, 'not a ring size', []
        rows, bad, n, past, loop = [], [], 0, 0, 0
        for b, k in PLANS[plan] if pick is not None or not thin else PLANS[plan][:4]:
            for _ in range(k):
                d.run(1, b)
                z = d.peek(0xA8, 0x36)
                i = [int(x) for x in d.cmd('wideinfo', True).split()]
                q = 4 if m in FOG else 0                       # the room's layer: its camera and its width
                v = [int(x) for x in d.cmd('view', True).split()[:5]]
                size = [z[0x18 + 2 * k] | z[0x19 + 2 * k] << 8 for k in range(4)]
                off = [near(v[k], size[k]) for k in range(4)] if v[4] >= 0 else [0] * 4
                mem = [z[2 * k] | z[2 * k + 1] << 8 for k in range(4)]
                rows.append(((z[0x34] | z[0x35] << 8, z[0x18 + q] | z[0x19 + q] << 8, z[0x31]), z[q] | z[q + 1] << 8, i[4], i[5], 0 if q else i[7], off, mem, size))
        for t in range(6, len(rows) - 6):
            key, cam, dc, s, lp = rows[t][:5]
            m0, w = key[:2]
            if m0 != m or any(rows[u][0] != key or rows[u][2] == -1 for u in range(t - 6, t + 7)):
                continue
            if any(abs(near(rows[u + 1][1] - rows[u][1], w)) > 16 for u in range(t - 6, t + 6)):
                continue
            n += 1
            # memory's camera swept 16 px a frame with the picture held is the game's own (a room changing): only where it is calm
            if t >= 20 and all(rows[v][7] == rows[t][7] and all(abs(near(rows[v][6][k] - rows[v - 1][6][k], rows[v][7][k])) <= 6 for k in range(4)) for v in range(t - 19, t + 1)) and max(abs(x) for x in rows[t][5]) > 8:
                bad.append("drawn %s px off the game's camera %s, sizes %s" % (rows[t][5], rows[t][6], rows[t][7]))
            if w < 256 + 2 * WS:
                continue
            u = t - 60                                    # a second with nothing going on, nor just before it (a door, a loop let go)
            if u >= 50 and all(rows[v][0] == key and rows[v][4] == lp and rows[v][2] != -1 for v in range(u - 50, u)) and all(rows[v][:2] == (key, cam) and rows[v][4] == lp for v in range(u, t)) and abs(s - rows[u][3]) > 4:
                bad.append('slid %d px in a second, standing, at camera %d' % (s - rows[u][3], cam))
            c, q = near(dc - rows[t - 1][2], w), near(dc + s - rows[t - 1][2] - rows[t - 1][3], w)
            x0 = dc + s - WS
            if abs(q) > abs(c) + (6 if lp else 4):
                bad.append('jump %d px (camera %d) at camera %d' % (q, c, cam))
            if not lp and (x0 < 0 or x0 + 256 + 2 * WS > w):
                bad.append('off the map at %d' % x0)
            v = near(cam + 128 - w // 2, w) + w // 2 - 128                # -128 .. w - 128: below 0 past the left end
            past = max(past, -v, v + 256 - w)
            loop |= lp
        return m, '%s %d w %d past %d%s' % ('narrow' if thin else 'walked', n, rows[0][0][1], past, ' LOOPS' if loop else ''), bad
    finally:
        d.close()


def safe(job):
    try:
        r = walk(job)
        return r if job[1] is None else (r[0], 'door %d plan %d %s' % (job[1], job[2], r[1]), r[2])
    except Exception as e:
        return job[0], 'error %r' % e, ['error']


if __name__ == '__main__':
    os.makedirs(os.path.join(W, 'edgewalk'), exist_ok=True)
    maps = [int(x, 16) for x in arg('--map').split(',')] if arg('--map') else [m for m in range(1, 0x1F0) if m not in (8, 0xFD) and WP.doors_into(m)]
    i, n = (int(x) for x in arg('--part', '0/1').split('/'))
    jobs = [(m, k, q) for m in maps for k in range(len(WP.doors_into(m))) for q in (0, 1)] if '--doors' in sys.argv else [(m, None, 0) for m in maps]
    maps = jobs[i::n]
    res = []
    with Pool(int(arg('--jobs', '6'))) as p:
        for r in p.imap_unordered(safe, maps):
            res.append(r)
    for m, what, bad in sorted(res):
        if bad or 'LOOPS' in what or arg('--map') or 'error' in what or 'walked' in what and ' past 0' not in what:
            print('%s %03x %s: %s' % ('FAIL' if bad else 'ok  ', m, what, '; '.join(bad[:3]) + (' ... %d' % len(bad) if len(bad) > 3 else '')))
    k = lambda s: sum(s in r[1] for r in res)
    print('edgewalk: %d walks: %d walked, %d narrow, %d not reached, %d looping; %d FAILED' % (len(res), k('walked'), k('narrow'), k('not reached'), k('LOOPS'), sum(bool(r[2]) for r in res)))
    sys.exit(any(r[2] for r in res))
