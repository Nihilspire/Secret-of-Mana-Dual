#!/usr/bin/env python3
"""SHADOWS as they are drawn (0.65), on pictures made up here: flat ground, block figures, a sunny map; the app's own GfxRenderer with its GL run
in Chromium (gfxbench.py). What is dark on the ground, against the same picture with nobody's feet in it:
  1. on the ground: the soft spot under the feet and the figure's shape away to the lower right;
  2. a number over its head (sprite pixels that are nobody's) adds nothing to it;
  3. somebody standing behind is no part of it: two together are the darker of each alone;
  4. in the air there is the soft spot and nothing else, however high the figure is drawn;
  5. somebody with none of a shadow (dying, a ghost) has none, whatever is drawn over their feet;
  6. all the same for the first record and the last, and where the figure is see-through; and no sprite's own pixels change.
    python3 tests/gfx/shadowlook.py [OUT.png]        some seconds; no game art in it (OUT: the pictures side by side)"""
import os, shutil, sys, tempfile
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from gfxbench import Bench, SHADOW  # noqa: E402
W, H, WOOD = 400, 224, 0x010; GROUND, RED, BLUE, WHITE = (112, 152, 104), (200, 72, 64), (72, 88, 208), (248, 248, 248); bad = []; n = 0


def ck(ok, what):
    global n
    n += 1
    if not ok: bad.append(what); print('FAIL', what, flush=True)


def figure(k, x, y, z=0, thin=0, colour=RED): return dict(who=k + 1, thin=thin, colour=colour, box=(x - 8, y - 22 - z, x + 8, y + 4 - z))
def number(x, y): return dict(who=0, thin=0, colour=WHITE, box=(x - 5, y - 40, x + 5, y - 31))


