#!/usr/bin/env python3
"""probe.py - looks for the reel's places before filming: a strip of frames (half width, game pixels) from each state or
warped map, and what is on the screen, so each clip's staging can be chosen by eye.
    python3 tests/sizzle/probe.py states|narrow|boss|fields [NAME ...]
Pictures go to ..\\..\\Renders\\sizzle-0.19 sheets\\probe (game art, kept on this PC)."""
import os, sys
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from dualdrive import Drive, W  # noqa: E402
from warp import warp  # noqa: E402

PROJ = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
OUT = os.path.join(PROJ, 'Renders', 'sizzle-0.19 sheets', 'probe')
os.makedirs(OUT, exist_ok=True)
ROM = open(os.path.join(W, 'rom', 'som.sfc'), 'rb').read()
PPM = '/tmp/som_sizzle_probe.ppm'


def w16(o):
    return ROM[o] | ROM[o + 1] << 8


def shot(d):
    d.cmd('shot ' + PPM); d.sync()
    b = open(PPM, 'rb').read()
    p = b.split(b'\n', 3)
    w, h = map(int, p[1].split())
    return np.frombuffer(p[3][:w * h * 3], np.uint8).reshape(h, w, 3)[:, ::2]


def strip(name, frames):
    h = max(f.shape[0] for f in frames)
    S = Image.new('RGB', (sum(f.shape[1] for f in frames) + 4 * (len(frames) - 1), h))
    x = 0
    for f in frames:
        S.paste(Image.fromarray(f), (x, 0)); x += f.shape[1] + 4
    S.save(os.path.join(OUT, name + '.png'))


def find(st):
    for sub in ('srm', 'opening', 'shop', 'newgame', ''):
        fn = os.path.join(W, 'states', sub, st + '.st')
        if os.path.exists(fn):
            return fn
    return st


def heal(d):
    for k in range(3):
        b = 0xE000 + 0x200 * k
        blk = d.peek(b, 0x188)
        mx = blk[0x184] | blk[0x185] << 8
        if 0 < mx < 10000:
            d.poke(b + 0x182, mx & 255, mx >> 8)


def boss_rec(m):
    """The map's boss record (species 87-127): (flag, lo, hi, species)."""
    hp = w16(0x087000 + 2 * m)
    nxt = w16(0x087000 + 2 * (m + 1))
    o = 0x080000 + hp + 8
    end = 0x080000 + nxt if nxt > hp else o + 8 * 40
    while o + 8 <= end:
        r = ROM[o:o + 8]
        if 87 <= r[5] <= 127:
            return r[0], r[1] >> 4, r[1] & 15, r[5]
        o += 8
    return None


def info(d):
    zp = d.peek(0, 256)
    return 'map %03x ctl %02x ev %02x e4 %02x e6 %02x' % (zp[0xDC] | zp[0xDD] << 8, zp[0xD9], zp[0xD0], zp[0xE4], zp[0xE6])


