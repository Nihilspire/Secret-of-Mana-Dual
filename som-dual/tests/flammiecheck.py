#!/usr/bin/env python3
"""flammiecheck.py OUT [--ws N] [--slow] [--gfx] [--maps 69,89 | --all] [--only pickup|land]: Flammie over the field in the wide picture (0.69,
native/somwide.inc flamIn).

He is layer 3 there, fed in a column at a time at the game's own 256-px view, and until 0.68 he was cut off at the old screen's edges.
Three cores play the same scenes frame by frame: with WIDESCREEN, with it and the frontend's drawing off (dual_frame: he is left to the core,
as until 0.68), and without WIDESCREEN (the game's own 256 px). On every frame:
 - the first two's memory is the same, work RAM, video memory and colours (the fix is in the drawing alone);
 - the wide picture, moved back by what it is moved near a map's edge, holds the game's own picture to the pixel, in his rows;
 - every pixel of him that lies in the wide picture shows, by his picture from the ROM's tables, video memory's tiles and the frame's light;
 - he is drawn by the frontend (nothing left to the core; a core from before 0.69, by SOM_DRIVE, doesn't say, and fails on the rest).
Then a state saved in the middle of the scene goes on with the same pictures. The pickup is from states/flammie/predrum.st (the Drum in
hand); the landings from the same, a landing place put into $FA and $FC in flight."""
import os, select, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dualdrive as D
from PIL import Image, ImageDraw, ImageChops

A = sys.argv
arg = lambda k, v=None: A[A.index(k) + 1] if k in A else v
OUT, WS = A[1], int(arg('--ws', 72))
ST = os.path.expanduser('~/som-work/states/flammie/predrum.st')
rom = open(D.ROM, 'rb').read(); w16 = lambda a: rom[a] | rom[a + 1] << 8
OPTS = {'dual_oc': 'off' if '--slow' in A else 'on', 'dual_allies': 'on', 'dual_qol_camera': 'on', 'bsnes_mode7_widescreen': '%dpx' % WS, 'dual_gfx': 'on' if '--gfx' in A else 'off'}
os.makedirs(OUT, exist_ok=True)
TMP = '%s/fl_%d' % (OUT, os.getpid())
bad = 0
def say(ok, name, text):
    global bad
    bad += not ok; print('ok  ' if ok else 'FAIL', name, text, flush=True)

def spots():
    """map: a place in the world where he sets the party down on it, the same for 40 px round it (ROM 0x67600 no landing, 0x67780 where)."""
    o, bank, last = bytearray(512 * 512), 0, 0
    for r in range(512):
        q = w16(0x68000 + 2 * r); at = r * 512; end = at + 512
        if q < last: bank = 0x10000
        last = q; a = 0x60000 + bank + q
        while at < end:
            c = rom[a]; a += 1; n = 1
            if c >= 0xC0: n = (c & 63) + 1; c = rom[a]; a += 1
            while n and at < end: o[at] = c; at += 1; n -= 1
    def lands(x, y):
        t = o[(y >> 3 & 511) * 512 + (x >> 3 & 511)]; cx, cy = x >> 8 & 15, y >> 8 & 15; q = cy & 12 | cx >> 2
        if rom[0x67600 + q * 24 + (t >> 3)] >> (t & 7) & 1 or 0xA0 <= t <= 0xAF: return -1
        return w16(0x67780 + 3 * (q * 16 + (cy & 3) * 4 + (cx & 3))) & 0x1FF
    found = {}
    for y in range(64, 4096, 32):
        for x in range(64, 4096, 32):
            m = lands(x, y)
            if m >= 0 and m not in found and all(lands(x + a, y + b) == m for a in (-40, 0, 40) for b in (-40, 0, 40)): found[m] = (x, y)
    return found

