#!/usr/bin/env python3
"""The field's BG tiles from the ROM, in Python: the same decode as the Link page's rom.js (bgTiles, animate), for checking
it and for reading more of the game. RAM-MAP.md, "The field's tiles", has the routines.

    python3 tools/re/bgtiles.py ROM MAP              the records of MAP's graphics set (where each lands in video memory)
    python3 tools/re/bgtiles.py --check [STATE ...]  (WSL, the desktop driver) the decode with the animation from WRAM
                                                     against video memory at every test state, three times 7 frames apart

What --check found (Dec 2, 41 states): tiles 0-$35F equal video memory everywhere; the animated ones (the strip $360-$37F,
and the tile slots such as Elinee's castle's torches) equal it but for a slot now and then that WRAM has moved on and the
NMI hasn't copied yet (at most two slots, 6 tiles).
"""
import glob, os, sys


def u16(r, o):
    return r[o] | r[o + 1] << 8


def bg_tiles(rom, mp, trace=None):
    """Video memory's first 0x8000 bytes as $C1:F403 loads them for map mp (F5CE, then F413). Returns (bytes, set, end)."""
    hdr = 0x080000 + u16(rom, 0x087000 + 2 * mp)
    gset = rom[hdr]
    v = bytearray(0x8000)
    x = rom[0x080400 + gset] * 2                      # F5CE: the whole byte indexes the table
    for k in range(8):
        b = rom[0x080441 + x + k] & 0x3F
        src = 0x1C0000 + ((b * 2 | 0x80) << 8)
        v[0x6C00 + k * 0x80:0x6C00 + k * 0x80 + 0x80] = rom[src:src + 0x80]
    s = gset & 0x3F                                   # F413
    p = 0x0C0000 + u16(rom, 0x0CE27E + 2 * s)
    ln = (u16(rom, 0x0CE280 + 2 * s) - u16(rom, 0x0CE27E + 2 * s)) & 0xFFFF

    def pool(X):
        return u16(rom, 0x0CE270 + X), (rom[0x0CE272 + X] | 0xC0) & 0xFF

    d, y = 0, 0

    def put(b):
        nonlocal d
        if d < 0x8000:
            v[d] = b
        d += 1

    while y < ln:
        w = u16(rom, p + y); n = rom[p + y + 2] + 1; y += 3
        t = (w >> 8) & 0xE0; idx = w & 0x1FFF
        if trace is not None:
            trace.append((d, t, idx, n))
        if t < 0x80:                                  # 2bpp, planes 2 and 3 filled; the address's carry lost (PHP/PLP)
            f2 = 0xFF if t & 0x40 else 0; f3 = 0xFF if t & 0x20 else 0
            a, bank = pool(0)
            off = idx << 4
            lo = (off + a) & 0xFFFF; bank = (bank + (off >> 16)) & 0xFF
            for _ in range(n):
                for _ in range(16):
                    put(rom[((bank - 0xC0) << 16 | lo) & 0x1FFFFF])
                    lo += 1
                    if lo > 0xFFFF:
                        lo = 0; bank += 1
                for _ in range(8):
                    put(f2); put(f3)
        elif t < 0xC0:                                # 3bpp, plane 3 filled
            f3 = 0xFF if t & 0x20 else 0
            a, bank = pool(3)
            src = ((bank - 0xC0) << 16) + a + idx * 24
            for _ in range(n):
                for _ in range(16):
                    put(rom[src & 0x1FFFFF]); src += 1
                for _ in range(8):
                    put(rom[src & 0x1FFFFF]); put(f3); src += 1
        else:                                         # 4bpp by DMA: 32-byte units ($C0) or 64 ($E0)
            unit = 32 if t == 0xC0 else 64
            a, bank = pool(6 if t == 0xC0 else 9)
            src = ((bank - 0xC0) << 16) + a + idx * unit
            for i in range(n * unit):
                put(rom[(src + i) & 0x1FFFFF])
    return v, gset, d


PING = [0, 1, 2, 3, 2, 1]


