#!/usr/bin/env python3
"""hintroute.py - the game's doors from the ROM, in Python: which map leads to which, and by what.

    python3 tools/re/hintroute.py [ROM]          (needs ~/som-work/re/story_points.json from story_steps.py)

Until Dual 0.66 the story hint's arrow took the fewest doors from map to map, as route() here does. Since 0.67 it goes by
the parts of the maps the party can walk to, the cannons and Flammie (som-link/page/hint.js way, ways.js; the test is
tests/hint_table.js). The graph here stays for the tests that hold the page's moves against the ROM (tests/hint_live.py)
and for the bot that follows them (tests/hintplay.py); run by itself, it prints the fewest doors from each save point.

1. The door graph, from the ROM: each map's exits. A map's trigger list ($C8:4000 + 2*map into $C8:0000) holds, after the
   entry event (header byte 3 bit 2), one word per trigger value from the header's trigger base (0xC0 - byte 3 & 3) up:
   0x800-0xBFF is door n - 0x800 (records at $C8:3000 + 4n, target map in bits 0-8); below 0x800 an event, whose map
   changes (commands 18-1B, through its calls and jumps) are its exits. Map object records (people) whose event changes the
   map are exits too.
2. The cannons' flights and Flammie's landings: a landing record ($C6:7780, 3 bytes) names the map; a flight ($C6:7C80, 4
   bytes) the place on the world it ends at.
"""
import json, os, re, struct, sys
from collections import deque, defaultdict

ROMP = sys.argv[1] if __name__ == '__main__' and len(sys.argv) > 1 else os.path.expanduser('~/som-work/rom/som.sfc')
rom = open(ROMP, 'rb').read()
if len(rom) % 0x8000 == 0x200:
    rom = rom[0x200:]
HERE = os.path.dirname(os.path.abspath(__file__))
PROJ = os.path.join(HERE, '..', '..', '..')


def w(o):
    return struct.unpack_from('<H', rom, o)[0]


LEN = {}
for o in range(0x00, 0x10): LEN[o] = 1
for o in range(0x10, 0x30): LEN[o] = 2
for o in (0x30, 0x31, 0x32, 0x33, 0x34, 0x36, 0x37, 0x42, 0x43): LEN[o] = 3
for o in (0x38, 0x3B, 0x3C): LEN[o] = 2
for o in (0x39, 0x3A, 0x48) + tuple(range(0x49, 0x4F)): LEN[o] = 4
for o in (0x35, 0x3D, 0x3E, 0x3F, 0x44, 0x45, 0x46, 0x47, 0x4F): LEN[o] = 1
LEN[0x40] = 5; LEN[0x41] = 5


def op_len(o):
    op = rom[o]
    if op >= 0x50:
        n = 0
        while True:
            c = rom[o + n]
            if c == 0x7D:
                n += 1
                while rom[o + n] != 0x7E: n += 1
                n += 1
            elif c >= 0x50:
                n += 2 if c in (0x57, 0x59, 0x5A, 0x5C) else 1
            else:
                return n
    if op == 0x2D:
        return 4 if rom[o + 1] in (5, 6) or 0x80 <= rom[o + 1] < 0x90 else 2
    return LEN.get(op, 1)


def ev_ops(ev):
    base = 0x090000 if ev < 0x400 else 0x0A0000
    i = ev & 0x3FF
    p = w(base + 2 * i)
    n = w(base + 2 * (i + 1)) if i < 0x3FF else p + 2
    a, out = p, []
    while a < n:
        o = base + a
        ln = op_len(o)
        out.append((rom[o], rom[o + 1:o + ln]))
        a += ln
    return out


def door_map(n):
    return w(0x083000 + 4 * n) & 0x1FF


def ev_dests(ev, seen=None):
    """The maps an event can send the party to (through its calls and jumps), and whether it writes each flag."""
    seen = seen or set()
    if ev in seen or ev >= 0x800:
        return set()
    seen.add(ev)
    out = set()
    for op, a in ev_ops(ev):
        if 0x18 <= op < 0x1C:
            out.add(door_map((op & 3) << 8 | a[0]))
        elif 0x10 <= op < 0x18 or 0x20 <= op < 0x28:
            out |= ev_dests((op & 7) << 8 | a[0], seen)
    return out


def landing_map(n):
    """Where the party stands after landing record n: Flammie's landings and the cannons' alike."""
    return w(0x067780 + 3 * n) & 0x1FF


def flight(n):
    """The landing record the cannons' flight n (command 1D) ends at: the world goes by quarters of 4 x 4 cells."""
    x, y = rom[0x067C82 + 4 * n] >> 4, rom[0x067C83 + 4 * n] >> 4
    return ((y & 12) | x >> 2) * 16 + (y & 3) * 4 + (x & 3)


