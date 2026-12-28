#!/usr/bin/env python3
"""GRAPHICS (0.59) and the game: the core's side of the effects changes nothing it shouldn't.
  1. dual_gfx off (every effect off, the default): the picture and all of work memory are an older driver's, byte for byte
     (--old PATH, 0.58's: ~/.cache/som-dual-build/out/host/drive058).
  2. dual_gfx on: the same picture and memory as off.
  3. The packets (native/somgfx.inc) at 72, 40 and 0 a side: their size, the picture's size, only classes that exist, whose a
     pixel is (0.65) on sprites alone, still water's mark (0.66: 0xB1 one wades in, 0x31 a river's) on the rest, the interface found where the game has one.
     Since 0.62 the painted skies: the far view's byte (0x10) on the six maps that have one and nowhere else, a plain
     backdrop's (0) nowhere on those.
  4. What it costs: the time a frame takes on against off.
  5. (0.62) The painted sky's byte waits for the picture: the game changes its map's number up to 1.6 s before the old place has
     faded from the screen, so through a door the far view stays, or stays away, until the picture has been dark.
  6. (0.62) The ring takes nobody out of the effects: with it open over every story save and in the shops, whoever stood on the
     picture is still a sprite there (0.61 made everyone at the front priority interface, the leader in most houses), and the
     ring's icons are interface.
    python3 tests/gfx/gfxcore.py [--old PATH] [--frames N]        about a minute; nothing drawn"""
import argparse, atexit, concurrent.futures as cf, glob, hashlib, os, random, shutil, sys, tempfile, threading, time
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, '..'))
import dualdrive, warp  # noqa: E402
tempfile.tempdir = tempfile.mkdtemp(prefix='gfxcore'); atexit.register(shutil.rmtree, tempfile.tempdir, True)   # every work folder of the run in one, gone at its end: /tmp is memory in WSL
FAR = (0x03E, 0x040, 0x064, 0x06E, 0x096, 0x0B4)
S = os.path.expanduser('~/som-work/states/'); NEW = dualdrive.DRIVE; LOCK = threading.Lock()
ap = argparse.ArgumentParser(); ap.add_argument('--old', default=os.path.join(os.path.dirname(NEW), 'drive058')); ap.add_argument('--frames', type=int, default=300)
A = ap.parse_args(); fails = []; checks = rung = 0


def drive(exe, tag, ws=72, **o):
    with LOCK:
        dualdrive.DRIVE = exe
        d = dualdrive.Drive(opts=dict({'dual_wide': 'on' if ws else 'off', 'bsnes_mode7_widescreen': '%dpx' % ws, 'dual_oc': 'on'}, **o), savedir=tempfile.mkdtemp(prefix='gfxcore'))
    d.tag = tag; return d


STATES = sorted(glob.glob(S + 'srm/*_s1.st') + glob.glob(S + 'srm/*_s3.st'))[::4] + [S + x for x in (
    'opening/op_way_10-3.st', 'potos_talk.st', 'select.st', 'flammie/predrum.st', 'ending/beast.st', 'ending/last.st', 'shop/neko_buy_item.st', 'scenes/mana_tree_stairs.st')]


