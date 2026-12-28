#!/usr/bin/env python3
"""skyobj.py [--ws N] [--gfx]: the compass and the Mana Fortress in the sides of the flight's picture (0.71, native/somwide.inc skyObjsIn).

The game drops each piece of the two outside its own 256 px. The core adds the missing ones for the drawing only. What they must look like
comes from the game's own code, in further cores whose ROM is changed in memory only:
 - letters: a stub in padding widens $C1:FE8F's test, and the names' limits go further out. The sky, pixel by pixel, on every frame;
 - the Fortress: $C2:B3D6 puts it 128 px further in, its limits lifted, so what is past the old edge stands inside it. Its pixels, moved back.
With --gfx also what GRAPHICS is told of each pixel. A state kept in mid-flight, and REWIND there: the same pictures again. And beside a core
without WIDESCREEN: the game's memory and its own sprite list stay the same to the byte, turning and landing.
0.70's core (SOM_DRIVE) fails the first two. About 20 seconds. States: states/flammie/ (sky, try_7 over the Upper Land, try_15 over the Pure
Land, where $E3 bit 6 is poked to have the Fortress in the sky)."""
import os, sys, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dualdrive as D
from PIL import Image, ImageChops

A = sys.argv
WS = int(A[A.index('--ws') + 1]) if '--ws' in A else 72
O = {'dual_oc': 'on', 'bsnes_mode7_widescreen': '%dpx' % WS, 'dual_wide': 'on', 'dual_gfx': 'on' if '--gfx' in A else 'off'}
S, F = os.path.expanduser('~/som-work/states/flammie/'), '/dev/shm/skyobj_%d' % os.getpid()
bad = 0
def say(ok, name, text):
    global bad
    bad += not ok; print('ok  ' if ok else 'FAIL', name, text, flush=True)
