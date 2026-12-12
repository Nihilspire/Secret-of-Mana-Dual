#!/usr/bin/env python3
"""ALLIES KEEP UP in the game's scenes (Dual 0.44): the tether is the game's own while the game holds control.

A tester on 0.43: "Ran into one graphical glitch during a cutscene at the end of pure land, but it corrected itself and
didn't block me. Most of the screen was just a solid color during part of a cutscene", then "its a cutscene when meeting
the mana tree". The scene (event 0x5F8, map 0x0EC) pans the camera up, and the game's tether ($C0:D9AE / $DA34) is what
stops the pan with the party still in the picture. With the tether's STZs NOPed through the scene (0.1-0.43), the pan ran
on into the empty sunset sky for about a minute of the dialogue. Snes9x, and this core with ALLIES KEEP UP off, keep the
party in view.

From 15_Pure_Land_s1 (map 0x0EB) the party is set down three cells under the Mana Tree's trigger (cells 21-22, 7) and
walks up into it, answers No to the save question, and the scene plays to its end (back on map 0x0C6), A and B pressed
in turn. Two drivers in lockstep, ALLIES KEEP UP on and off, WIDESCREEN 72 px a side and NO SLOWDOWN on as the app:
  1. the camera ($A8/$AA, BG1's x and y) on within 16 px of off's at every frame of the scene;
  2. the scene ends (map 0x0C6) within 60 frames of off's;
  3. never more than half the picture the sky's colour (the white flashes are the game's own and allowed);
  4. the tether out (NOPs) while walking, the game's own in the scene, out again the frame $D9 is freed (by hand: the
     game keeps the party at the trunk longer than the test waits).
On the 0.43 core (the tether out all through) the scene was mostly sky from about frame 1,600 to 7,450 (the commonest
colour 0.95 of the picture at 1,700): 3 fails there.
    python3 tests/tethercheck.py [OUT]     (about 4 minutes; OUT gets a picture every 600 frames, game art: ..\\Renders)
"""
import collections, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from dualdrive import Drive, W  # noqa: E402

OUT = sys.argv[1] if len(sys.argv) > 1 else None
if OUT:
    os.makedirs(OUT, exist_ok=True)
fails = []


def check(ok, what):
    print(('ok   ' if ok else 'FAIL ') + what)
    if not ok:
        fails.append(what)


OPTS = {'dual_wide': 'on', 'bsnes_mode7_widescreen': '72px', 'dual_oc': 'on'}
START = os.path.join(W, 'states', 'scenes', 'mana_tree_stairs.st')
if not os.path.exists(START):
    os.makedirs(os.path.dirname(START), exist_ok=True)
    d = Drive(opts=dict(OPTS, dual_allies='on'))
    d.cmd('load ' + os.path.join(W, 'states', 'srm', '15_Pure_Land_s1.st')); d.run(5)
    assert d.u16(0xDC) == 0xEB, 'not the Pure Land'
    x, y = 21 * 16 + 16, 10 * 16 + 8
    for k in range(3):
        d.poke(0xE000 + k * 0x200 + 2, x & 255, x >> 8, y & 255, y >> 8)
    d.run(150)
    d.cmd('save ' + START); d.sync(); d.close()
    print('made', START)

runs = {}
for name, allies in (('on', 'on'), ('off', 'off')):
    runs[name] = Drive(opts=dict(OPTS, dual_allies=allies))
    runs[name].cmd('load ' + START); runs[name].run(5)


def both(n, b=''):
    for d in runs.values():
        d.run(n, b)


# up the temple's stairs into the trigger, then No
for s in range(60):
    both(4, 'U')
    if all(d.u8(0xD0) for d in runs.values()):
        break
tether_walk = int(runs['on'].cmd('allies', True).split()[1])
both(150); both(1, 'R'); both(20); both(1, 'B'); both(30)
check(all(d.u8(0xD0) for d in runs.values()), 'the save question answered No, the scene on (d0 %s)'
      % ' '.join('%02x' % d.u8(0xD0) for d in runs.values()))

