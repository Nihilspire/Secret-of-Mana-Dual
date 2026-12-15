#!/usr/bin/env python3
"""wideshot.py - one screen of gameplay at 1440p showing WIDESCREEN (the user, Dec 15: "No, one of gameplay, showing off
the wide rendering", after a 1440p still of the end card).
    python3 tests/sizzle/wideshot.py cands [KEY ...]     (from som-dual) candidates: frames and a sheet per place
    python3 tests/sizzle/wideshot.py dense KEY A B N      the same play, a frame every N bot steps from A to B
    python3 tests/sizzle/wideshot.py make KEY FRAME       the chosen frame (f003, d170 or 3) at 2560 x 1440
    python3 tests/sizzle/wideshot.py mark KEY FRAME       the same with the game's own 4:3 edges marked (the user: "Now on
                                                          that frame iamge, show where the original game rendering would
                                                          have stopped")

The game screen alone, as the app draws it with its defaults: the core's picture with WIDESCREEN at 72 px a side (16:9,
400 x 224 game px, hires-doubled to 800 x 224), and over it what GameView draws (ENEMY HP's bars once hurt, MISS, a
boss's box: reelhp.py's drawing). The places are the earlier reels' widescreen ones (clips.py 01, reel6.py's eight), a
small bot walking to the nearest monster and swinging (clips.Fighter), HP kept full, the heroes named as the manual
names them. The frame is scaled to 2560 x 1440 as a 1440p screen would show it: each game pixel 8 x 7 by nearest, then
averaged down to 6.4 x 6.43 (even pixels with soft edges, not 6s and 7s side by side).
Everything here is game art: it stays on this PC (..\\..\\..\\Renders)."""
import json, os, sys, time
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(1, os.path.dirname(HERE))
import reelhp as RH  # noqa: E402
import rig as R  # noqa: E402
from rig import W  # noqa: E402
from clips import Fighter  # noqa: E402
from warp import warp  # noqa: E402

R.WORK = os.path.join(W, 'wideshot')
OUT = os.path.join(R.PROJ, 'Renders', 'Widescreen still 2026-12-15')
PLACE = {'forest': 'the Upper Land forest', 'field': "outside Gaia's Navel"}     # the names of the ones made


def name_for(key, marked=False):
    return 'Secret of Mana Dual 0.46 - Widescreen gameplay, %s%s (one screen, 2560x1440)' % (
        PLACE.get(key, key), ', the 4x3 edges marked' if marked else '')
SW, SH = 2560, 1440

# the places: a state, or a map reached with warp.py from 16_Mana_Fortress_s1, and the bot's walk
CANDS = {
    'forest': dict(state='7_The_Upper_Land_s3', walk=('R', 'D'), every=30),
    'field': dict(warp=0x019, walk=('L', 'D', 'R', 'R', 'D', 'L'), every=36, near=90),
    'winter': dict(warp=0x031, walk=('D', 'R'), every=30),
    'desert': dict(warp=0x046, walk=('R',), every=60),
    'gold': dict(warp=0x071, walk=('R', 'D', 'L', 'U'), every=24),
    'moon': dict(warp=0x030, walk=('',), every=40),
    'fortress': dict(warp=0x0f9, walk=('',), every=40, near=200),
    'pure': dict(state='15_Pure_Land_s1', walk=('R', 'D'), every=30),
    'lofty': dict(state='13_Lofty_Mountain_pt_2_s3', walk=('R', 'D'), every=30),
}
EVERY, SHOTS, LEAD = 20, 15, 30          # a frame every 20 film frames, 15 of them, after 30 film frames of play


def rig_for(key):
    c = CANDS[key]
    if 'warp' in c:
        r = RH.RigHP('wide ' + key, hp='hurt', state='16_Mana_Fortress_s1', prefs={'tab': 'map'})
        r.warm(45)
        with r.lock:
            got = warp(r.d, c['warp'], verbose=False)
            r.frame += 300
        r.events.append('warped to %03x (asked %03x)' % (got, c['warp']))
    else:
        r = RH.RigHP('wide ' + key, hp='hurt', state=c['state'], prefs={'tab': 'map'})
    r.names()
    r.heal(True)
    bot = Fighter(r, walk=c['walk'], every=c['every'], near=c.get('near', 150))
    return r, bot