def pic(d, k):
    w, h, rgb = d.shot_ppm(TMP + k + '.ppm'); im = Image.frombytes('RGB', (w, h), rgb)
    return im.resize((w // 2, h), Image.NEAREST) if w > 460 else im

def his(dump, way):
    """His picture, 192 x 96: a colour 0-15 or None, by the tables and the tiles in video memory."""
    v = dump[0x20000:0x30000]; px = [[None] * 192 for _ in range(96)]
    for r in range(12):
        for c in range(24):
            t, n = rom[0x67400 + c + 24 * r], rom[0x67520 + (c >> 1) + 12 * r]; n = n >> 4 if c & 1 else n & 15
            if t & 0x80: continue
            if way == 3: n ^= 4
            for i in range(8):
                a = (0x4000 + (0x100 + t + 0x20) * 8 + (7 - i if n & 8 else i)) * 2
                for j in range(8):
                    b = j if n & 4 else 7 - j; k = v[a] >> b & 1 | (v[a + 1] >> b & 1) << 1
                    if k: px[8 * r + i][8 * c + j] = (n & 3) * 4 + k
    return px

def light(c, l):
    v = [int((c >> s & 31) * 255 / 31 * l / 15 + 0.5) for s in (0, 5, 10)]
    return (v[0] >> 3, v[1] >> 2, v[2] >> 3)               # as the picture's 16 bits hold it

def flam(d):
    """Way, px flown, drawn by the frontend, a wrong column: the driver's answer; from the scene's own memory with a core from before 0.69."""
    if KNOWS: return [int(x) for x in d.cmd('flam', True).split()]
    ph, q, b = d.u8(0x52), d.u8(0x3E), d.bg(2)
    if not 1 <= ph <= 4 or b[1] != 0x5C00: return 0, 0, 0, 0
    late = (b[4] - q + 128 & 255) - 128
    return 1 if ph < 3 else 3, (q + late if ph == 1 else 256 + q + late if ph == 2 else (256 - q if q else 0) - late if ph == 3 else (512 - q if q else 256) - late), 1, 0

def scene(name, w, core, o, frames):
    n = moved = 0; mem, left, mid, holes, sheet = [], [], [], [], []; px = cg = None; mark = None
    for f in range(frames):
        w.run(1); core.run(1); o.run(1)
        way, gone, how, _ = flam(w)
        dw = w.dump(TMP + 'w.bin')
        if dw != core.dump(TMP + 'c.bin'): mem.append(f)
        if not way: continue
        n += 1
        if not how: left.append(f); continue
        P, O = pic(w, 'w'), pic(o, 'o'); gw = P.size[0]; ws = (gw - 256) // 2; s = int(w.cmd('cull', True)); s = 0 if s == -0x8000 else s
        moved += s != 0                                  # the rows he can be in: another row's sprites past a line's limit show in the wide picture only
        x = ImageChops.difference(P.crop((ws - s, 40, ws - s + 256, 180)), O.crop((0, 40, 256, 180))).getbbox()
        if x and (how == 1 or s == 0): mid.append((f, x))
        if how == 1: px = his(dw, way); cg = dw[0x32000:0x32020]; vofs = w.bg(2)[5]
        L = w.line(100); l = L[9] & 15; q = P.load(); short = 0; seen = 0; lit = [light(cg[2 * k] | cg[2 * k + 1] << 8, l) for k in range(16)]
        for r in range(96):
            y = r + 64 - 1 - vofs
            for c in range(192):
                k = px[r][c]
                if k is None: continue
                at = (8 * (c // 8 - 1) - gone + 256 if way == 1 else gone - 8 - 8 * (c // 8)) + c % 8 + ws - s
                if 0 <= at < gw and 0 <= y < 224 and not L[9] & 16:
                    seen += 1; p = q[at, y]; short += (p[0] >> 3, p[1] >> 2, p[2] >> 3) != lit[k]
        if short: holes.append((f, short, seen))
        if mark is None and seen and how == 1 and l > 9: mark = f; w.save(TMP + '.st')
        if f % 3 == 0 and len(sheet) < 28: sheet.append((f, P))
    say(not mem, name, 'memory the same on all %d frames' % frames if not mem else 'memory differs on %s' % mem[:6])
    say(n > 40 and not left, name, '%d frames of him, all drawn here (%d with the picture moved)' % (n, moved) if n > 40 and not left else '%d frames of him, left to the core on %s' % (n, left[:8]))
    say(not mid, name, 'the game\'s own picture in the middle to the pixel' if not mid else 'the middle differs on %d: %s' % (len(mid), mid[:4]))
    say(not holes, name, 'all of him that lies in the picture shows' if not holes else 'not all of him: %d frames %s' % (len(holes), holes[:4]))
    if sheet:
        W, H = sheet[0][1].size; sh = Image.new('RGB', (4 * (W + 4), ((len(sheet) + 3) // 4) * (H + 4)), (60, 60, 60))
        for i, (f, im) in enumerate(sheet): im = im.copy(); ImageDraw.Draw(im).text((4, 4), '%s %d' % (name, f), fill=(255, 255, 0)); sh.paste(im, ((i % 4) * (W + 4), (i // 4) * (H + 4)))
        sh.save('%s/%s_ws%d%s.png' % (OUT, name, WS, '_slow' if '--slow' in A else ''))
    return mark

def again(name, w, start, mark):
    """From the state kept in the scene's middle the same pictures follow as without it."""
    if mark is None: return say(False, name, 'no frame to keep')
    start(w); w.run(mark + 2); want = []                     # the first picture after any state has a few rows of the one before
    for _ in range(12): w.run(1); want.append(pic(w, 'w').tobytes())
    w.load(TMP + '.st'); w.run(1); got = []
    for _ in range(12): w.run(1); got.append(pic(w, 'w').tobytes())
    k = [i for i in range(12) if want[i] != got[i]]
    say(not k, name, 'a state kept in the middle goes on with the same pictures' if not k else 'after a state the pictures differ at %s' % k)

w, c, o = (D.Drive(opts=dict(OPTS, **x)) for x in ({'dual_wide': 'on'}, {'dual_wide': 'on', 'dual_frame': 'off'}, {'dual_wide': 'off'}))
for d in (w, c, o): d.run(60)
w.sync(); w.cmd('flam'); KNOWS = bool(select.select([w.p.stdout], [], [], 5)[0])
if KNOWS: w.p.stdout.readline()
else: print('(a core from before 0.69)')
def drum(d): d.load(ST); d.run(2, 'B'); d.run(28); d.run(2, 'B')
if arg('--only') != 'land':
    def start(d): drum(d); d.run(280)
    for d in (w, c, o): start(d)
    again('pickup', w, start, scene('pickup', w, c, o, 116))
if arg('--only') != 'pickup':
    S = spots(); maps = sorted(S) if '--all' in A else [int(x) for x in arg('--maps', '69,89,115').split(',')]
    for m in maps:
        x, y = S[m]; keep = TMP + '_land.st'
        drum(w)
        for f in range(480):
            w.run(1)
            if 240 < f < 330: w.poke(0xFA, x & 255, x >> 8, y & 255, y >> 8)
        i = 0
        while w.u8(0x105) == 0x4B and i < 700: w.run(1, 'B'); i += 1
        j = 0
        while w.u8(0x52) == 0 and j < 400: w.run(1); j += 1
        if w.u8(0x52) != 1: say(False, 'land_%d' % m, 'he did not come down there'); continue
        w.save(keep)
        def start(d, keep=keep): d.load(keep)
        for d in (w, c, o): start(d)
        again('land_%d' % m, w, start, scene('land_%d' % m, w, c, o, 92))
for d in (w, c, o): d.close()
for x in os.listdir(OUT):
    if x.startswith('fl_%d' % os.getpid()): os.remove('%s/%s' % (OUT, x))
print('FAILED: %d' % bad if bad else 'PASS')
sys.exit(1 if bad else 0)