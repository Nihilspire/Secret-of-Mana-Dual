#!/usr/bin/env python3
"""treecheck.py [--ws N]: the Mana Tree's last scene (map 236) from its first frame to its end, the wide picture beside the 4:3 one.

Its two layers are 336 px wide, layer 2 on a map set to 1920, the camera at x 8: until 0.71 the left side showed the bare backdrop, a
plain strip as wide as the side (somwide.inc ART_LOOPS). And it is the one map that blends sprites with the layer behind them: the game
itself draws the three who stand there see-through, as the beams of light are later. Until 0.71 they were pale for it, and GLOW took them
for magic; now they are drawn solid until the white flash (somwide.inc treeSolid).
 - every 20 frames: the game's own 256 px are the 4:3 picture's to the pixel, and no column of a side is of one colour, unless the whole
   picture is, or it is the white-out's white;
 - GRAPHICS' packet: until the white flash the three are there, solid, and no sprite is seen through; after it the beams are, and nobody's.
About 15 s. SOM_DRIVE picks another core (0.71's fails on three). The state: states/scenes/mana_tree_stairs.st (tethercheck.py makes it)."""
import collections, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from dualdrive import Drive, W

A = sys.argv
WS = int(A[A.index('--ws') + 1]) if '--ws' in A else 48
ON = {'dual_oc': 'on', 'dual_allies': 'on'}
wide = Drive(opts=dict(ON, dual_wide='on', bsnes_mode7_widescreen='%dpx' % WS, dual_gfx='on'))
tv = Drive(opts=dict(ON, dual_wide='off'))
T = '/tmp/treecheck_%d' % os.getpid()


def run(n, b=''):
    for d in (wide, tv): d.run(n, b)


def pic(d, k):
    w, h, px = d.shot_ppm('%s_%s.ppm' % (T, k)); return np.frombuffer(px, np.uint8).reshape(h, w, 3)


def flat(a):                                                # which columns are of one colour, down to the bars
    return (a[:186] == a[:1]).all(axis=(0, 2))


for d in (wide, tv): d.load(os.path.join(W, 'states', 'scenes', 'mana_tree_stairs.st')); d.run(5)
for _ in range(60):
    run(4, 'U')
    if wide.u8(0xD0) and tv.u8(0xD0): break
run(150); run(1, 'R'); run(20); run(1, 'B'); run(30)
looks = other = strips = 0; who = collections.Counter(); first = None
for f in range(7340):
    run(1, 'B' if f % 24 == 12 else 'A' if f % 24 == 0 else '')
    if f % 20 or wide.u16(0xDC) != 236 or f < 240: continue
    a, b = pic(wide, 'w'), pic(tv, 't'); looks += 1; o = 2 * WS
    other += (a[:, o:o + 512] != b).any()
    if flat(b).mean() < .8:
        s = np.concatenate([a[:, :o], a[:, o + 512:]], axis=1); q = flat(s) & ~(s[0] == 255).all(axis=1)
        if q.any(): strips += 1; first = first or f
    if f % 300 == 0 or 6600 < f < 6800:
        wide.cmd('gfx %s.gfx' % T, True); g = np.fromfile(T + '.gfx', dtype=np.uint8); hd = g[:128].view(np.int32); c = g[128:128 + hd[1] * hd[2]]
        for bits, how in ((6, 'solid'), (7, 'seen through')):                       # a sprite's class (somgfx.inc: G_SPRITE << 5, 0x10 see-through)
            for v, n in zip(*np.unique(c[c >> 4 == bits] & 15, return_counts=True)): who['before' if f < 6050 else 'beams', how, 'somebody' if v else 'nobody'] += int(n)
for k in ('_w.ppm', '_t.ppm', '.gfx'):
    if os.path.exists(T + k): os.remove(T + k)
wide.close(); tv.close()
bad = 0
def say(ok, text):
    global bad
    bad += not ok; print('ok  ' if ok else 'FAIL', text)
say(looks > 300 and not other, "the game's own picture in the wide one, %d a side: %d looks, %d not the same" % (WS, looks, other))
say(not strips, 'no strip of one colour in a side: %d looks with one%s' % (strips, ', the first at frame %d' % first if strips else ''))
see = who['before', 'seen through', 'somebody'] + who['before', 'seen through', 'nobody']
say(who['before', 'solid', 'somebody'] > 5000 and not see, 'the three are drawn solid until the white flash: %d pixels, %d seen through' % (who['before', 'solid', 'somebody'], see))
say(who['beams', 'seen through', 'nobody'] > 5000 and not who['beams', 'seen through', 'somebody'], 'the beams of light are seen through and nobody\'s: %d pixels, %d somebody\'s' % (who['beams', 'seen through', 'nobody'], who['beams', 'seen through', 'somebody']))
print('TREE PASS' if not bad else 'TREE: %d FAILED' % bad); sys.exit(bad > 0)