def app_picture(r):
    """The core's picture with GameView's drawing over it (no setting box), 800 x 224."""
    pic = r.top.copy()
    P = RH.Pic(pic)
    st, sh, ms = r.hp_now
    nb = RH.draw_monsters(P, 'hurt', st, ms)
    nm = RH.draw_misses(P, 'hurt', st, sh, ms, r._misses_k())
    nbo = RH.draw_bosses(P, r.bosses, r.film * 1000.0 / 30)
    return pic, (nb, nm, nbo)


def cands(keys):
    for key in keys or list(CANDS):
        t0 = time.time()
        r, bot = rig_for(key)
        d = os.path.join(R.WORK, 'cands', key)
        os.makedirs(d, exist_ok=True)
        tiles, info = [], []
        i = 0
        for _ in range(LEAD):
            r.step(bot(i)); i += 1
        for n in range(SHOTS):
            for _ in range(EVERY):
                r.step(bot(i)); i += 1
            pic, drawn = app_picture(r)
            g = r.game()
            sides = sum(1 for f in g['foes'] if f['sx'] < 0 or f['sx'] >= 256)
            fn = os.path.join(d, 'f%03d.png' % n)
            Image.fromarray(pic).save(fn)
            tiles.append(Image.fromarray(pic).resize((400, 224), Image.BOX))
            info.append('%s f%03d: map %03x, %d monsters (%d in the sides), bars %d, MISS %d, boss %d%s' % (
                key, n, g['map'], len(g['foes']), sides, drawn[0], drawn[1], drawn[2], ' busy' if g['busy'] else ''))
        sheet = Image.new('RGB', (3 * 404, 5 * 228), (20, 24, 28))
        for n, t in enumerate(tiles):
            sheet.paste(t, ((n % 3) * 404 + 2, (n // 3) * 228 + 2))
        sheet.save(os.path.join(R.WORK, 'cands', key + ' sheet.png'))
        print('\n'.join(info), flush=True)
        print('%s: %.0f s, page errors %s, events %s' % (key, time.time() - t0, r.errors[:3], r.events[-3:]), flush=True)
        r.close()


def dense(key, a, b, every):
    """The same play again (the game and the bot run the same from the same state), a frame every `every` bot steps
    from a to b, as d<step>.png, and a sheet."""
    a, b, every = int(a), int(b), int(every)
    r, bot = rig_for(key)
    d = os.path.join(R.WORK, 'cands', key)
    os.makedirs(d, exist_ok=True)
    tiles = []
    for i in range(b + 1):
        r.step(bot(i))
        if i >= a and (i - a) % every == 0:
            pic, drawn = app_picture(r)
            g = r.game()
            sides = sum(1 for f in g['foes'] if f['sx'] < 0 or f['sx'] >= 256)
            Image.fromarray(pic).save(os.path.join(d, 'd%03d.png' % i))
            tiles.append((i, Image.fromarray(pic).resize((300, 168), Image.BOX)))
            print('%s d%03d: %d monsters (%d in the sides), bars %d, MISS %d' % (key, i, len(g['foes']), sides, drawn[0], drawn[1]), flush=True)
    cols = 5
    sheet = Image.new('RGB', (cols * 304, ((len(tiles) + cols - 1) // cols) * 172), (20, 24, 28))
    for n, (i, t) in enumerate(tiles):
        sheet.paste(t, ((n % cols) * 304 + 2, (n // cols) * 172 + 2))
    sheet.save(os.path.join(R.WORK, 'cands', key + ' dense sheet.png'))
    print('page errors %s' % r.errors[:3], flush=True)
    r.close()


def frame_of(key, n):
    n = str(n)
    src = os.path.join(R.WORK, 'cands', key, (n if n[0] in 'fd' else 'f%03d' % int(n)) + '.png')
    im = Image.open(src).convert('RGB')
    assert im.size == (800, 224), im.size
    return src, im


def scaled(im):
    """Each game pixel 8 x 7 by nearest (4 x 7 a hires half), then averaged down to 2560 x 1440."""
    return im.resize((3200, 1568), Image.NEAREST).resize((SW, SH), Image.BOX)


GOLD, INK, DIM, LK = (0xFF, 0xD2, 0x3C), (8, 8, 16), 0.68, 5     # the tours' gold frame; a letter pixel 5 x 5


def text_w(s):
    return sum(RH.H.step(RH.H.code(ch)) for ch in s) * LK


def text_at(a, s, x, y, col):
    """The game's letters from the ROM (RomGfx.textTight: tight, its shadow one pixel down and right), LK px a pixel."""
    pen = 0
    for ch in s:
        c = RH.H.code(ch)
        if c > 0x80:
            g, gx0 = RH.H.glyph(c), x + (pen + 1 - RH.H.ink(c)[0]) * LK
            for sh, cc, al in ((1, (0, 0, 0), 0.75), (0, col, 1.0)):
                for gy in range(12):
                    for gx in range(8):
                        if g[gy] >> (7 - gx) & 1:
                            px, py = gx0 + (gx + sh) * LK, y + (gy + sh) * LK
                            reg = a[py:py + LK, px:px + LK]
                            reg[:] = reg * (1 - al) + np.array(cc, np.float32) * al
        pen += RH.H.step(c)


def label(a, s, cx, y, col=(248, 248, 248)):
    """s centred on cx in a dark see-through box (the game's windows' way)."""
    w = text_w(s)
    x0, x1, y0, y1 = int(cx - w / 2 - 22), int(cx + w / 2 + 22), y, y + 12 * LK + 28
    reg = a[y0:y1, x0:x1]
    reg[:] = reg * 0.3 + np.array(INK, np.float32) * 0.7
    a[y0:y0 + 3, x0:x1] = a[y1 - 3:y1, x0:x1] = GOLD
    a[y0:y1, x0:x0 + 3] = a[y0:y1, x1 - 3:x1] = GOLD
    text_at(a, s, int(cx - w / 2), y0 + 12, col)


def mark(key, n):
    """The frame with where the game's own 4:3 picture stops: its 256 px are hires columns 144-655 of the 800 (game x
    72-327), x 460.8 to 2099.2 here. The sides dimmed a little, a gold line at each edge, and labels in the game's
    letters."""
    src, im = frame_of(key, n)
    a = np.asarray(scaled(im)).astype(np.float32)
    x0, x1 = 144 * SW / 800.0, 656 * SW / 800.0
    l, rr = int(round(x0)), int(round(x1))
    a[:, :l] *= DIM
    a[:, rr:] *= DIM
    for x in (l, rr):
        a[:, x - 5:x + 5] = INK
        a[:, x - 3:x + 3] = GOLD
    top = 26
    label(a, 'ORIGINAL 4:3 PICTURE', (l + rr) / 2.0, top)
    label(a, 'WIDESCREEN', l / 2.0, top, GOLD)
    label(a, 'WIDESCREEN', (rr + SW) / 2.0, top, GOLD)
    out = os.path.join(OUT, name_for(key, True) + '.png')
    os.makedirs(OUT, exist_ok=True)
    Image.fromarray(np.clip(a + 0.5, 0, 255).astype(np.uint8)).save(out, optimize=True)
    print('%s: %d bytes, from %s; the edges at x %.1f and %.1f' % (os.path.basename(out), os.path.getsize(out), src, x0, x1), flush=True)


def make(key, n):
    src, im = frame_of(key, n)
    big = scaled(im)
    os.makedirs(OUT, exist_ok=True)
    out = os.path.join(OUT, name_for(key) + '.png')
    big.save(out, optimize=True)
    json.dump({'from': src, 'key': key, 'frame': n}, open(os.path.join(R.WORK, 'made.json'), 'w'))
    print('%s: %s, %d bytes, from %s' % (os.path.basename(out), big.size, os.path.getsize(out), src), flush=True)


if __name__ == '__main__':
    a = sys.argv[1:]
    if a and a[0] == 'make':
        make(a[1], a[2])
    elif a and a[0] == 'mark':
        mark(a[1], a[2])
    elif a and a[0] == 'dense':
        dense(*a[1:5])
    else:
        cands(a[1:] if a else [])
