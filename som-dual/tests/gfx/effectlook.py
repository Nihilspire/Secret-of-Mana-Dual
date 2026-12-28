#!/usr/bin/env python3
"""0.66's five effects as they are drawn, on pictures made up here (every class of pixel the core knows, block figures, a boss, a damage number); the
app's own GfxRenderer with its GL run in Chromium (gfxbench.py), a screen pixel for each of the game's, each against the same picture with
everything off:
  1. which pixels each may touch: WATER EFFECTS still water
     alone; DAPPLED SUNLIGHT ground, treetops and people; MAGIC LIGHTING not a sky, a number or what is far off (a boss's pixels are nobody's too: lit
     with one in the room); HEAT HAZE never people, and what it moves by no more than 3 pixels sideways; AMBIENT PARTICLES not the plain black;
  2. none of them, nor all together, the interface;
  3. where it doesn't belong (a house; the sun's in the rain) an effect that is on changes nothing;
  4. one of the game's own flashes, a picture faded to black and a title's come out as they went in;
  5. a ring on the water where somebody wades, and none where they stand;
  6. however many spells burn in one place, nothing goes white;
  7. no program of any set of effects reads more than the eight textures every OpenGL ES 2 phone has.
    python3 tests/gfx/effectlook.py [OUT.png]        under a minute; no game art in it (OUT: the pictures side by side)"""
import os, shutil, sys, tempfile
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from gfxbench import Bench, RAIN, SHADOW, WEATHER, WATER, MOTES, SPELL, HEAT, DAPPLE  # noqa: E402
W, H = 400, 224; WOOD, INN, DUNES, HAUNTED, PALACE, LOFTY = 0x010, 0x103, 0x044, 0x01E, 0x08B, 0x03E; NEW = WATER | MOTES | SPELL | HEAT | DAPPLE; ALL = 8191
SKY, VOID, GROUND, OVER, THIN, POOL, RIVER, UI = 0x10, 0, 0x20, 0x40, 0xB0, 0xB1, 0x31, 0x80; FIRE, ICE = 12, 6
AREA = {SKY: (0, 40), VOID: (40, 80), GROUND: (80, 220), OVER: (220, 260), POOL: (260, 310), RIVER: (310, 340), THIN: (340, 360), UI: (360, 400)}          # columns of the picture, down to the HUD
PAINT = {SKY: (96, 160, 224), VOID: (0, 0, 0), OVER: (64, 120, 48), POOL: (40, 96, 112), RIVER: (48, 88, 120), THIN: (88, 96, 80), UI: (232, 232, 248)}
TILES = np.array([(112, 152, 104), (152, 128, 88), (88, 136, 120), (136, 104, 128)]); OUTLINE = (24, 16, 16); bad = []; n = 0


def ck(ok, what):
    global n
    n += 1
    if not ok: bad.append(what); print('FAIL', what, flush=True)


