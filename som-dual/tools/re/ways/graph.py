#!/usr/bin/env python3
"""graph.py - the parts of every map: what is joined on foot, from rooms.pkl, by the game's own walking rule.

    python3 tools/re/ways/graph.py [MAP ..]      the maps in more than one part, with their doors and ways off (MAP hex, or 139d)
The rule ($C0:D74F-D88C, $01:BBE3; som-link/RAM-MAP.md, "Where the party can walk") is hint.js flood's: byte 0's low 3 bits 3 a wall, 1 or
2 a floor's level (the other is stopped), 0 either, 4 to 7 the level stays; bit 3 puts the walker on the other layer, once, until a square
without it; byte 2 $14 to $17 a slanting wall, open at two edges, $38 to $3F a current nobody walks against, out of it or into it (a waterfall:
down it, or across, a square on with it at each step). On the maps in OVER a walk goes on over the map's edge.
What a weapon clears away (grass, skulls, rocks: 13 00 C8 xx) counts as open. A trigger square counts only on the walker's own layer: $C0:D74F reads that one alone.
A map's parts here are those of all its states together (bridges out or in): states.py has them one by one.
"""
import os, pickle, sys
from collections import defaultdict, deque
from game import CACHE, DOWN, LANDS, OVER, POST, SKIP, TURNS, UP, across, arrivals, by_value, climb, door_at, door_map, entry, ev_doors, near, nm, num, records, springs, triggers

DIRS = ((1, 0), (-1, 0), (0, 1), (0, -1))
CROSS = ((0, 0), (0, 1), (0, -1), (1, 0), (-1, 0))
ROOMS = os.path.join(CACHE, 'rooms.pkl')
KEPT = os.path.join(CACHE, 'graph.pkl')
DB = pickle.load(open(ROOMS, 'rb'))
for m in TURNS:                                             # one layout, two states: the squares that turn the party back, and nothing in the way
    if (m, ()) in DB: DB[(m, (False,))] = DB[(m, (True,))] = DB.pop((m, ()))
# the edges a slanting wall leaves open, as steps out of the square
SLANT = {4: {(0, -1), (1, 0)}, 5: {(-1, 0), (0, 1)}, 6: {(1, 0), (0, 1)}, 7: {(-1, 0), (0, -1)}}
# the step a strong current stops, by the way it runs (byte 2's low 2 bits: up, down, left, right)
AGAINST = ((0, 1), (0, -1), (1, 0), (-1, 0))


def openb(at, v):
    """A square's walk byte 0, with what can be cut away open."""
    a = at[4 * v]
    return a & 0xF8 if a & 7 == 3 and at[4 * v + 1] == 0 and at[4 * v + 2] else a


def slant(at, v):
    a = at[4 * v:4 * v + 3]
    return SLANT.get(a[2] & 7) if a[0] & 7 != 3 and not a[0] & 8 and a[2] >> 4 == 1 else None


def current(at, v):
    """The step off a square that the current on it stops, or None. Byte 2 $30 to $3F carries whoever stands there 1 to 4 px a frame (bits
    2 and 3, and one: $C0:D3DD): at 3 the leader stays where he is, walking or running against it. The weaker ones only slow him."""
    a = at[4 * v:4 * v + 3]
    return AGAINST[a[2] & 3] if a[0] & 7 != 3 and a[2] >> 4 == 3 and a[2] & 8 else None


def falls(lay):
    """Whether a loaded map has such a current: what can be walked to from one place on it may not lead back there."""
    return any(current(at, c) for mw, mh, g, at in lay if g for c in set(g))


def stand(lay, n, x, y, b3=1, lv=0):
    """The party on a square: (layer, x, y, 1 on a square that puts the walker across, the floor's level: the square's own, or the one they
    came with where it leaves it be); None in a wall."""
    mw, mh, g, at = lay[n]
    if not g or not (0 <= x < mw and 0 <= y < mh): return None
    a = openb(at, g[y * 128 + x])
    return None if a & 7 == 3 else (n, x, y, b3 if a & 8 else 0, 0 if a & 8 else a & 7 if a & 7 < 3 else lv)


def board(lay, over=False):
    """A loaded map's layers as steps reads them; over: a walk goes on over its edges."""
    return [(mw, mh, g, [openb(at, v) for v in range(256)], [slant(at, v) for v in range(256)], [current(at, v) for v in range(256)], over) for mw, mh, g, at in lay]


