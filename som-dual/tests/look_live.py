#!/usr/bin/env python3
"""0.5's new looks on the Link page (the Dual's mode), against the core:
  1. Sprites (sprite.js): each hero's picture on PARTY, and the monsters' on the fight card, equal a picture drawn here
     independently from the same memory (pieces at +$83/+$90; heroes' tiles from the ROM pool through $0C00, monsters' from
     video memory; colours from the palette buffer). tools/re's check found these equal the game's own frame.
  2. The chest card: in play, a scene is made to run ($D0) and an item put in the bag: the quiet screen shows FOUND with it.
  3. The logo: cut from the title screen as the Dual's Java does it (Emu.titleLogo), handed to the page as N.logo(): the
     quiet screen draws a logo. Since Dual 0.17 the page builds it from the ROM first (rom.js titleLogo; checked pixel by
     pixel by tests/logocheck.py) and the Java's cut is only its fallback.
Pictures (game art: OUT under ..\\Renders) at 640 x 480 and 1280 x 720.
    python3 tests/look_live.py OUT
"""
import base64, io, os, sys
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import page_live_server as pls  # noqa: E402
from dualdrive import W  # noqa: E402

OUT = sys.argv[1]
os.makedirs(OUT, exist_ok=True)
rom = open(os.path.join(W, 'rom', 'som.sfc'), 'rb').read()
if len(rom) % 0x8000 == 0x200:
    rom = rom[0x200:]
fails = []


def check(ok, what):
    print(('ok   ' if ok else 'FAIL ') + what, flush=True)
    if not ok:
        fails.append(what)


def tile(src, off):
    t = np.zeros((8, 8), np.int32)
    for y in range(8):
        a, b, c, d = src[off + 2 * y], src[off + 2 * y + 1], src[off + 16 + 2 * y], src[off + 17 + 2 * y]
        for x in range(8):
            t[y, x] = (a >> (7 - x) & 1) | (b >> (7 - x) & 1) << 1 | (c >> (7 - x) & 1) << 2 | (d >> (7 - x) & 1) << 3
    return t


def actor_rgba(wr, vr, k):
    """Actor k's picture drawn here: RGBA array, or None."""
    b = 0xE000 + k * 0x200
    n = wr[b + 0x83] & 15
    if not n:
        return None
    u16 = lambda a: wr[a] | wr[a + 1] << 8
    ps = []
    for i in range(n):
        dx, dy, t, at = wr[b + 0x90 + 4 * i:b + 0x94 + 4 * i]
        dx = dx - 256 if dx > 127 else dx; dy = dy - 256 if dy > 127 else dy
        q = []
        for j in range(4):
            if k < 3:
                q.append(tile(rom, (0x160000 if k == 2 else 0x150000) + u16(0x0C00 + 0x20 * k + 2 * (4 * i + j))))
            else:
                q.append(tile(vr, 0xC000 + (((t | (at & 1) << 8) + (j & 1) + (16 if j & 2 else 0)) & 0x1FF) * 32))
        pc = np.zeros((16, 16), np.int32)
        pc[:8, :8], pc[:8, 8:], pc[8:, :8], pc[8:, 8:] = q
        if at & 0x40: pc = pc[:, ::-1]
        if at & 0x80: pc = pc[::-1, :]
        ps.append((dx, dy, pc, (at >> 1) & 7))
    x0 = min(p[0] for p in ps); y0 = min(p[1] for p in ps)
    x1 = max(p[0] + 16 for p in ps); y1 = max(p[1] + 16 for p in ps)
    img = np.zeros((y1 - y0, x1 - x0, 4), np.int32)
    for dx, dy, pc, pal in ps:
        for yy in range(16):
            for xx in range(16):
                ci = pc[yy, xx]
                if not ci: continue
                v = u16(0x600 + (128 + 16 * pal + ci) * 2)
                img[dy - y0 + yy, dx - x0 + xx] = [(v & 31) << 3 | (v & 31) >> 2, (v >> 5 & 31) << 3 | (v >> 5 & 31) >> 2, (v >> 10 & 31) << 3 | (v >> 10 & 31) >> 2, 255]
    return img


