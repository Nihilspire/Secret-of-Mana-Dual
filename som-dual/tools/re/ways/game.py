#!/usr/bin/env python3
"""game.py - what the tables of som-link/page/ways.js are made from, out of the ROM: doors, trigger squares, people, flagged pieces.

The readers are hintroute.py's; here is the rest: the maps that use a door record and where it sets the party down, the pieces of a
map that stand only while a flag is in a range ($C8:5000 + 2*map: bridges, stairs, doors, rubble), Flammie's landings. The formats are
in som-link/RAM-MAP.md.
"""
import contextlib, io, os, re, sys
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
PAGE = os.path.join(HERE, '..', '..', '..', '..', 'som-link', 'page')
CACHE = os.path.expanduser('~/som-work/re/ways')            # the maps as the game loads them: the game's own data, never kept with the project
sys.path[:0] = [os.path.join(HERE, '..'), os.path.join(HERE, '..', '..', '..', 'tests')]
with contextlib.redirect_stdout(io.StringIO()):
    from hintroute import rom, w, door_map, entry, ev_ops, records, triggers  # noqa: E402,F401

MAPS = {int(k, 16): v for k, v in re.findall(r'0x([0-9a-fA-F]+):\s*"([^"]*)"', open(os.path.join(PAGE, 'maps.js'), encoding='utf-8').read())}
POST, UP, DOWN = 0x6D8, 0x780, 0x781                        # the trigger words of a whip post and of a rope's two ends
SKIP = {POST, UP, DOWN, 0}                                  # not ways off by themselves
OVER = {368}                                                # the maps the party walks over the edge of: a walk goes round there, as the game's own does
                                                            # ($C0:D8D6). The Palace of Darkness' entry hall: both its outer ropes end on the roof, past the top
TURNS = {390: ((0x35, 3, 15), (0xC2, 0xC3, 0xC4, 0xC5, 0xC6))}  # {map: (the flag and its range that lets the party by, trigger values)}: squares nobody gets past
                                                            # until then: on the Empire castle's top floor two flights of stairs that walk them back (events
                                                            # 529, 52B) and two doorways that carry them to the other side (52A, 52C)
LIFTS = {430: {0xC4: (32, 28)}}                             # {map: {trigger value: where it sets the party down}}: floor switches that carry them to another part of
                                                            # the map and leave the map as it was. The game has one: the Tree Palace's (event 4C5)
SPRING = 0x6F9                                              # what a spring does (object D3)
_ops = {}


def nm(m): return '%s (%d)' % (MAPS.get(m, '?'), m)


def num(s): return int(s[:-1]) if s.endswith('d') else int(s, 16)


def ops(ev):
    if ev not in _ops: _ops[ev] = ev_ops(ev)
    return _ops[ev]


def walk_event(ev, visit, seen=None):
    """visit(command, operands) for all an event could do, through its calls and jumps."""
    seen = set() if seen is None else seen
    if ev >= 0x800 or ev in seen: return
    seen.add(ev)
    for op, a in ops(ev):
        if 0x10 <= op < 0x18 or 0x20 <= op < 0x28: walk_event((op & 7) << 8 | a[0], visit, seen)
        else: visit(op, a)


def ev_doors(ev, _c={}):
    """The door records an event could send the party through."""
    if ev not in _c:
        out = _c[ev] = set()
        walk_event(ev, lambda op, a: out.add((op & 3) << 8 | a[0]) if 0x18 <= op < 0x1C else None)
    return _c[ev]


def ev_writes(ev, _c={}):
    """The flags an event could write."""
    if ev not in _c:
        out = _c[ev] = set()
        walk_event(ev, lambda op, a: out.add(a[0]) if op in (0x29, 0x2A, 0x30) else None)
    return _c[ev]


def arrivals(m, _c={}):
    """The door records that lead to map m and are used: {record: maps it is used on}."""
    if not _c:
        for sm in range(0x1FF):
            evs = [entry(sm)] + [r['ev'] for r in records(sm)]
            for v, x in triggers(sm):
                if 0x800 <= x < 0xC00: _c.setdefault(door_map(x - 0x800), {}).setdefault(x - 0x800, set()).add(sm)
                else: evs.append(x)
            for ev in evs:
                if 0 < ev < 0x800:
                    for dn in ev_doors(ev): _c.setdefault(door_map(dn), {}).setdefault(dn, set()).add(sm)
    return _c.get(m, {})


# how far the party walks in from a door record's square, by its last byte: measured in the running game (Dec 26: all 1,003 doors
# taken, each one's party where this puts it; but 191, into Todo Village, brings them in from the map's left edge, on the same ground).
# The others stay where they are put
REST = {0x81: (0, 3), 0x84: (0, 3), 0x8B: (0, -1), 0xA2: (0, -2), 0xAC: (0, 2), 0xC3: (-3, 0), 0xCF: (1, 2), 0xE4: (4, 0)}


def door_at(dn, lay):
    """(layer, x, y) where a door record's party comes to rest: walked in as far as there's floor (a balcony of the Grand Palace is two
    squares deep, and three on is the main floor below it)."""
    b = rom[0x083000 + 4 * dn:0x083004 + 4 * dn]
    n, x, y, (dx, dy) = b[2] & 1, b[1] >> 1, b[2] >> 1, REST.get(b[3], (0, 0))
    mw, mh, g, at = lay[n]
    floor = lambda i, j: bool(g) and 0 <= i < mw and 0 <= j < mh and at[4 * g[j * 128 + i]] & 7 != 3
    k = max(abs(dx), abs(dy)) or 1
    way = [(x + round(dx * i / k), y + round(dy * i / k)) for i in range(k + 1)]
    ok = [floor(*q) for q in way]
    first = ok.index(True) if True in ok else k
    while first < k and ok[first + 1]: first += 1
    return (n,) + way[first]