def picture(boss=False, figures=((3, 120, 100), (4, 232, 100), (5, 285, 100)), white=False):
    """Class and colour: the columns, a HUD along the foot, people with a dark outline (record, middle, feet), a number."""
    c = np.zeros((H, W), np.uint8); p = np.zeros((H, W, 3), np.uint8); jj, ii = np.mgrid[:H, :W]
    for k, (a, b) in AREA.items(): c[:, a:b] = k; p[:, a:b] = TILES[(ii[:, a:b] // 4 + jj[:, a:b] // 4 * 2) % 4] if k == GROUND else PAINT[k]
    c[196:] = UI; p[196:] = (40, 48, 160); p[204:210, 90:300] = PAINT[UI]
    if white: p[(c >> 5 == 1) | (c >> 5 == 2) | (c >> 5 == 5)] = 255
    for who, x, y in figures: c[y - 24:y, x - 9:x + 9] = 0x60 | who + 1; p[y - 24:y, x - 9:x + 9] = OUTLINE; p[y - 23:y - 1, x - 8:x + 8] = (184, 88, 72)
    for who, x, y in figures:                                                                                   # who wades has the water over their feet, as in the game
        if AREA[POOL][0] <= x < AREA[POOL][1]: c[y - 6:y, x - 9:x + 9] = POOL; p[y - 6:y, x - 9:x + 9] = (112, 92, 92)
    c[60:68, 150:160] = 0x60; p[60:68, 150:160] = (248, 168, 88)                                                # a number: nobody's
    if boss: c[120:160, 160:210] = 0x60; p[120:160, 160:210] = (96, 72, 136)
    return c, p


def packet(map_, c, p, flags=9, lights=(), feet=(), light=110, level=15, at=(100, 60)):
    h = np.zeros(32, '<i4'); h[:11] = 0x31474D53, W, H, flags | sum(1 << k for k, _, _ in feet) << 8 | len(lights) << 24, map_, *at, 112, light, level, 0
    for i, (k, x, y) in enumerate(feet): h[11 + i] = x + 512 | y + 256 << 11 | 8 << 21 | 8 << 26
    t = np.array([x + 64 | y + 32 << 9 | m << 17 | s << 20 | w << 26 for x, y, m, s, w in lights], '<i4'); q = p.astype(np.uint16)
    return h.tobytes() + c.tobytes() + ((q[..., 0] >> 3) << 11 | (q[..., 1] >> 2) << 5 | q[..., 2] >> 3).astype('<u2').tobytes() + t.tobytes()


BALL = ((150, 120, 5, FIRE, 3),); PILE = tuple((150, 120, 7, s, 3 + i) for i, s in enumerate((12, 13, 14, 12, 13, 14)))
if __name__ == '__main__':
    t = tempfile.mkdtemp(prefix='effectlook'); J = []; C, P = picture(); CB, PB = picture(boss=True); CW, PW = picture(white=True)

    def job(name, fx, packets, settle='2@0.5'):
        fs = []
        for i, b in enumerate(packets):
            f = '%s/%s_%d.gfx' % (t, name.replace(' ', '_').replace(',', ''), i); open(f, 'wb').write(b); fs.append(f)
        J.append((name, fx, 0, settle, fs))
    try:
        job('off', 0, [packet(INN, C, P)]); job('boss off', 0, [packet(INN, CB, PB)]); job('white off', 0, [packet(INN, CW, PW)]); job('dark off', 0, [packet(INN, C, P // 40)])
        for tag, m in (('wood', WOOD), ('house', INN), ('desert', DUNES), ('haunted', HAUNTED), ('palace', PALACE), ('mountain', LOFTY)):
            for name, fx in (('water', WATER), ('dapple', DAPPLE), ('motes', MOTES), ('spell', SPELL), ('heat', HEAT), ('new', NEW), ('all', ALL)):
                if name in ('spell', 'water') and tag not in ('wood', 'house'): continue                        # not a matter of the place
                job(tag + ' ' + name, fx, [packet(m, C, P, lights=BALL if name in ('spell', 'new', 'all') else ())], '4@0.9' if name in ('motes', 'new', 'all') else '2@0.5')
        job('no spell', SPELL, [packet(WOOD, C, P)]); job('boss spell', SPELL, [packet(WOOD, CB, PB, 25, BALL)]); job('ice', SPELL, [packet(WOOD, C, P, lights=((150, 120, 5, ICE, 3),))]); job('pile', SPELL, [packet(WOOD, C, P, lights=PILE)])
        job('rain', WEATHER | RAIN, [packet(WOOD, C, P)], 'n2@0.5'); job('rain new', WEATHER | RAIN | (NEW & ~SPELL), [packet(WOOD, C, P)], 'n2@0.5')          # n: the clock from 0, or the drops are somewhere else
        job('flash', NEW, [packet(WOOD, CW, PW, lights=BALL)]); job('dark', NEW, [packet(WOOD, C, P // 40, lights=BALL, light=3, level=0)]); job('dim off', 0, [packet(WOOD, C, P // 5)]); job('dim', SPELL, [packet(WOOD, C, P // 5, lights=BALL, light=22, level=3)]); job('title', NEW, [packet(WOOD, C, P, 0, BALL)])
        walk = [packet(PALACE, *picture(figures=((5, 268 + i // 2, 100),)), feet=((5, 268 + i // 2, 100),)) for i in range(60)]; job('wade', WATER, walk, 'n1@0.0167'); job('stand', WATER, [walk[-1]] * 60, 'n1@0.0167'); job('glints', WATER, [packet(PALACE, *picture(figures=((5, 297, 100),)))] * 60, 'n1@0.0167')
        # every set of effects FINAL and LIGHT can be made for, alone and with all the rest: only for their programs
        for i in range(13): job('one %d' % i, 1 << i | RAIN, [packet(DUNES if 1 << i == HEAT else WOOD, C, P, lights=BALL)], '1@0.5'); job('but %d' % i, ALL & ~(1 << i), [packet(DUNES, C, P, lights=BALL)], '1@0.5')
        b = Bench(W, H); S = {k: v.astype(int) for k, v in b.run(J).items()}
    finally: shutil.rmtree(t)
    k = C >> 5; who = C & 15; ui = C == UI; own = (k == 3) & (who > 0); number = (k == 3) & (who == 0); jj, ii = np.mgrid[:H, :W]; land = (C == GROUND)
    diff = lambda a, z='off': np.abs(S[a] - S[z]).max(2)
    def only(name, where, least, what, z='off'):
        d = diff(name, z); ck(d[~where].max() == 0, '%s: %d pixels touched that are none of its own (%s)' % (name, (d[~where] > 0).sum(), sorted({'%02x' % v for v in np.unique(C[(d > 0) & ~where])}))); ck((d[where] > 2).sum() >= least, '%s: %s, %d of %d pixels' % (name, what, (d[where] > 2).sum(), where.sum()))
    ck(np.abs(S['off'] - (P.astype(int) & (0xF8, 0xFC, 0xF8))).max() < 9, 'everything off: the picture as it is')
    # 1
    only('wood water', (C == POOL) | (C == RIVER), 60, 'glints'); only('wood dapple', land | (C == OVER) | own, 6000, 'light and shade')
    e = (S['wood dapple'] - S['off']).sum(2)[land]; ck(e.max() > 30 and e.min() < -40, 'dapple: lighter by %d and darker by %d' % (e.max() / 3, -e.min() / 3)); near = np.hypot(ii - 150, jj - 120); LITTLE = ~number & (k != 0) & ~ui
    only('wood spell', LITTLE & (near < 125), 5000, 'light round it'); e = diff('wood spell'); ck(e[land & (near < 12)].mean() > 40 and e[near > 105].max() <= 2, 'spell: %.0f in its middle, %d far off' % (e[land & (near < 12)].mean(), e[near > 105].max()))
    f, i = [(S[q] - S['off'])[land & (near < 30)].mean(0) for q in ('wood spell', 'ice')]; ck(f[0] > 2 * f[2] and i[2] > i[0], 'fire is warm %s, ice cool %s' % (f.round(), i.round())); ck(diff('no spell').max() == 0, 'no spell, no light: %d' % diff('no spell').max())
    beast = np.zeros((H, W), bool); beast[120:160, 160:210] = True; e = diff('boss spell', 'boss off'); ck(e[beast & (near < 40)].mean() > 15, 'a boss is lit: %.0f' % e[beast & (near < 40)].mean())
    only('desert heat', land | (C == OVER) | (C == THIN) | (C == POOL) | (C == RIVER) | (C == SKY), 3000, 'hot air'); src = S['off']; off = 0
    a = S['desert heat']; inner = land & (ii > 84) & (ii < 215) & ~np.isin(k, 3); best = np.full((H, W), 999.)
    for dx in range(-3, 4):
        g = np.roll(src, dx, 1).astype(float); v = ((a - g) * (96, 73, 52)).sum(2) / (96 ** 2 + 73 ** 2 + 52 ** 2); best = np.minimum(best, np.abs(a - g - v.clip(0, .4)[..., None] * (96, 73, 52)).max(2))          # that pixel, with some of the hot air's own light on it
    e = best[inner & (jj > 4) & (jj < 190)]; ck((e < 5).mean() > .99, 'heat: %.1f%% of the ground is itself, moved 3 pixels at most' % (100 * (e < 5).mean())); ck(diff('desert heat')[190:].max() == 0, 'heat: the near ground is still')
    only('haunted motes', (C != VOID) & ~ui, 60, 'lights in the air'); only('wood motes', (C != VOID) & ~ui, 60, 'pollen'); ck((S['haunted motes'] - S['off']).min() >= -1, 'motes only add light')
    # 2, 3
    for name in S:
        if name.split()[0] in ('wood', 'house', 'desert', 'haunted', 'palace', 'mountain', 'rain', 'ice', 'pile'): ck(diff(name)[ui].max() == 0, '%s: the interface changed by %d' % (name, diff(name)[ui].max()))
    for name in ('house dapple', 'house motes', 'house heat', 'wood heat', 'mountain heat', 'mountain dapple', 'mountain motes', 'desert dapple', 'desert motes', 'haunted dapple', 'haunted heat', 'palace dapple', 'palace heat'): ck(diff(name).max() == 0, '%s: doesn\'t belong there, and changes %d pixels' % (name, (diff(name) > 0).sum()))
    d = diff('rain new', 'rain'); w = (C == POOL) | (C == RIVER); ck(d[~w].max() == 0 and d[w].max() > 5, 'rain: the water glints, nothing else is lit (%d elsewhere)' % d[~w].max())
    # 4
    ck(diff('flash', 'white off').max() == 0, 'a flash: %d pixels changed' % (diff('flash', 'white off') > 0).sum()); ck(diff('title').max() == 0, 'a title: %d pixels changed' % (diff('title') > 0).sum()); ck(diff('dark', 'dark off').max() <= 1, 'faded to black: changed by %d' % diff('dark', 'dark off').max())
    e, f = [diff(*q)[land & (near < 30)].mean() for q in (('dim', 'dim off'), ('wood spell', 'off'))]; ck(.5 < e / f * 5 < 1.6, 'half way into a fade, at a fifth: a spell lights %.1f, and %.1f at full' % (e, f))
    # 5
    c2 = picture(figures=((5, 297, 100),))[0]; d = np.abs(S['wade'] - S['glints']).max(2); r = d > 12; ck(r.sum() > 20 and not r[c2 != POOL].any() and np.hypot(ii - 290, (jj - 99) * 2)[r].max() < 45, 'wading: a ring on the water, %d pixels' % r.sum()); ck(np.abs(S['stand'] - S['glints']).max() == 0, 'standing in it: no ring')
    # 6
    e = S['pile'][land]; ck((e.min(1) > 235).mean() == 0 and e.max(1).mean() < 250, 'six fires in one place: %.1f%% white' % (100 * (e.min(1) > 235).mean())); ck(diff('pile')[land & (near < 12)].mean() < 130, 'six fires in one place: lighter by %.0f' % diff('pile')[land & (near < 12)].mean())
    # 7
    m = max(b.samplers.values()); ck(0 < m <= 8, 'a program reads %d textures' % m); ck(not [u for u in b.missing if u.startswith('uL') or u in ('uR', 'uE', 'uH')], 'uniforms nobody uses: %s' % b.missing)
    if len(sys.argv) > 1: Image.fromarray(np.vstack([np.hstack([S[q].astype(np.uint8) for q in L]) for L in (('off', 'wood motes', 'wood water'), ('wood dapple', 'wood spell', 'ice'), ('desert heat', 'haunted motes', 'wade'), ('boss spell', 'pile', 'wood all'))])).save(sys.argv[1])
    print('0.66\'s effects as drawn: %d checks, %d failed; %d programs, %d textures at most' % (n, len(bad), len(b.samplers), m)); sys.exit(1 if bad else 0)
