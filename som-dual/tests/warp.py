#!/usr/bin/env python3
"""Reach any map on the desktop driver, for tests and renders. From a state in the Potos inn (map 0x103, the
`1_Potos_s1` state), the inn's exit doors are pointed, in the ROM in memory (the driver's `rompoke`, tests only), at a
door record that leads into the map wanted. The party is stood on an exit, and the game does the rest: its own
transition, arrival and camera. The doors are put back afterwards.
    from warp import warp; warp(drive, 0x157)          python3 tests/warp.py 157 174 ...  (prints what was reached)
How: door records at 0x083000 + 4n (target map in byte 0 and bit 0 of byte 1, arrival tile, transition); trigger lists at
0x084000 + 2 x map in bank $C8 (after the entry event when the header's byte 3 bit 2 is set; 0x800-0xBFF = door n - 0x800);
trigger tiles are the map cells from the header's trigger base (0xC0 - byte 3 & 3) up, in either layer's map.
Checked: nine maps reached, among them 0x157, 0x164, 0x17F, 0x174, 0x10B, 0x11A, 0x1E9, 0x033, 0x018.
"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from dualdrive import Drive, W  # noqa: E402

ROM = open(os.path.join(W, 'rom', 'som.sfc'), 'rb').read()


def w16(o):
    return ROM[o] | ROM[o + 1] << 8


def door(n):
    o = 0x083000 + 4 * n
    b = ROM[o:o + 4]
    return {'n': n, 'map': b[0] | (b[1] & 1) << 8, 'x': b[1] >> 1, 'y': b[2] >> 1, 'layer2': b[2] & 1, 'kind': b[3], 'raw': bytes(b)}


def doors_into(m):
    return [door(n) for n in range(0x400) if door(n)['map'] == m]


def trigger_doors(m):
    tp, tn = w16(0x084000 + 2 * m), w16(0x084000 + 2 * (m + 1))
    if tn <= tp or tn - tp > 512:
        tn = tp + 64
    words = [w16(0x080000 + tp + 2 * i) for i in range((tn - tp) // 2)]
    return sorted(set(w - 0x800 for w in words if 0x800 <= w < 0xC00))


def warp(d, m, pick=0, settle=240, verbose=True, each=None, cell=None):
    """To map m from where the party stands (a place with an exit door). Returns the map reached, or < 0. each: called after
    every single frame of the way. cell: the square (x, y) to arrive on, in place of the door's own."""
    into = doors_into(m)
    if not into:
        return -1
    tgt = into[min(pick, len(into) - 1)]; raw = bytearray(tgt['raw'])
    if cell: raw[1], raw[2] = cell[0] << 1 | raw[1] & 1, cell[1] << 1 | raw[2] & 1
    here = d.u16(0xDC)
    exits = trigger_doors(here)
    for n in exits:
        d.cmd('rompoke %x %s' % (0x083000 + 4 * n, ' '.join('%02x' % v for v in raw)))
    hp = w16(0x087000 + 2 * here)
    tbase = 0xC0 - (ROM[0x080000 + hp + 3] & 3)
    hx, hy = d.u16(0xE002), d.u16(0xE004)
    cells = []
    for n in (0, 1):
        base = 0x10000 + d.u16(0xC8 + 2 * n)
        mw, mh = d.u16(0xC0 + 4 * n) >> 4, d.u16(0xC2 + 4 * n) >> 4
        grid = d.peek(base, 128 * mh)
        cells += [(x, y) for y in range(mh) for x in range(mw) if grid[y * 128 + x] >= tbase]
    if not cells:
        return -2
    cx, cy = min(cells, key=lambda c: (c[0] * 16 + 8 - hx) ** 2 + (c[1] * 16 + 8 - hy) ** 2)
    if verbose:
        print('  warp to %03x via door %03x (arrive %d,%d kind %02x); exits %s; stand on cell %d,%d' % (
            m, tgt['n'], tgt['x'], tgt['y'], tgt['kind'], [hex(n) for n in exits], cx, cy))
    for k in range(3):
        b = 0xE000 + k * 0x200
        x, y = cx * 16 + 8, cy * 16 + 8
        d.poke(b + 2, x & 255, x >> 8, y & 255, y >> 8)
    if each:
        for i in range(4 + settle): d.run(1, 'D' if i < 4 else ''); each()
    else: d.run(4, 'D'); d.run(settle)
    for n in exits:
        d.cmd('rompoke %x %s' % (0x083000 + 4 * n, ' '.join('%02x' % v for v in door(n)['raw'])))
    return d.u16(0xDC)


if __name__ == '__main__':
    for m in [int(a, 16) for a in sys.argv[1:]] or [0x157]:
        d = Drive(opts={'dual_wide': 'on', 'dual_oc': 'on'})
        d.load(os.path.join(W, 'states', 'srm', '1_Potos_s1.st')); d.run(5)
        got = warp(d, m)
        print('map %03x -> reached %03x  size %dx%d  sides %s  wideinfo %s' % (
            m, got, d.u16(0xC0), d.u16(0xC2), d.cmd('sides', True), d.cmd('wideinfo', True)))
        d.close()
