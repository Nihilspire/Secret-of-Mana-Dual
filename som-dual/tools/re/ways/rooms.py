#!/usr/bin/env python3
"""rooms.py - every map a door reaches, as the game loads it, in every state its flagged pieces can be in.

    python3 tools/re/ways/rooms.py [JOBS]        (3 drivers at once unless told; needs ~/som-work/re/story_points.json)
Writes ~/som-work/re/ways/rooms.pkl: {(map, state): ([layer 1, layer 2], first trigger value)}, a layer being (width, height, its
map, 128 a row; its 256 squares' walk bytes, 4 each), from the game's own memory once the map is loaded. The states: those of the 55
save points along the story, and for a map with flagged pieces every value its flags switch at. The game's data: never kept with
the project.
"""
import itertools, json, os, pickle, sys, time
from multiprocessing import Pool
from game import CACHE, arrivals, nm, pieces, state
from dualdrive import Drive, W
import warp as WP

OUT = os.path.join(CACHE, 'rooms.pkl')
START = os.path.join(W, 'states', 'srm', '1_Potos_s1.st')


def point_flags():
    """The flags at each of the save points."""
    out = []
    for p in json.load(open(os.path.expanduser('~/som-work/re/story_points.json'))):
        out.append({k: v & 15 for k, v in enumerate(bytes.fromhex(p['flags']) if isinstance(p['flags'], str) else bytes(p['flags']))})
    return out


def plan():
    """[(map, state, flags)]"""
    jobs, pts = {}, point_flags()
    for m in range(1, 0x1FF):
        if not arrivals(m): continue
        for fl in pts: jobs.setdefault((m, state(m, fl)), fl)
        c = pieces(m)
        if not c: continue
        vals = {}
        for f, lo, hi in c: vals.setdefault(f, {0}).update({lo, min(15, hi + 1)})
        fs, n = sorted(vals), 1
        for f in fs: n *= len(vals[f])
        base = pts[0]
        combos = itertools.product(*[sorted(vals[f]) for f in fs]) if n <= 400 else \
            [tuple(v if i == j else base.get(g, 0) for j, g in enumerate(fs)) for i, f in enumerate(fs) for v in sorted(vals[f])]
        for co in combos:
            fl = dict(base); fl.update(zip(fs, co))
            jobs.setdefault((m, state(m, fl)), fl)
    return [(m, s, fl) for (m, s), fl in sorted(jobs.items())]


class World:
    """Loads a map with the flags given, from the inn at Potos: its way out is made to lead there (warp.py's way)."""
    def __init__(s):
        s.d = d = Drive(opts={'dual_wide': 'off', 'dual_oc': 'on'})
        d.load(START); d.run(5)
        s.exits = WP.trigger_doors(d.u16(0xDC))
        tb, hx, hy = d.u8(0x4D), d.u16(0xE002), d.u16(0xE004)
        cs = []
        for mw, mh, g, _ in s.layers(): cs += [(x, y) for y in range(mh) for x in range(mw) if g[y * 128 + x] >= tb]
        s.cx, s.cy = min(cs, key=lambda c: (c[0] * 16 + 8 - hx) ** 2 + (c[1] * 16 + 8 - hy) ** 2)

    def layers(s):
        d, out = s.d, []
        for n in (0, 1):
            mw, mh = d.u16(0xC0 + 4 * n) >> 4, d.u16(0xC2 + 4 * n) >> 4
            g = d.peek(0x10000 + d.u16(0xC8 + 2 * n), 128 * mh) if 0 < mh <= 128 and 0 < mw <= 128 else b''
            out.append((mw if g else 0, mh if g else 0, g, d.peek(0x1B800 + 0x400 * n, 1024)))
        return out

    def room(s, m, flags, raw):
        """The map as loaded through a door with this record, or None."""
        d = s.d
        d.load(START); d.run(3)
        cur = d.peek(0xCF00, 256)
        for f, v in flags.items():
            if cur[f] & 15 != v & 15: d.poke(0xCF00 + f, v)
        for n in s.exits: d.cmd('rompoke %x %s' % (0x083000 + 4 * n, ' '.join('%02x' % v for v in raw)))
        x, y = s.cx * 16 + 8, s.cy * 16 + 8
        for i in range(3): d.poke(0xE002 + 0x200 * i, x & 255, x >> 8, y & 255, y >> 8)
        d.run(4, 'D')
        ok = False
        for i in range(60):
            d.run(4)
            if d.u16(0xDC) == m and d.u8(0xE6) & 0x80: ok = True; break
        for i in range(60):
            if not d.u8(0xE6) & 0x80: break
            d.run(1)
        d.run(1)
        for n in s.exits: d.cmd('rompoke %x %s' % (0x083000 + 4 * n, ' '.join('%02x' % v for v in WP.door(n)['raw'])))
        return (s.layers(), d.u8(0x4D)) if ok and d.u16(0xDC) == m else None


_world = None


def load_one(job):
    global _world
    if _world is None: _world = World()
    m, s, fl = job
    into = WP.doors_into(m)
    for dn in ([into[0]] if into else []) + [WP.door(n) for n in sorted(arrivals(m))]:      # a way in may want more than its record
        rm = _world.room(m, fl, dn['raw'])
        if rm: return (m, s), rm
    return (m, s), None


if __name__ == '__main__':
    jobs = plan(); t = time.time()
    print('%d maps, %d states of them' % (len({j[0] for j in jobs}), len(jobs)), flush=True)
    with Pool(int(sys.argv[1]) if len(sys.argv) > 1 else 3) as p: res = p.map(load_one, jobs, chunksize=8)
    db = {k: v for k, v in res if v}
    os.makedirs(CACHE, exist_ok=True)
    pickle.dump(db, open(OUT, 'wb'))
    print('kept %d in %.0f s; not reached: %s' % (len(db), time.time() - t, ', '.join(sorted({nm(k[0]) for k, v in res if not v})) or 'none'))