def step(L, k, d):
    """The way to stand one step on from this one, that way, or None."""
    cn, cx, cy, b3, lv = k
    mw, mh, g, t, s, cur, over = L[cn]
    c = g[cy * 128 + cx]
    if (s[c] and d not in s[c]) or d == cur[c]: return None
    nx, ny = cx + d[0], cy + d[1]
    if over: nx, ny = nx % mw, ny % mh
    elif not (0 <= nx < mw and 0 <= ny < mh): return None
    c = g[ny * 128 + nx]
    v = t[c]; f = v & 7
    if f == 3 or (f in (1, 2) and lv and lv != f): return None
    if s[c] and (-d[0], -d[1]) not in s[c]: return None
    if d == cur[c]: return None                                         # into the water against its run: it puts them out again
    n = ((cn if b3 else 1 - cn), nx, ny, 1, 0) if v & 8 else (cn, nx, ny, 0, f if f < 3 else lv)
    return n if L[n[0]][2] else None


def steps(L, k):
    """The ways to stand one step on from this one. In a strong current a step aside into the same water ends a square on with it (3 px of
    water to 2 of walking), but where the way it runs is shut: there they come to rest and can walk along."""
    at = lambda q: L[q[0]][5][L[q[0]][2][q[2] * 128 + q[1]]]
    no, to = L[k[0]][5][L[k[0]][2][k[2] * 128 + k[1]]], []
    run = no and (-no[0], -no[1])
    for d in DIRS:
        n = step(L, k, d)
        if n and no and d != run and at(n) == no and step(L, k, run): n = step(L, n, run)
        if n: to.append(n)
    return to


def spread(seen, on):
    """These and all that on() leads to from them, one after another."""
    q = deque(seen)
    while q:
        for k in on(q.popleft()):
            if k not in seen: seen.add(k); q.append(k)
    return seen


def walk(lay, stands, stop=(), over=False):
    """All the ways to stand (above) that can be walked to from these: two of them on one square are the bridge and the path under it.
    Nobody gets past the squares in stop (states.SHUTS). over: the map is in OVER."""
    L = board(lay, over)
    return spread({stand(lay, *s) for s in stands} - {None}, lambda k: () if k[:3] in stop else steps(L, k))


def returns(lay, reach, k, over=False):
    """Those of a walk from k that lead back to k: all of them, but where water falls."""
    L, into = board(lay, over), defaultdict(list)
    for a in reach:
        for b in steps(L, a): into[b].append(a)
    return spread({k}, lambda b: into[b])


def squares(stands): return {k[:3] for k in stands}


def trod(lay, sq):
    """The squares the game reads under a party that walks in sq: its own layer's, and the other's where that one is what puts it across."""
    out = set(sq)
    for n, x, y in sq:
        mw, mh, g, at = lay[1 - n]
        if g and 0 <= x < mw and 0 <= y < mh and at[4 * g[y * 128 + x]] & 8: out.add((1 - n, x, y))
    return out


def start(lay, n, x, y):
    """The open square nearest where a door or a landing puts the party down."""
    mw, mh, g, at = lay[n]
    for dy in (0, 1, -1, 2, -2, 3):
        for dx in (0, 1, -1):
            i, j = x + dx, y + dy
            if 0 <= i < mw and 0 <= j < mh and at[4 * g[j * 128 + i]] & 7 != 3: return i, j
    return None


def land_at(m, i, lay):
    """(layer, x, y) where landing i puts the party on map m: 64 squares too far right where the map is smaller, and at the Mana Fortress
    (255; seen live)."""
    n, x, y = LANDS[i][1:]
    return n, x - 64 if x >= 64 and (m == 255 or x >= (lay[0][0] or lay[1][0])) else x, y