rec = {k: {'end': None, 'sky': 0, 'tether': collections.Counter()} for k in runs}
SKY = bytes.fromhex('ee795a')
camdiff, camframes = 0, 0


def sgn(v):
    return v - 0x10000 if v > 0x7FFF else v


for f in range(9000):
    both(1, 'B' if f % 24 == 12 else 'A' if f % 24 == 0 else '')
    cams = {}
    for k, d in runs.items():
        r = rec[k]
        m = d.u16(0xDC)
        if r['end'] is None and m == 0xC6:
            r['end'] = f
        if m == 0xEC:
            cams[k] = (d.u16(0xA8), d.u16(0xAA))
            if k == 'on':
                r['tether'][('scene', int(d.cmd('allies', True).split()[1]))] += 1
        if f % 30 == 0 and m == 0xEC:
            tmp = os.path.join('/tmp', 'tether_%s.ppm' % k)
            w, h, px = d.shot_ppm(tmp)
            c = collections.Counter(px[i:i + 3] for i in range(0, len(px), 3 * 7))
            share = c[SKY] / sum(c.values())
            if share > 0.5:
                r['sky'] += 1
            if OUT and f % 600 == 0:
                d.shot(os.path.join(OUT, '%s_%05d.png' % (k, f)), 1, 2)
    if len(cams) == 2:
        camframes += 1
        camdiff = max(camdiff, abs(sgn((cams['on'][0] - cams['off'][0]) & 0xFFFF)), abs(sgn((cams['on'][1] - cams['off'][1]) & 0xFFFF)))
    if all(r['end'] is not None for r in rec.values()) and f > max(r['end'] for r in rec.values()) + 240:
        break
# 4c: the game hands control back. After the tree the game holds the party at its trunk (map 0x0C6) for longer than
# this test waits (6,000 frames seen), and the doors and talks tried don't hand it back soon either (warp.py's doors keep
# $D9 free; potos_talk.st's question loops), so $D9 is freed by hand: the next frame the tether is out again
d = runs['on']
held = int(d.cmd('allies', True).split()[1])
d.poke(0xD9, d.u8(0xD9) & 0x7F); d.poke(0xD0, 0); d.run(1)
after = int(d.cmd('allies', True).split()[1])
ctl = d.u8(0xD9)
for d in runs.values():
    d.close()
door = {(True, 0): held == 0}

on, off = rec['on'], rec['off']
print('camera: at most %d px apart over %d frames; end: on %s off %s; sky frames: on %d off %d; the tether in the scene (on): %s'
      % (camdiff, camframes, on['end'], off['end'], on['sky'], off['sky'], dict(on['tether'])))
check(camframes > 5000 and camdiff <= 16,
      '1. the camera in the scene as with ALLIES KEEP UP off (at most %d px apart, %d frames)' % (camdiff, camframes))
check(on['end'] is not None and off['end'] is not None and abs(on['end'] - off['end']) <= 60,
      '2. the scene ends as with it off (frame %s, %s)' % (on['end'], off['end']))
check(on['sky'] == 0 and off['sky'] == 0, '3. never half the picture empty sky (%d, %d samples)' % (on['sky'], off['sky']))
check(tether_walk == 1, '4a. the tether out while walking up the stairs')
check(on['tether'][('scene', 0)] > 0.9 * sum(on['tether'].values()),
      '4b. the game\'s own tether through the scene (%s)' % dict(on['tether']))
check(door[(True, 0)] and after == 1,
      '4c. the game\'s own at the scene\'s end, out again the frame $D9 is free (tether %d, $D9 %02x after)' % (after, ctl))
print('TETHER', 'FAIL: %d' % len(fails) if fails else 'PASS')
sys.exit(1 if fails else 0)
