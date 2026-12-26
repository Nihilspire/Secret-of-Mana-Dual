#!/usr/bin/env python3
"""SCREEN LOOK's light patch by patch, and its lines one by one (look_even.py, the family's), on a card made up here: GfxRenderer's own drawing at every
size the game's picture has on a screen, and screen.js over every page's. looks.py measures whole pages, and a whole page's light hides what this finds.
    python3 tests/gfx/look_light.py"""
import os, shutil, sys, tempfile
from concurrent.futures import ProcessPoolExecutor
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import look_even as E  # noqa: E402
from gfxbench import Bench  # noqa: E402
bad = []; n = 0


def ck(ok, what, more=''):
    global n
    n += 1
    if not ok: bad.append(what); print('FAIL', what, more, flush=True)


def to565(a): a = a.astype(np.uint16); return ((a[..., 0] >> 3) << 11 | (a[..., 1] >> 2) << 5 | a[..., 2] >> 3).astype('<u2')
def of565(a): v = to565(a).astype(float); return np.round(np.stack([(v // 2048) * 255 / 31, (v // 32 % 64) * 255 / 63, (v % 32) * 255 / 31], -1)).astype(np.uint8)


def sides(W, H, par=1.):
    """WIDESCREEN's columns a side on a view (MainActivity.wideFit)"""
    return max(0, min(72, int(np.floor((224. * W / H / par - 256) / 16 + .5)) * 8))


def one(job):
    """the card in each look on one screen: GfxRenderer.plain's packet (a picture shown as it is), then the picture"""
    name, (w, par, size) = job; h = 224; d = tempfile.mkdtemp(prefix='looklight')
    try:
        head = np.zeros(32, '<i4'); head[:3] = 0x31474D53, w, h; head[4] = head[7] = -1; f = d + '/card.gfx'
        open(f, 'wb').write(head.tobytes() + bytes([4 << 5]) * (w * h) + to565(E.card(w, h)).tobytes()); b = Bench(*size); r = b.run([(k or 'off', 0, i, 2, [f]) for i, k in enumerate(('',) + E.KINDS)]); shutil.rmtree(b.t); return name, w, r
    finally: shutil.rmtree(d)


if __name__ == '__main__':
    jobs = {}
    for s, z in E.SCREENS.items():
        w = 256 + 2 * sides(*z); jobs[s] = w, 1., E.place(z, w, 224)[2:]
        if w > 256 and s != 'Pocket Duo below': jobs[s + ', WIDESCREEN off'] = 256, 1., E.place(z, 256, 224)[2:]
    w = 256 + 2 * sides(1920, 1080, 8 / 7); jobs['Pocket Duo, TV 4:3 pixels'] = w, 8 / 7, E.place((1920, 1080), w * 8 / 7, 224)[2:]
    with ProcessPoolExecutor(4) as P:
        for name, w, r in P.map(one, jobs.items()):
            E.same(ck, name, r['off'], w, 224, of565)
            for k in E.KINDS: E.judge(ck, name, r[k], w, 224, k, of565)
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        b = p.chromium.launch(args=['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'])          # the Link page and the menus lay themselves out alike
        E.pages(ck, b, os.path.join(HERE, '../../app/assets/link/screen.js'), 'SomScreen', {'pages above': (398, 224, 1920, 1080), 'pages, Pocket Duo': (299, 224, 1280, 960), 'pages, Thor': (257, 224, 1239, 1080), 'pages, Konkr': (336, 224, 960, 641), 'pages, Surface Duo': (256, 341, 1350, 1800), 'pages, Pocket S': (398, 224, 2559, 1440)}); b.close()
    print('SCREEN LOOK, its light and lines: %d checks, %d failed' % (n, len(bad))); sys.exit(1 if bad else 0)