def build():
    """{map: its parts}. A part is all that can be walked to from a door or a landing, in the map's states one after another; then from the
    far end of each whip post, rope and spring in it. From two doors the ground is the same or has nothing in common, but where water
    falls: from the top of a waterfall its foot can be reached, from the foot not the top, so one part is inside the other (the Fire
    Palace's way in, the lost city, the tunnels to it). Squares no way in leads to are left out: layer 2 is one blank floor under many
    houses."""
    maps, G = defaultdict(list), {}
    for (m, v), (lay, tb) in DB.items(): maps[m].append((v, lay))
    for m, vs in sorted(maps.items()):
        trig, parts, ent = dict(triggers(m)), [], {}                    # parts: [the ways to stand in it]
        where, down1 = {v: by_value(m, lay) for v, lay in vs}, any(falls(lay) for v, lay in vs)

        def part(spots):
            """The part of the first of these squares with a floor in any state, made if it isn't there yet; None with no floor at all."""
            s = next((s for q in spots for v, lay in vs for s in [stand(lay, *q)] if s), None)
            if not s: return None
            for i, p in enumerate(parts):
                if s in p and not down1: return i
            p, was = {s}, 0
            while len(p) != was:
                was = len(p)
                for v, lay in vs: p |= walk(lay, p, (), m in OVER)
            for i, q in enumerate(parts):
                if down1 and squares(q) == squares(p): return i
                assert down1 or p.isdisjoint(q), 'one-way ground on %s' % nm(m)
            parts.append(p)
            return len(parts) - 1
        for kind, k, (n, x, y) in [('door', dn, door_at(dn, vs[0][1])) for dn in sorted(arrivals(m))] + [('land', i, land_at(m, i, vs[0][1])) for i in sorted(LANDS) if LANDS[i][0] == m]:
            i = part([(n, x + dx, y + dy) for dy in (0, 1, -1, 2, -2, 3) for dx in (0, 1, -1)])
            if i is not None: ent[(kind, k)] = i
        spot = lambda word: sorted({q for v in where for c, x in trig.items() if x == word for q in where[v].get(c, ())})
        posts, up, down = spot(POST), spot(UP), spot(DOWN)
        links, ropes, i = set(), set(), 0                               # (from, to)
        while i < len(parts):
            sq = squares(parts[i])
            on = lambda q: any((q[0], q[1] + dx, q[2] + dy) in sq for dx, dy in CROSS)

            def join(q, r=CROSS, *to):
                j = part([(q[0], q[1] + dx, q[2] + dy) for dx, dy in r])
                if j is not None and j != i:
                    for s in to: s.add((i, j))
            for q in posts:
                if on(q) and across(q, posts): join(across(q, posts), CROSS, links)
            for here, there, way in ((up, down, -1), (down, up, 1)):
                for q in here:
                    o = climb(q, there, way, vs[0][1][q[0]][1])
                    if on(q) and o: join(o, CROSS, links, ropes)
            for (x, y), far in springs(m):
                for n in (0, 1):
                    if (n, x, y) in sq: join((n,) + far, CROSS, links, ropes)
            i += 1
        ways = defaultdict(list)                                        # part -> [(kind, which, event or word, doors)]
        for i, p in enumerate(parts):
            sq = squares(p); on = {v: trod(lay, sq) for v, lay in vs}
            for c, x in sorted(trig.items()):
                if x < 0xC00 and any(not on[v].isdisjoint(where[v].get(c, ())) for v in on): ways[i].append(('cell', c, x, sorted({x - 0x800} if x >= 0x800 else ev_doors(x))))
            if ev_doors(entry(m)): ways[i].append(('entry', 0, entry(m), sorted(ev_doors(entry(m)))))
            for r in records(m):
                if 0 < r['ev'] < 0x800 and near(sq, 0, r['x'], r['y'], 3): ways[i].append(('rec', r['r'], r['ev'], sorted(ev_doors(r['ev']))))
        G[m] = dict(n=len(parts), ent=ent, ways=dict(ways), links=links, ropes=ropes, sq=[squares(p) for p in parts], stands=parts, falls=down1)
    return G


def load():
    """The graph, kept until this file or the rooms change."""
    if os.path.exists(KEPT) and os.path.getmtime(KEPT) > max(os.path.getmtime(f) for f in (__file__, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'game.py'), ROOMS)):
        return pickle.load(open(KEPT, 'rb'))
    g = build()
    pickle.dump(g, open(KEPT, 'wb'))
    return g


if __name__ == '__main__':
    G = load()
    want = [num(a) for a in sys.argv[1:]]
    print('%d maps, %d in more than one part' % (len(G), sum(1 for g in G.values() if g['n'] > 1)))
    for m in want or [m for m in G if G[m]['n'] > 1]:
        g = G[m]
        print('%s: %s squares' % (nm(m), [len(s) for s in g['sq']]))
        for i in range(g['n']):
            doors = ['%s%X' % ('' if k == 'door' else 'L', d) for (k, d), p in sorted(g['ent'].items()) if p == i]
            offs = ['%s%s' % ('%02X' % k if kind == 'cell' else 'r%d' % k if kind == 'rec' else 'entry', '>' + ','.join(str(door_map(d)) for d in ds) if ds else '(%03X)' % x)
                    for kind, k, x, ds in g['ways'].get(i, []) if x not in SKIP]
            joined = [str(b) for a, b in sorted(g['links']) if a == i]
            if want or len(g['sq'][i]) >= 4: print('   %d: in %s | off %s%s' % (i, ' '.join(doors) or '-', ' '.join(offs) or '-', ' | joined to ' + ' '.join(joined) if joined else ''))
