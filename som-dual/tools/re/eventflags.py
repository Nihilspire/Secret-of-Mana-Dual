#!/usr/bin/env python3
"""eventflags.py - a static map of the game's event scripts: which event changes which event flag ($7E:CF00 + n), and on
which map it runs. For the "where next" hint (som-link/STORY-FLAGS.md).

    python3 tools/re/eventflags.py [ROM] [OUT.json]     defaults: ~/som-work/rom/som.sfc, ~/som-work/re/eventflags.json

The formats are som-decomp's (github.com/cidwel/som-decomp, docs/cutscene-engine.md): command lengths, the text rule,
the id banks ($C9 below 0x400, $CA above), the map's event list ($C8:4000 + 2*map into $C8:0000) and object records
($C8:7000 + 2*map: an 8-byte header, then 8 bytes a record: +0 flag, +1 min<<4|max, +6/+7 event word). Checked here by
decoding every event to its exact end (2047 of 2048; the other is the empty last one).

Output:
  writes: {"FF": [[event, "set"/"inc"/"dec", value or null, map, guard]]}  guard = [flag, lo, hi] of an IF_FLAG_RANGE
          right before the write, else null. "map" is the map the event runs on (a MAP_CHANGE inside it moves it on).
  tests:  {"FF": [[event, lo, hi, map]]}                                    every IF_FLAG_RANGE on the flag
  npcs:   {"EEE": [[map, record, flag, lo, hi, object]]}                    the map records that start an event, and the
          flag range they exist in
No script text is read out, kept or printed: only ids, flags, values and maps.
"""
import json, os, struct, sys
from collections import defaultdict

ROMP = sys.argv[1] if len(sys.argv) > 1 else os.path.expanduser('~/som-work/rom/som.sfc')
OUT = sys.argv[2] if len(sys.argv) > 2 else os.path.expanduser('~/som-work/re/eventflags.json')
rom = open(ROMP, 'rb').read()
if len(rom) % 0x8000 == 0x200:
    rom = rom[0x200:]


def w(off):
    return struct.unpack_from('<H', rom, off)[0]


def ev_range(ev):
    """(file base of the bank, start, end) of an event script."""
    base = 0x090000 if ev < 0x400 else 0x0A0000
    i = ev & 0x3FF
    p = w(base + 2 * i)
    if ev == 0x3FF:                       # $C9 has no end entry: its last event is one GOTO (or END)
        op = rom[base + p]
        return base, p, p + (2 if 0x10 <= op < 0x18 else 1)
    return base, p, w(base + 2 * (i + 1)) if i < 0x3FF else len(rom) - base


LEN = {}
for o in range(0x00, 0x10): LEN[o] = 1
for o in range(0x10, 0x30): LEN[o] = 2
for o in (0x30, 0x31, 0x32, 0x33, 0x34, 0x36, 0x37, 0x42, 0x43): LEN[o] = 3
LEN[0x35] = 1
for o in (0x38, 0x3B, 0x3C): LEN[o] = 2
for o in (0x39, 0x3A, 0x48) + tuple(range(0x49, 0x4F)): LEN[o] = 4
for o in (0x3D, 0x3E, 0x3F, 0x44, 0x45, 0x46, 0x47, 0x4F): LEN[o] = 1
LEN[0x40] = 5
LEN[0x41] = 5


def op_len(o):
    op = rom[o]
    if op >= 0x50:                        # text: to the first byte < 0x50; 57/59/5A/5C take one byte; 7D..7E is one piece
        n = 0
        while True:
            c = rom[o + n]
            if c == 0x7D:
                n += 1
                while rom[o + n] != 0x7E:
                    n += 1
                n += 1
            elif c >= 0x50:
                n += 2 if c in (0x57, 0x59, 0x5A, 0x5C) else 1
            else:
                return n
    if op == 0x2D:
        a = rom[o + 1]
        return 4 if a in (5, 6) or 0x80 <= a < 0x90 else 2
    return LEN.get(op, 1)


def decode(ev):
    """[(op, operand bytes, length)] (text blocks with no operands) and whether it ends exactly at the next event."""
    base, p, n = ev_range(ev)
    out, a = [], p
    while a < n:
        o = base + a
        ln = op_len(o)
        out.append((rom[o], bytes(rom[o + 1:o + ln]) if rom[o] < 0x50 else b'', ln))
        a += ln
    return out, a == n


def trans_map(t):
    """The map a map transition (door) goes to: $C8:3000 + 4t, bits 0-8."""
    return w(0x083000 + 4 * t) & 0x1FF


roots = defaultdict(set)                  # event -> the maps whose list or records start it
npcs = defaultdict(list)
for m in range(0x1FF):
    a, b = w(0x084000 + 2 * m), w(0x084000 + 2 * (m + 1))
    if 0 < b - a < 0x400:
        for k in range(a, b, 2):
            e = w(0x080000 + k) & 0xFFF
            if e < 0x800:
                roots[e].add(m)
    a, b = w(0x087000 + 2 * m), w(0x087000 + 2 * (m + 1))
    if b > a + 8:
        for r, k in enumerate(range(a + 8, b, 8)):
            rec = rom[0x080000 + k:0x080000 + k + 8]
            e = (rec[6] | rec[7] << 8) & 0xFFF
            if e and e < 0x800:
                roots[e].add(m)
                npcs[e].append([m, r, rec[0], rec[1] >> 4, rec[1] & 15, rec[5]])

dec, exact = {}, 0
for ev in range(0x800):
    try:
        dec[ev], good = decode(ev)
        exact += good
    except IndexError:
        dec[ev] = []
print('events decoded to their exact end: %d of 2048' % exact)

writes, tests, seen = defaultdict(list), defaultdict(list), set()


def walk(ev, m, depth=0):
    if (ev, m) in seen or depth > 12:
        return
    seen.add((ev, m))
    cur, prev = m, None
    for op, args, _ in dec[ev]:
        if op in (0x29, 0x2A, 0x30):
            kind = {0x30: 'set', 0x29: 'inc', 0x2A: 'dec'}[op]
            writes[args[0]].append([ev, kind, args[1] if op == 0x30 else None, cur,
                                    [prev[0], prev[1] >> 4, prev[1] & 15] if prev else None])
        if op == 0x42:                    # IF_FLAG_RANGE: guards the next 2-byte command
            prev = (args[0], args[1])
            tests[args[0]].append([ev, args[1] >> 4, args[1] & 15, cur])
            continue
        if 0x18 <= op < 0x1C:
            cur = trans_map((op & 3) << 8 | args[0])
        if 0x10 <= op < 0x18 or 0x20 <= op < 0x28:
            walk((op & 7) << 8 | args[0], cur, depth + 1)
        prev = None


for ev in sorted(roots):
    for m in sorted(roots[ev]):
        walk(ev, m)
print('events reached from a map: %d (the rest: canned sounds, menus, boss deaths, tile code)' % len({s[0] for s in seen}))
os.makedirs(os.path.dirname(OUT), exist_ok=True)
json.dump({'writes': {'%02X' % f: v for f, v in sorted(writes.items())},
           'tests': {'%02X' % f: v for f, v in sorted(tests.items())},
           'npcs': {'%03X' % e: v for e, v in sorted(npcs.items())}}, open(OUT, 'w'), indent=0)
print('wrote', OUT)