# the landing table ($C6:7780, read at $C0:822B), Flammie's and the cannons': {place: (map, layer, x, y)}, packed as a door's record
LANDS = {i: (w(0x067780 + 3 * i) & 0x1FF, rom[0x067782 + 3 * i] & 1, rom[0x067781 + 3 * i] >> 1, rom[0x067782 + 3 * i] >> 1) for i in range(256)}


def pieces(m, _c={}):
    """The conditions a map's pieces stand on: [(flag, lowest, highest)]. The list has a byte FE or FF where a layer starts, then
    5 bytes a piece: the flag, its range (0F: always), the place and which."""
    if m not in _c:
        a, b = w(0x085000 + 2 * m), w(0x085000 + 2 * (m + 1))
        raw = rom[0x080000 + a:0x080000 + b] if 0 < b - a < 0x800 else b''
        out, i = set([TURNS[m][0]] if m in TURNS else ()), 0
        while i < len(raw):
            if raw[i] >= 0xFE: i += 1; continue
            if i + 5 <= len(raw) and raw[i + 1] != 0x0F: out.add((raw[i], raw[i + 1] >> 4, raw[i + 1] & 15))
            i += 5
        _c[m] = sorted(out)
    return _c[m]


def state(m, flags):
    """A map's state with these flags ({flag: value}): for each of its conditions, whether it holds."""
    return tuple(lo <= flags.get(f, 0) & 15 <= hi for f, lo, hi in pieces(m))


def near(area, n, x, y, r=1):
    """Whether one of the squares {(layer, x, y)} is within r steps of (x, y), on either layer."""
    return any((k, x + dx, y + dy) in area for k in (0, 1) for dx in range(-r, r + 1) for dy in range(-r, r + 1) if abs(dx) + abs(dy) <= r)


def across(q, posts):
    """The post a swing from post q = (layer, x, y) carries the party over to, or None. The whip takes them 5 squares along the row or
    the column they stand in (6 to the left), past the other post or up to it: 4 to 7 squares off that way and at most one aside
    (swung from all 65 posts in the running game). The nearest: a landing between two gaps can have the next gap's post beside it."""
    o = []
    for k in posts:
        a, b = sorted((abs(q[1] - k[1]), abs(q[2] - k[2])))
        if k[0] == q[0] and a <= 1 and 4 <= b <= 7: o.append((a + b, k))
    return min(o)[1] if o else None


def grips(lay, q, o):
    """Whether the whip finds something to catch, swung from post q toward post o: 3 or 4 squares straight on from q stands a square whose event
    is 6F8 (walk byte 2's high nibble F). At nearly every crossing it's always there; in the Palace of Darkness and on the Grand Palace's fourth
    floor one side's rises only with a switch or an orb."""
    mw, mh, g, at = lay[q[0]]
    dx, dy = o[1] - q[1], o[2] - q[2]
    dx, dy = ((dx > 0) - (dx < 0), 0) if abs(dx) > abs(dy) else (0, (dy > 0) - (dy < 0))
    for n in (3, 4):
        x, y = q[1] + n * dx, q[2] + n * dy
        if g and 0 <= x < mw and 0 <= y < mh:
            c = 4 * g[y * 128 + x]
            if at[c + 2] >> 4 == 15 and at[c + 3] << 4 | at[c + 2] & 15 == 0x6F8 or at[c + 2] == 0xF8 and at[c + 3] == 0x6F: return True
    return False


def springs(m):
    """A map's springs: [((x, y), (x, y))]: the square one is walked into from, and the one it throws the party onto, 85 px the way it
    points, over whatever lies between (all of the game's, used in the running game). The top two bits of its record's byte 4 say
    which way: 1 up, 2 right, 3 left (none points down)."""
    at, out = 0x080000 + w(0x087000 + 2 * m) + 8, []
    for r in records(m):
        if r['ev'] == SPRING:
            (fx, fy), (tx, ty) = {1: ((0, 1), (0, -5)), 2: ((-1, 0), (4, 0)), 3: ((1, 0), (-5, 0))}[rom[at + 8 * r['r'] + 4] >> 6]
            out.append(((r['x'] + fx, r['y'] + fy), (r['x'] + tx, r['y'] + ty)))
    return out


def climb(q, ends, way, h):
    """The other end of the rope at q = (layer, x, y), up (way -1) or down (1), or None: the nearest in the same columns. On a map h squares
    high a rope that runs out at the top goes on at the bottom (the Fire Palace's second floor, climbed in the running game)."""
    o = [((k[2] - q[2]) * way % h, k) for k in ends if k[0] == q[0] and abs(k[1] - q[1]) <= 1 and k[2] != q[2]]
    return min(o)[1] if o else None


def by_value(m, lay, _c={}):
    """The trigger squares of a loaded map: {value: [(layer, x, y)]}."""
    trig = {c for c, x in triggers(m)}
    out = defaultdict(list)
    for n in (0, 1):
        mw, mh, g, at = lay[n]
        for y in range(mh if g else 0):
            for x in range(mw):
                if g[y * 128 + x] in trig: out[g[y * 128 + x]].append((n, x, y))
    return out
