#!/usr/bin/env python3
"""The launcher's scene (../som-link/page/scene.js: the Dual's launcher and, since Link 0.18, the Link's start screen) held
to what a SNES could show. The user asked for it to stay "within the
SNES limits of pixels". In headless Chromium, at the menu's sizes (224 lines; wider, 4:3, and portrait) and at moments
across its loops, this checks:
  - every palette has at most 15 colours (and a clear one), every entry 5 bits a channel;
  - every pixel drawn is 15-bit, and is a palette colour or one plus a light shaft's fixed colour (colour maths, clamped);
  - the scene changes between moments (the pool, the motes) and draws without script errors.
It prints how long the first draw (building the layers) and later draws take here.
    python3 tests/scenecheck.py [OUTDIR]     OUTDIR: the scene alone, 3x, for a look. It is our own art, not the game's
"""
import base64, io, os, sys
from playwright.sync_api import sync_playwright
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = open(os.path.join(HERE, '..', '..', 'som-link', 'page', 'scene.js')).read()   # one file: the Dual's launcher and the Link's start screen
OUT = sys.argv[1] if len(sys.argv) > 1 else None
SIZES = ((398, 224, '16x9'), (299, 224, '4x3'), (256, 224, 'narrow'), (256, 455, 'portrait'))
TICKS = (0, 40, 77, 260, 1001)
fails = []


def check(ok, what):
    print(('ok    ' if ok else 'FAIL  ') + what)
    if not ok:
        fails.append(what)


def c8(v):
    return (v << 3) | (v >> 2)


def pixels(im):
    b = im.tobytes()
    return [tuple(b[i:i + 3]) for i in range(0, len(b), 3)]


with sync_playwright() as pw:
    br = pw.chromium.launch()
    pg = br.new_page()
    errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.set_content('<html><body style="margin:0"><canvas id=c></canvas><script>' + SRC + '</script></body></html>')
    lim = pg.evaluate('MScene.limits()')
    pals, adds = lim['pals'], lim['adds']
    check(all(len(p) <= 15 for p in pals.values()), 'palettes of at most 15 colours: %s' % {k: len(p) for k, p in pals.items()})
    check(all(0 <= v <= 31 for p in pals.values() for c in p for v in c), 'palette entries 5 bits a channel')
    base = {tuple(c8(v) for v in c) for p in pals.values() for c in p}
    allowed = set(base)
    for p in pals.values():
        for c in p:
            for a in adds:
                allowed.add(tuple(c8(min(31, c[i] + a[i])) for i in range(3)))
    grid = {c8(v) for v in range(32)}
    for (w, h, name) in SIZES:
        frames = []
        for t in TICKS:
            r = pg.evaluate('''([w, h, t]) => { var c = document.getElementById('c'); c.width = w; c.height = h;
                var x = c.getContext('2d'); x.imageSmoothingEnabled = false; x.fillStyle = '#f0f'; x.fillRect(0, 0, w, h);
                var t0 = performance.now(); MScene.draw(x, w, h, t); var t1 = performance.now();
                MScene.draw(x, w, h, t); var t2 = performance.now(); return [c.toDataURL(), t1 - t0, t2 - t1]; }''', [w, h, t])
            im = Image.open(io.BytesIO(base64.b64decode(r[0].split(',')[1]))).convert('RGB')
            frames.append(im)
            cols = set(pixels(im))
            off = [c for c in cols if not all(v in grid for v in c)]
            stray = [c for c in cols if c not in allowed]
            check(not off and not stray, '%s t=%d: %d colours on screen, all 15-bit (%d off), all palette or palette + shaft (%d stray%s)'
                  % (name, t, len(cols), len(off), len(stray), (': %s' % stray[:4]) if stray else ''))
            if t == TICKS[0]:
                print('      %s: the first draw %.0f ms (the layers built), then %.2f ms a draw' % (name, r[1], r[2]))
            if OUT:
                os.makedirs(OUT, exist_ok=True)
                im.resize((w * 3, h * 3), Image.NEAREST).save(os.path.join(OUT, 'scene_%s_t%d.png' % (name, t)))
        moved = sum(1 for a, b in zip(pixels(frames[0]), pixels(frames[1])) if a != b)
        check(moved > 50, '%s: %d pixels change between two moments (the pool, motes, leaves)' % (name, moved))
    check(not errs, 'no script errors %s' % errs)
    br.close()
print('SCENE PASS' if not fails else 'SCENE FAIL: %d' % len(fails))
sys.exit(1 if fails else 0)