def drive(**more): d = D.Drive(opts=dict(O, **more)); d.run(60); return d
def pic(d, h=88):
    d.shot_ppm(F)
    with Image.open(F) as i: i = i.convert('RGB'); return i.resize((i.size[0] // 2, i.size[1]), Image.NEAREST).crop((0, 0, i.size[0] // 2, h))
def poke(d, at, b): d.cmd('rompoke %x %s' % (at, ' '.join('%x' % x for x in b)))
with open(D.DRIVE, 'rb') as i: KNOWS = b'skyobj' in i.read()                                    # 0.70's driver has no such command, and would never answer
def info(d): return [int(x) for x in d.cmd('skyobj', True).split('|')[0].split()] if KNOWS else [0] * 4
def packet(d): d.cmd('gfx %s.g' % F, True); return open(F + '.g', 'rb').read()
def compass_rom(d):
    lo, n, lim = 8 + WS, 0x108 + 2 * WS, 0x80 + max(0, -(-(WS - 48) * 2 // 3))
    poke(d, 0xB3600, [0x48, 0x18, 0x69, lo & 255, lo >> 8, 0xC9, n & 255, n >> 8, 0x68, 0x29, 0xFF, 0x00, 0x6B])
    poke(d, 0x1FE8F, [0x22, 0x00, 0x36, 0xCB, 0xB0, 0x43, 0xEA, 0xEA])
    poke(d, 0x1FE22, [lim & 255, 0]); poke(d, 0x1FE27, [-lim & 255, 0xFF])
def fortress_rom(d): poke(d, 0x2B3D7, [0x00]); poke(d, 0x2B3C9, [0xFF, 0x00]); poke(d, 0x2B399, [0xFF, 0x7F])
def put(d, dist, aside=0):                           # the Fortress so far ahead of him, or so much to the left
    t = (d.u16(0xF6) + aside) * 2 * math.pi / 1024; X = int(d.u16(0xFA) - math.sin(t) * dist) & 4095; Y = int(d.u16(0xFC) - math.cos(t) * dist) & 4095
    d.poke(0x128, X & 255, X >> 8); d.poke(0x12A, Y & 255, Y >> 8)
def late(d, there):
    d.load(S + 'try_15_Pure_Land_s1.st'); d.run(2); d.poke(0xE3, d.u8(0xE3) & 0x3F | (0x40 if there else 0)); d.run(4)

def letters():
    a, b = drive(), drive(); compass_rom(b)
    for st in ('sky.st', 'try_7_The_Upper_Land_s3.st'):
        for d in (a, b): d.load(S + st); d.poke(0xE3, d.u8(0xE3) & 0xBF); d.run(3)
        n = off = sides = marks = 0
        for k in range(330):
            for d in (a, b): d.run(1, 'R' if k < 140 else 'L' if k < 310 else '')
            sides += info(a)[2] > 0
            if a.u8(0x105) != 0x4B: continue
            n += 1; off += ImageChops.difference(pic(a), pic(b)).getbbox() is not None
            if '--gfx' in A: marks += packet(a) != packet(b)
        say(n > 280 and sides > 150 and not off, 'compass', '%s, %d a side: %d frames, %d with letters in the sides, %d not as the game places them' % (st, WS, n, sides, off))
        if '--gfx' in A: say(not marks, 'packet', '%s: %d of them told to GRAPHICS otherwise' % (st, marks)); os.remove(F + '.g')
    for d in (a, b): d.close()

def fort(p, q, x0, x1):                              # the pixels of p that aren't q's, in columns x0 to x1
    m = ImageChops.difference(p, q).convert('L').point(lambda v: 255 if v else 0).crop((x0, 0, x1, p.size[1])); bb = m.getbbox(); r = {}
    if bb:
        pm, px = m.load(), p.load()
        for y in range(bb[1], bb[3]):
            for x in range(bb[0], bb[2]):
                if pm[x, y] and not 16 <= y <= 23: r[(x + x0 - WS, y)] = px[x + x0, y]          # not the compass's own lines
    return r
def fortress():
    a, b, c = drive(), drive(), drive(); fortress_rom(b)
    looked = wrong = pixels = out = 0
    for dist in (500, 420, 330, 260, 200, 150, 110):
        for key in 'RL':
            for d in (a, b, c): late(d, d is not c); put(d, dist)
            for k in range(46):
                for d in (a, b, c): d.run(1, key)
                pa, pb, pc = pic(a), pic(b), pic(c); gone = fort(pb, pc, WS, WS + 256)
                g = {(x - 128 if key == 'R' else x + 128, y): v for (x, y), v in gone.items()}
                g = {p: v for p, v in g.items() if -WS <= p[0] < 256 + WS}
                xs = [x for x, _ in g]
                if not g or min(abs(min(xs) - 128), abs(max(xs) - 128)) < 40: continue           # still near the middle: the other core's is cut there
                f = fort(pa, pc, 0, 256 + 2 * WS); looked += 1; pixels += len(g); out += min(xs) < 0 or max(xs) > 255; wrong += f != g
    say(looked > 80 and out > 30 and not wrong, 'fortress', '%d a side: %d looks, %d past the old edge, %d pixels, %d looks not as the game draws it' % (WS, looked, out, pixels, wrong))
    for d in (a, b, c): d.close()

def kept():
    a = drive(dual_rewind='on'); late(a, 1); a.run(20); there = back = 0
    for h in range(0, 256, 8):                       # a heading with letters in the sides, the Fortress beside them
        a.poke(0xF6, h, 0); put(a, 330, 117); a.run(3)
        if KNOWS and all(info(a)[2:]): break
    a.save(F + '.st')
    def play():                                      # nothing held: a button let go right after a load counts a frame earlier or later, on 0.70 too
        nonlocal there; r = []
        for _ in range(40): a.run(1); r.append(pic(a, 224)); there += KNOWS and all(info(a)[2:])
        return r
    one = play()
    for n in range(1, 25): a.cmd('rw 1', True); back += pic(a, 224).tobytes() == one[40 - n].tobytes()
    a.load(F + '.st'); two = play(); os.remove(F + '.st')
    top = [p.crop((0, 0, p.size[0], 60)).tobytes() for p in (one[0], two[0])]                 # the first one's rows 65 to 68, sky, came otherwise before 0.71 too
    same = top[0] == top[1] and all(p.tobytes() == q.tobytes() for p, q in zip(one[1:], two[1:])); moved = len(set(p.tobytes() for p in one))
    say(same and there == 80 and moved > 5, 'a state', 'kept in mid-flight: %s, letters and Fortress in the sides on %d of 80, %d pictures' % ('the same again' if same else 'NOT the same again', there, moved))
    say(back == 24, 'rewind', 'in mid-flight: %d of 24 steps the very picture first played' % back)
    a.close()
def untouched():
    a, t = drive(), drive(dual_wide='off'); frames = mem = lists = 0; fit = [0, 0, 0]
    def state(d): d.dump(F + '.ram'); r = open(F + '.ram', 'rb').read(); return r, d.oam()
    for there, dist in ((0, 0), (1, 300), (1, 90)):
        for d in (a, t): late(d, there); there and put(d, dist)
        for k in range(200):
            b = 'R' if k < 70 else 'L' if k < 150 else 'RB' if k < 175 else ''
            for d in (a, t): d.run(1, b)
            (ra, oa), (rt, ot) = state(a), state(t); frames += 1; mem += ra != rt; lists += oa[64:84] != ot[64:84] or oa[84:] != ot[84:]
            fit[info(a)[0]] += 1
    say(not mem and not lists, 'the game', '%d frames beside no WIDESCREEN: memory not the same on %d, its sprites on %d; the numbers fit on %d (%d of the frame before), nothing up on %d' % (frames, mem, lists, fit[1] + fit[2], fit[2], fit[0]))
    os.remove(F + '.ram')
    for d in (a, t): d.close()

for part in (letters, fortress, kept, untouched): part()
os.path.exists(F) and os.remove(F)
print('all right' if not bad else '%d FAILED' % bad); sys.exit(bad > 0)