def cut_logo(d):
    """The title logo, cut as MainActivity.Emu.titleLogo does: gold box of the top half, black made clear, columns halved."""
    w, h, px = d.shot_ppm('/tmp/look_title.ppm')
    fr = np.frombuffer(px, np.uint8).reshape(h, w, 3).astype(np.int32)
    r, g, b = fr[..., 0], fr[..., 1], fr[..., 2]
    gold = (r > 150) & (g > 90) & (b < 140) & (r > b + 60)
    gold[h // 2:] = False
    ys, xs = np.nonzero(gold)
    if len(xs) < 400:
        return None
    dbl = 2 if w >= 512 else 1
    x0, x1, y0, y1 = max(0, xs.min() - 2 * dbl), min(w - 1, xs.max() + 2 * dbl), max(0, ys.min() - 2), min(h - 1, ys.max() + 2)
    crop = fr[y0:y1 + 1, x0:x1 + 1:dbl]
    a = np.where((crop < 24).all(2), 0, 255)
    rgba = np.dstack([crop, a]).astype(np.uint8)
    bio = io.BytesIO(); Image.fromarray(rgba, 'RGBA').save(bio, 'PNG')
    Image.fromarray(rgba, 'RGBA').save(os.path.join(OUT, 'logo_cut.png'))
    return 'data:image/png;base64,' + base64.b64encode(bio.getvalue()).decode()


srv = pls.Server(link=False, opts={'dual_wide': 'on', 'dual_oc': 'on'})
with srv.browser([(640, 480), (1280, 720)]) as pages:
    pg = pages[0][2]
    # 1. sprites
    for st in ('3_Haunted_Forest_s1', '7_The_Upper_Land_s3', '9_Ice_Country_s1', '15_Pure_Land_s1'):
        srv.load_state(st)
        pg.wait_for_timeout(1500)
        with srv.lock:
            dump = srv.d.dump('/tmp/look.bin')
        wr, vr = dump[:0x20000], dump[0x20000:0x30000]
        for k in range(15):
            b = 0xE000 + k * 0x200
            if not wr[b] or not (wr[b + 0x83] & 15):
                continue
            if k >= 3 and k not in [m['k'] for m in pg.evaluate('__som.fight.list.map(function(m){return {k:m.k}})')]:
                continue
            mine = actor_rgba(wr, vr, k)
            got = pg.evaluate('__som.sprite(%d)' % k)
            if mine is None:
                check(got is None, '%s: actor %d has no picture, nor on the page' % (st, k)); continue
            if got is None:
                check(False, '%s: actor %d: the page drew nothing' % (st, k)); continue
            arr = np.frombuffer(base64.b64decode(got['rgba']), np.uint8).reshape(got['h'], got['w'], 4).astype(np.int32)
            same = arr.shape == mine.shape and (np.abs(arr - mine) <= 2).all()
            check(same, '%s: actor %d (%s): the page\'s picture %dx%d equals this one %dx%d' % (
                st, k, 'hero' if k < 3 else 'species %d' % wr[b + 0x180], got['w'], got['h'], mine.shape[1], mine.shape[0]))
        for w, h, p in pages:
            for t in ('party', 'map'):
                p.evaluate("__som.set('overlay', null); __som.set('tab', '%s')" % t)
                p.wait_for_timeout(500)
                p.screenshot(path=os.path.join(OUT, '%s_%s_%dx%d.png' % (st, t, w, h)))
    # 2. the chest card
    srv.load_state('7_The_Upper_Land_s3')
    pg.evaluate("__som.set('tab', 'party')")
    pg.wait_for_timeout(1500)
    with srv.lock:
        bag = srv.d.peek(0xCC48, 12)
        slot = next((i for i in range(12) if bag[i] == 0xFF), None)
        if slot is None:                                   # no free record: take one item from the first that has room
            slot = next(i for i in range(12) if bag[i] >> 5 < 4)
            val = bag[slot] + 0x20
        else:
            val = (1 << 5) | 9                             # one Midge Mallet
        srv.d.poke(0xD0, 0x81)                             # a scene runs (what a chest's opening does)
    pg.wait_for_timeout(700)
    with srv.lock:
        srv.d.poke(0xCC48 + slot, val)
    pg.wait_for_timeout(1200)
    fd = pg.evaluate('__som.found()')
    check(bool(fd) and fd[0]['kind'] == 'item', 'the chest card: during a scene, the item added shows as FOUND (%s)' % fd)
    for w, h, p in pages:
        p.screenshot(path=os.path.join(OUT, 'found_%dx%d.png' % (w, h)))
    with srv.lock:
        srv.d.poke(0xD0, 0)
    # 3. the logo
    with srv.lock:
        srv.d.cmd('reset') if False else None
        srv.d.load(os.path.join(W, 'states', 'srm', '1_Potos_s1.st'))
    srv2 = None
    from dualdrive import Drive
    t = Drive(opts={'dual_wide': 'on'})
    t.run(1500)
    url = cut_logo(t)
    t.close()
    check(bool(url), 'the logo is cut from the title screen')
    srv.logo = url or ''
    pg.wait_for_timeout(3500)
    lg = pg.evaluate('__som.logo()')
    check(bool(lg) and 90 <= lg[0] <= 200 and 24 <= lg[1] <= 80, 'the page takes the logo (%s)' % lg)
    with srv.lock:
        srv.d.poke(0xD0, 0x81)                             # quiet: the logo, dimmed
    pg.wait_for_timeout(800)
    for w, h, p in pages:
        p.screenshot(path=os.path.join(OUT, 'quiet_logo_%dx%d.png' % (w, h)))
errs = srv.close()
for e in errs:
    print('ERROR', e); fails.append(e)
print('LOOK', 'FAIL: %d' % len(fails) if fails else 'PASS')
sys.exit(1 if fails else 0)
