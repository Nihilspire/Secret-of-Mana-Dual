#!/usr/bin/env python3
"""skycheck.py OUT [--ws N] [--gfx]: the sky in flight in the wide picture (0.70, native/somwide.inc skyIn).

The game writes its sky, clouds and horizon, a column at a time as its own 256 px turn onto it. Until 0.69 the wide picture's sides showed
what the ring still held from before: clouds cut off straight at the old edge while turning and after. Now they come from the ROM.
On Flammie, 150 frames to the right and 300 back to the left, and in the opening's flight over the land:
 - the same place in the sky, reached from the other side, is the same picture from edge to edge (0.69's core, by SOM_DRIVE: never);
 - the game's own picture, by a core without WIDESCREEN beside it, is in the wide one to the pixel.
Left out: Flammie, the compass's letters. A sheet of each flight in OUT (game art, local). The states: states/flammie/predrum.st (the Drum
in hand) and states/newgame/m7_3302.st (the opening, 3,302 frames in)."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dualdrive as D
from PIL import Image, ImageChops

A = sys.argv
OUT, WS = A[1], int(A[A.index('--ws') + 1]) if '--ws' in A else 72
OPTS = {'dual_oc': 'on', 'bsnes_mode7_widescreen': '%dpx' % WS, 'dual_gfx': 'on' if '--gfx' in A else 'off'}
os.makedirs(OUT, exist_ok=True)
bad = 0
def say(ok, name, text):
    global bad
    bad += not ok; print('ok  ' if ok else 'FAIL', name, text, flush=True)
def pic(d, k):
    f = '%s/sky_%d_%s.ppm' % (OUT, os.getpid(), k); d.shot_ppm(f)
    with Image.open(f) as i: i.load()
    os.remove(f); return i
def same(a, b): return ImageChops.difference(a, b).getbbox() is None
def sheet(name, rows):
    w, h = rows[0].size; s = Image.new('RGB', (w, len(rows) * (h + 4)), (70, 70, 70))
    for i, r in enumerate(rows): s.paste(r, (0, i * (h + 4)))
    s.save('%s/%s_ws%d.png' % (OUT, name, WS))

wide, tv = D.Drive(opts=dict(OPTS, dual_wide='on')), D.Drive(opts=dict(OPTS, dual_wide='off', dual_gfx='off'))
def fly(name, state, first, turns):
    for d in (wide, tv): d.run(60); d.load(os.path.expanduser('~/som-work/states/' + state)); first(d)
    seen, back, other, off, rows, at, f = {}, 0, 0, 0, [], wide.u16(0xA9), 0
    for n, b in turns:
        for _ in range(n):
            for d in (wide, tv): d.run(1, b)
            f += 1
            if wide.u8(0x105) != 0x4B: continue                   # the flight is over
            a, t = pic(wide, 'w'), pic(tv, 't'); w, h = a.size; o = (w - t.size[0]) // 2; sky = a.crop((0, 2, w, 84))
            if '--gfx' not in A: off += not same(a.crop((o, 2, w - o, 84)), t.crop((0, 2, t.size[0], 84)))
            q = sky.copy(); q.paste((0, 0, 0), (w // 2 - 90, 0, w // 2 + 90, 82)); q.paste((0, 0, 0), (0, 12, w, 28))
            if at in seen: back += 1; other += not same(q, seen[at])
            seen[at] = q; at = wide.u16(0xA9)                     # the picture is drawn with the scroll of the frame before
            if f % 50 == 0: rows.append(sky)
    if b: say(back > 100 and not other, name, 'the same sky from the other side: %d looked at, %d not the same' % (back, other))
    if '--gfx' not in A: say(not off, name, "the game's own picture in the wide one: %d frames, %d not" % (len(seen) + back, off))
    sheet(name, rows)

def off(d): d.run(2, 'B'); d.run(28); d.run(2, 'B'); d.run(850)
fly('flammie', 'flammie/predrum.st', off, ((150, 'R'), (300, 'L')))
fly('opening', 'newgame/m7_3302.st', lambda d: d.run(1), ((380, ''),))
for d in (wide, tv): d.close()
print('all right' if not bad else '%d FAILED' % bad); sys.exit(bad > 0)