def main():
    what = sys.argv[1] if len(sys.argv) > 1 else 'states'
    names = sys.argv[2:]
    d = Drive(opts={'dual_oc': 'on', 'dual_wide': 'on', 'dual_allies': 'on'})
    if what == 'states':
        for st in names or ['afterstart', 'fileselect', 'nameentry', 'log3841', 'logend1481', 'm7_3302', 'after_flight',
                            'river_free', 'potos_talk', 'select', 'ul_walk', 'gaia1']:
            d.load(find(st)); d.run(2)
            fr = []
            for i in range(6):
                fr.append(shot(d))
                print(st, i * 90, info(d), flush=True)
                d.run(90)
            strip('st_' + st, fr)
    elif what == 'narrow':
        for m in [int(a, 16) for a in names] or [0x157, 0x164, 0x17F, 0x174, 0x10B, 0x11A, 0x018, 0x033, 0x0A6]:
            d.load(find('16_Mana_Fortress_s1')); d.run(5)
            got = warp(d, m, verbose=False)
            d.run(60)
            fr = [shot(d)]
            d.run(60, 'L'); fr.append(shot(d))
            d.run(60, 'R'); d.run(60, 'R'); fr.append(shot(d))
            print('narrow %03x reached %03x size %dx%d sides %s' % (m, got, d.u16(0xC0), d.u16(0xC2), d.cmd('sides', True)), flush=True)
            strip('narrow_%03x' % m, fr)
    elif what == 'boss':
        for m in [int(a, 16) for a in names] or [0x1E9]:
            rec = boss_rec(m)
            print('boss %03x record %s' % (m, rec), flush=True)
            d.load(find('16_Mana_Fortress_s1')); d.run(5)
            if rec:
                f, lo, hi, sp = rec
                cur = d.u8(0xCF00 + f)
                if not lo <= (cur & 15) <= hi:
                    d.poke(0xCF00 + f, (cur & 0xF0) | lo)
            got = warp(d, m, verbose=False)
            fr = []
            for i in range(10):
                fr.append(shot(d))
                foes = []
                obj = d.peek(0xE600, 0x200 * 12)
                for k in range(12):
                    b = k * 0x200
                    sp, hp, mx = obj[b + 0x180], obj[b + 0x182] | obj[b + 0x183] << 8, obj[b + 0x184] | obj[b + 0x185] << 8
                    if sp < 0xF0 and 0 < hp <= mx < 30000:
                        foes.append((sp, hp, mx))
                print('  %d %s foes %s sides %s' % (i * 60, info(d), foes, d.cmd('sides', True)), flush=True)
                for _ in range(6):
                    heal(d); d.run(10, 'B' if i % 2 else '')
            strip('boss_%03x' % m, fr)
    elif what == 'warpfields':
        for m in [int(a, 16) for a in names]:
            d.load(find('16_Mana_Fortress_s1')); d.run(5)
            got = warp(d, m, verbose=False)
            d.run(30)
            fr = [shot(d)]
            on = []
            for b in ('R', 'D', 'L', 'U'):
                d.run(45, b); heal(d); fr.append(shot(d))
                obj = d.peek(0xE600, 0x200 * 12)
                n = 0
                for k in range(12):
                    o = k * 0x200
                    sp, hp, mx = obj[o + 0x180], obj[o + 0x182] | obj[o + 0x183] << 8, obj[o + 0x184] | obj[o + 0x185] << 8
                    sx = obj[o + 0x20] | obj[o + 0x21] << 8
                    sx = sx - 65536 if sx >= 32768 else sx
                    if sp < 0xF0 and 0 < hp <= mx < 30000 and -72 < sx < 328:
                        n += 1
                on.append(n)
            print('warpfield %03x reached %03x size %dx%d foes on %s sides %s' % (m, got, d.u16(0xC0), d.u16(0xC2), on, d.cmd('sides', True)), flush=True)
            strip('wf_%03x' % m, fr)
    elif what == 'opening':
        d.load(find('afterstart')); d.run(2)
        fr = []
        for i in range(70):
            zp = d.peek(0, 256)
            print('opening %4d map %03x e4 %02x e6 %02x lineio112 %s' % (i * 60, zp[0xDC] | zp[0xDD] << 8, zp[0xE4], zp[0xE6], d.cmd('lineio 112', True)[:60]), flush=True)
            if i % 4 == 0:
                fr.append(shot(d))
            d.run(60)
        for j in range(0, len(fr), 6):
            strip('opening_%02d' % (j // 6), fr[j:j + 6])
    elif what == 'fields':
        for st in names:
            d.load(find(st)); d.run(30)
            fr = [shot(d)]
            for b in ('R', 'D', 'L', 'U'):
                d.run(60, b); fr.append(shot(d))
            print('field', st, info(d), flush=True)
            strip('field_' + st, fr)
    d.close()


if __name__ == '__main__':
    main()