def ev_flights(ev, seen=None):
    """The maps an event's cannons can send the party to."""
    seen = set() if seen is None else seen
    if ev in seen or ev >= 0x800:
        return set()
    seen.add(ev)
    out = set()
    for op, a in ev_ops(ev):
        if op == 0x1D and 0x20 <= a[0] < 0x40:
            out.add(landing_map(flight(a[0])))
        elif 0x10 <= op < 0x18 or 0x20 <= op < 0x28:
            out |= ev_flights((op & 7) << 8 | a[0], seen)
    return out


def header(m):
    hp = w(0x087000 + 2 * m)
    return rom[0x080000 + hp:0x080000 + hp + 8], hp


def triggers(m):
    """[(trigger value, word)] for the map's trigger cells."""
    a, b = w(0x084000 + 2 * m), w(0x084000 + 2 * (m + 1))
    if not 0 < b - a < 0x400:
        return []
    words = [w(0x080000 + k) for k in range(a, b, 2)]
    hd, _ = header(m)
    first = 1 if hd[3] & 4 else 0
    tbase = 0xC0 - (hd[3] & 3)
    return [(tbase + i - first, x) for i, x in enumerate(words) if i >= first]


def entry(m):
    """The event that starts as the party walks in, or 0."""
    a, b = w(0x084000 + 2 * m), w(0x084000 + 2 * (m + 1))
    x = w(0x080000 + a) & 0xFFF if header(m)[0][3] & 4 and 0 < b - a < 0x400 else 0
    return x if x < 0x800 else 0


def outside(m):
    """Flammie comes to the Drum here."""
    return bool(header(m)[0][4] & 0x80)


def records(m):
    hd, hp = header(m)
    end = w(0x087000 + 2 * (m + 1))
    out = []
    for r, k in enumerate(range(hp + 8, end, 8) if end > hp + 8 else []):
        rec = rom[0x080000 + k:0x080000 + k + 8]
        out.append({'r': r, 'flag': rec[0], 'lo': rec[1] >> 4, 'hi': rec[1] & 15, 'x': rec[2] & 0x7F, 'y': rec[3] & 0x7F,
                    'obj': rec[5], 'ev': (rec[6] | rec[7] << 8) & 0xFFF})
    return out


# the door graph
G = defaultdict(lambda: defaultdict(list))
for m in range(0x1FF):
    for tv, x in triggers(m):
        ds = {door_map(x - 0x800)} if 0x800 <= x < 0xC00 else ev_dests(x) if x < 0x800 else set()
        for d in ds:
            if d != m:
                G[m][d].append(('cell', tv))
    for rec in records(m):
        if rec['ev'] and rec['ev'] < 0x800:
            for d in ev_dests(rec['ev']):
                if d != m:
                    G[m][d].append(('npc', rec['x'], rec['y']))
print('maps with exits: %d, exits: %d' % (len(G), sum(len(v) for v in G.values())))


def route(src, targets):
    """Fewest doors from src to any target: (path of maps) or None."""
    if src in targets:
        return [src]
    prev, q = {src: None}, deque([src])
    while q:
        m = q.popleft()
        for d in G[m]:
            if d in prev:
                continue
            prev[d] = m
            if d in targets:
                path = [d]
                while prev[path[-1]] is not None:
                    path.append(prev[path[-1]])
                return path[::-1]
            q.append(d)
    return None


if __name__ == '__main__':
    MAPS = {int(k, 16): v for k, v in re.findall(r'0x([0-9a-fA-F]+):\s*"([^"]*)"', open(os.path.join(
        PROJ, 'som-link', 'page', 'maps.js')).read())}
    sys.path.insert(0, HERE)
    import hint_steps as HS
    pts = json.load(open(os.path.expanduser('~/som-work/re/story_points.json')))
    bad = 0
    for p in pts:
        fl = bytes.fromhex(p['flags'])
        st = HS.step_of(fl)
        if not st:
            print('%-44s no step' % p['note'][:44]); continue
        r = route(p['map'], set(HS.goal(st, fl)[1]))
        if r is None:
            bad += 1
        print('%-44s %-26s step %2d -> %s' % (p['note'][:44], MAPS.get(p['map'], '?')[:26], st['n'],
              'NO ROUTE' if r is None else ' > '.join(MAPS.get(m, str(m)).split('-')[0][:14] + '(%d)' % m for m in r[:6]) +
              (' ...%d' % len(r) if len(r) > 6 else '')))
    print('points with no route:', bad)