def packet(figures, feet):
    """The core's packet: feet {record: (x, y, reach, the spot's half width, how much of 7, in the air)}, all in the middle"""
    h = np.zeros(32, '<i4'); c = np.full((H, W), 1 << 5, np.uint8); p = np.empty((H, W, 3), np.uint8); p[:] = GROUND; more = [0, 0, 0]; h[:11] = 0x31474D53, W, H, 9 | sum(1 << k for k in feet) << 8, WOOD, 100, 60, 4, 110, 15, 0
    for i, (k, (x, y, reach, half, much, air)) in enumerate(sorted(feet.items())): h[11 + i:12 + i] = np.array([x + 512 | y + 256 << 11 | reach // 2 << 21 | reach // 2 << 26 | air << 31], np.uint32).view('<i4'); more[i // 5] |= (16 | (half - 4) // 2 << 5 | much << 9) << i % 5 * 12
    h[26:32] = np.array(more, np.uint64).view('<i4')
    for f in figures: a, b, d, e = f['box']; c[b:e, a:d] = 3 << 5 | f['thin'] << 4 | f['who']; p[b:e, a:d] = f['colour']
    q = p.astype(np.uint16); return h.tobytes() + c.tobytes() + ((q[..., 0] >> 3) << 11 | (q[..., 1] >> 2) << 5 | q[..., 2] >> 3).astype('<u2').tobytes()


A, B = (120, 120), (126, 100); on = lambda at, much=7: (*at, 12, 10, much, 0); up = lambda at: (*at, 12, 14, 7, 1)
CASES = {
    'ground': ([figure(3, *A)], {3: on(A)}), 'number': ([figure(3, *A), number(*A)], {3: on(A)}),
    'back': ([figure(6, *B, colour=BLUE)], {6: on(B)}), 'both': ([figure(6, *B, colour=BLUE), figure(3, *A)], {3: on(A), 6: on(B)}), 'mixed': ([figure(3, *B, colour=BLUE), figure(3, *A)], {3: on(A)}),
    'air': ([figure(3, *A, z=20)], {3: up(A)}), 'high': ([figure(3, *A, z=60), number(120, 40)], {3: up(A)}), 'gone': ([figure(3, *A), number(*A)], {3: on(A, 0)}),
    'first': ([figure(0, *A)], {0: on(A)}), 'last': ([figure(14, *A)], {14: on(A)}), 'thin': ([figure(3, *A, thin=1)], {3: on(A)})}

if __name__ == '__main__':
    t = tempfile.mkdtemp(prefix='shadowlook'); J = []
    try:
        for q, (figures, feet) in CASES.items():
            for with_ in (0, 1): f = '%s/%s_%d.gfx' % (t, q, with_); open(f, 'wb').write(packet(figures, feet if with_ else {})); J.append(('%s_%d' % (q, with_), SHADOW, 0, 90, [f]))
        b = Bench(3 * W, 3 * H); S = {k: v.reshape(H, 3, W, 3, 3).astype(float).mean((1, 3)) for k, v in b.run(J).items()}
    finally: shutil.rmtree(t)
    D, SP = {}, {}
    for q, (figures, feet) in CASES.items():
        s = np.zeros((H, W), bool)
        for f in figures: a, y, d, e = f['box']; s[y:e, a:d] = True
        edge = s.copy(); edge[1:] |= s[:-1]; edge[:-1] |= s[1:]; edge[:, 1:] |= edge[:, :-1].copy(); edge[:, :-1] |= edge[:, 1:].copy()         # a pixel round it: the picture is drawn smooth
        D[q] = np.where(edge, 0, 1 - S[q + '_1'].sum(2) / S[q + '_0'].sum(2)); SP[q] = edge; inner = s & ~np.roll(~s, 1, 0) & ~np.roll(~s, -1, 0) & ~np.roll(~s, 1, 1) & ~np.roll(~s, -1, 1)
        ck(np.abs(S[q + '_1'] - S[q + '_0'])[inner].max() < 1.5, '%s: a sprite\'s own pixels change by %.1f' % (q, np.abs(S[q + '_1'] - S[q + '_0'])[inner].max()))
    jj, ii = np.mgrid[:H, :W]; x, y = A; spot = lambda more: ((ii + .5 - x) / (15 + more)) ** 2 + ((jj + .5 - y) / (.45 * 15 + more)) ** 2 <= 1; low = lambda q: float(D[q][~spot(5)].max()); tip = D['ground'][126:129, 129:136].mean()     # all of it a little soft at its edge
    ck(D['ground'][125:127, 113:123].mean() > .08 and tip > .2, '1: dark under the feet and away to the lower right (%.2f, %.2f)' % (D['ground'][125:127, 113:123].mean(), tip))
    e = D['ground'].copy(); e[115:134, 105:147] = 0; ck(e.max() < .02, '1: and %.2f somewhere else' % e.max())
    same = lambda p, q: float(np.abs(D[p] - D[q])[~(SP[p] | SP[q])].max())
    ck(same('ground', 'number') < .01, '2: a number over them adds %.2f' % same('ground', 'number'))
    m = np.maximum(D['ground'], D['back']); d = float(np.abs(D['both'] - m)[~(SP['both'] | SP['ground'] | SP['back'])].max()); ck(d < .06, '3: with somebody behind them it is %.2f off the darker of the two alone' % d); ck(same('mixed', 'ground') > .12, '3: were they part of it (they are not), this would see it: %.2f' % same('mixed', 'ground'))
    for q in ('air', 'high'): ck(D[q][spot(-5)].min() > .15 and low(q) < .02, '4: %s: %.2f under them, %.2f anywhere else' % (q, D[q][spot(-5)].min(), low(q)))
    ck(D['gone'].max() < .01, '5: none of a shadow, and still %.2f' % D['gone'].max())
    for q in ('first', 'last', 'thin'): ck(same('ground', q) < .01, '6: %s: %.2f off' % (q, same('ground', q)))
    if len(sys.argv) > 1: Image.fromarray(np.vstack([np.hstack([S[q + '_1'][70:142, 84:164].repeat(3, 0).repeat(3, 1) for q in L]) for L in (list(CASES)[:5], list(CASES)[6:])]).round().astype(np.uint8)).save(sys.argv[1])
    print('SHADOWS as drawn: %d checks, %d failed' % (n, len(bad))); sys.exit(1 if bad else 0)