def anim_len(t):
    return 0 if t in (2, 3, 0xA, 0xB, 0xD) else 0x20 if t in (0, 1, 6, 7) else 0x40


def animate(rom, wr, v):
    """The animated tiles as they stand, from WRAM (wr: 0x20000 bytes): the strip's slots ($7F:8000) and the tile slots
    ($7F:8200). Returns a note of each slot."""
    info = []
    if wr[0x90] & 0x40:
        for k in range(8):
            e = 0x18000 + 8 * k
            if not wr[e + 3] & 0x80:
                continue
            mode = wr[e]; base = u16(wr, e + 2); dest = u16(wr, e + 4) * 2 & 0xFFFF
            ph = PING[(wr[e + 1] + 5) % 6] * 0x80 if mode & 0xC0 == 0x40 else u16(wr, e + 6)
            src = 0x1C0000 + ((base + ph) & 0xFFFF)
            if dest + 0x80 <= 0x8000:
                v[dest:dest + 0x80] = rom[src:src + 0x80]
            info.append('strip%d %02x $DC:%04x>%04x' % (k, mode, (base + ph) & 0xFFFF, dest // 2))
    for i in range(wr[0x9A] & 0x0F):
        e = 0x18200 + 16 * i
        n = anim_len(wr[e + 1])
        if not n:
            continue
        src = 0x10000 + ((u16(wr, e + 2) + u16(wr, e + 4)) & 0xFFFF)
        dest = u16(wr, e + 6) * 2 & 0xFFFF
        if dest + n <= 0x8000:
            v[dest:dest + n] = wr[src:src + n]
        info.append('slot%d %x $7F:%04x>%04x' % (i, wr[e + 1], src & 0xFFFF, dest // 2))
    return ' '.join(info)


def check(names):
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'tests'))
    from dualdrive import Drive, W
    rom = open(os.path.join(W, 'rom', 'som.sfc'), 'rb').read()
    states = sorted(glob.glob(os.path.join(W, 'states', 'srm', '*_s[13].st'))) + sorted(glob.glob(os.path.join(W, 'states', 'opening', '*.st')))
    if names:
        states = [s for s in states if any(a in s for a in names)]
    d = Drive(opts={'dual_wide': 'off', 'dual_oc': 'on'})
    worst = 0
    for st in states:
        d.load(st); d.run(30)
        mp = d.u16(0xDC)
        if mp in (0, 8):
            print('%-28s map %3d skip' % (os.path.basename(st), mp)); continue
        for _ in range(3):
            dump = d.dump('/tmp/bgtiles.bin')
            v, gset, end = bg_tiles(rom, mp)
            plain = [t for t in range(0x380) if v[t * 32:t * 32 + 32] != dump[0x20000 + t * 32:0x20000 + t * 32 + 32]]
            info = animate(rom, dump[:0x20000], v)
            bad = [t for t in range(0x380) if v[t * 32:t * 32 + 32] != dump[0x20000 + t * 32:0x20000 + t * 32 + 32]]
            worst = max(worst, len(bad))
            print('%-28s map %3d set %02x  without the animation %3d tiles differ, with it %d %s' % (
                os.path.basename(st), mp, gset, len(plain), len(bad), ' '.join('%03x' % t for t in bad)), flush=True)
            d.run(7)
    d.close()
    print('at most %d tiles differ' % worst)


if __name__ == '__main__':
    if sys.argv[1:2] == ['--check']:
        check(sys.argv[2:])
    else:
        rom = open(sys.argv[1], 'rb').read()
        tr = []
        v, gset, end = bg_tiles(rom, int(sys.argv[2], 0), tr)
        print('map %s: graphics set %02x, the records end at video memory byte %05x' % (sys.argv[2], gset, end))
        for (d, t, idx, n) in tr:
            kind = '2bpp' if t < 0x80 else '3bpp' if t < 0xC0 else '4bpp/32' if t == 0xC0 else '4bpp/64'
            print('  byte %05x (tile %03x)  %-7s first %04x  count %d' % (d, d // 32, kind, idx, n))