def play(st):
    n = os.path.basename(st)[:-3]; seed = sum(map(ord, n)); out = []; t = tempfile.mkdtemp(prefix='gfxcore')
    ds = [drive(NEW, 'off'), drive(NEW, 'on', dual_gfx='on')] + ([drive(A.old, 'old')] if os.path.exists(A.old) else [])
    try:
        rows = []
        for d in ds:
            rnd = random.Random(seed); d.run(2); d.load(st); r = []
            for i in range(A.frames // 20):
                d.run(20, rnd.choice(['U', 'D', 'L', 'R', 'B', 'UB', 'LB', 'Y', '', 'A']))
                f = os.path.join(t, d.tag)
                w, h, px = d.shot_ppm(f); r.append((w, h, hashlib.md5(px).hexdigest(), hashlib.md5(d.dump(f)).hexdigest()))
            rows.append(r)
        for d, r in list(zip(ds, rows))[1:]:
            bad = [i for i in range(len(r)) if r[i] != rows[0][i]]
            out.append((not bad, '%s: %s against off, %d of %d samples differ' % (n, d.tag, len(bad), len(r))))
    finally:
        for d in ds: d.close()
    return out


def packets(ws):
    out = []; t = tempfile.mkdtemp(prefix='gfxcore'); d = drive(NEW, 'p', ws, dual_gfx='on')
    try:
        d.run(2)
        for st in STATES:
            d.load(st); d.run(8); f = os.path.join(t, 'p'); d.cmd('gfx ' + f, True)
            b = open(f, 'rb').read(); h = np.frombuffer(b[:128], np.int32); w, ht = int(h[1]), int(h[2]); n = os.path.basename(st)
            m = np.frombuffer(b[128:128 + w * ht], np.uint8); ok = h[0] == 0x31474D53 and w == 256 + 2 * ws and ht == 224 and len(b) == 128 + w * ht + 2 * w * 2 * ht + 4 * (int(h[3]) >> 24 & 7) and (m >> 5).max() <= 5 and not (m[(m >> 5 != 3) & (m != 0xB1) & (m != 0x31)] & 15).any()
            out.append((bool(ok), 'packet %d a side, %s: %dx%d, %d bytes' % (ws, n, w, ht, len(b))))
            if h[3] & 1:
                ui = (m >> 5 == 4).reshape(ht, w); foot = ui[190:].mean()
                out.append((foot > .05, 'packet %d a side, %s: the HUD at the foot is interface (%.0f%%)' % (ws, n, foot * 100)))
            far, back = float((m == 0x10).mean()), float((m == 0).mean())
            out.append((not (back if h[4] in FAR else far), 'packet %d a side, %s: a painted sky only where there is one (map %03x: far view %.2f, plain backdrop %.2f)' % (ws, n, h[4], far, back)))
        for mp, least in ((0x064, .05), (0x06E, .25)):                # the castle's high walk and the Lighthouse, by a door from the inn
            d.load(S + 'srm/1_Potos_s1.st'); d.run(5); got = warp.warp(d, mp, verbose=False); f = os.path.join(t, 'p'); d.cmd('gfx ' + f, True)
            b = open(f, 'rb').read(); h = np.frombuffer(b[:128], np.int32); m = np.frombuffer(b[128:128 + int(h[1]) * int(h[2])], np.uint8); far = float((m == 0x10).mean())
            out.append((got == mp and far > least and not (m == 0).any(), 'packet %d a side, map %03x (%03x): the sky is a far view (%.2f)' % (ws, mp, got & 0xFFF, far)))
    finally: d.close()
    return out


def waits(way):
    """5: a door from the inn into a painted sky's map, or from there back to the inn, frame by frame."""
    a, b = way; out = []; t = tempfile.mkdtemp(prefix='gfxcore'); d = drive(NEW, 'w', 72, dual_gfx='on'); f = os.path.join(t, 'p'); F = []

    def look():
        d.cmd('gfx ' + f, True); p = open(f, 'rb').read(); h = np.frombuffer(p[:128], np.int32); m = np.frombuffer(p[128:128 + int(h[1]) * int(h[2])], np.uint8)
        F.append((int(h[4]), int(h[9]), float((m == 0x10).mean())))
    try:
        d.run(2); d.load(S + 'srm/1_Potos_s1.st'); d.run(5)
        if a != 0x103: warp.warp(d, a, verbose=False)
        look(); got = warp.warp(d, b, verbose=False, each=look); n = '%03x to %03x' % (a, b)
        go = next((i for i in range(1, len(F)) if F[i][0] != F[i - 1][0]), 0); dark = next((i for i in range(go, len(F)) if not F[i][1]), 0)
        out.append((got == b and dark > go > 0, '%s: the door taken (%03x), the map number %d frames before the dark' % (n, got & 0xFFF, dark - go)))
        far = [q[2] for q in F]; was, then, old = far[go - 1], far[-1], far[go:dark] or [0]
        out.append((max(abs(q - was) for q in old) < max(.03, was / 2) and (was > .04) == (a in FAR), '%s: the far view of the old place until the dark (%.2f, then %.2f to %.2f)' % (n, was, min(old), max(old))))
        out.append(((then > .04) == (b in FAR), '%s: the new place has its own (%.2f)' % (n, then)))
    finally: d.close()
    return out


def rings(L):
    """6: the ring opened over saved states."""
    out = []; t = tempfile.mkdtemp(prefix='gfxcore'); d = drive(NEW, 'r', 72, dual_gfx='on'); f = os.path.join(t, 'p')

    def look():
        d.cmd('gfx ' + f, True); p = open(f, 'rb').read(); h = np.frombuffer(p[:128], np.int32); w, ht = int(h[1]), int(h[2])
        return (np.frombuffer(p[128:128 + w * ht], np.uint8) >> 5).reshape(ht, w)
    try:
        d.run(2)
        for st in L:
            n = os.path.relpath(st, S)[:-3]; shop = 'shop/' in st; d.load(st); d.run(12); was = look()
            if not shop: d.run(2, 'Y')
            d.run(40)
            if d.u8(0x7D) != 1: continue
            now = look(); w = was.shape[1]; shift = int(d.cmd('hpbars', True).split()[1]); icon = np.zeros(now.shape, bool); field = np.zeros(now.shape, bool); field[24:180, 72:w - 72] = True
            for o in [tuple(map(int, s.split(','))) for s in d.cmd('oam', True).split()][:64]:
                x, y = (o[0] - 512 if o[0] > 352 else o[0]) + 72 - shift, o[1] - 256 if o[1] > 239 else o[1]
                if y < 224: icon[max(0, y - 1):max(0, y + 17), max(0, x):max(0, x + 16)] = True
            k = int((now[icon & field] == 4).sum()); out.append((k > 60, 'ring, %s: its icons are interface (%d pixels)' % (n, k)))
            if shop: continue                                     # a shop is saved with its ring open: nothing to compare with
            who = (was == 3) & field & ~icon; k = int((now[who] == 4).sum()); out.append((k <= .02 * who.sum(), 'ring, %s: nobody is interface with it open (%d of %d pixels)' % (n, k, who.sum())))
    finally: d.close()
    return out


def cost():
    r = {}
    for tag in ('off', 'on'):
        d = drive(NEW, tag, dual_gfx=tag); d.run(2); d.load(S + 'srm/7_The_Upper_Land_s3.st'); d.run(60); d.sync(); best = 9
        for i in range(5):
            t = time.time(); d.run(300); d.sync(); best = min(best, (time.time() - t) / 300 * 1000)
        r[tag] = best; d.close()
    print('a frame: %.3f ms off, %.3f ms on (this PC)' % (r['off'], r['on']))


t0 = time.time()
if not os.path.exists(A.old): print('no older driver at', A.old, '- 1 not run')
with cf.ThreadPoolExecutor(int(os.environ.get('JOBS', '4'))) as ex:      # up to three drivers a job, 330 to 400 MB each
    RING = sorted(glob.glob(S + 'srm/*.st')) + sorted(glob.glob(S + 'shop/*.st')); DOORS = [w for m in (0x03E, 0x06E, 0x096) for w in ((0x103, m), (m, 0x103))]
    for res in list(ex.map(play, STATES)) + list(ex.map(packets, (72, 40, 0))) + list(ex.map(waits, DOORS)) + list(ex.map(rings, [RING[i::4] for i in range(4)])):
        for ok, what in res:
            checks += 1; rung += 'icons' in what
            if not ok: fails.append(what)
cost()
for f in fails: print('FAIL', f)
print('the ring looked at %d times' % rung)
if rung < 60: fails.append('the ring seen too few times')
print('%d checks over %d states, %d failed, %.0f s' % (checks, len(STATES), len(fails), time.time() - t0))
sys.exit(1 if fails else 0)