#!/usr/bin/env python3
"""fogcheck.py: MAP holds still in the fog rooms, and the party is where the game has it (Dual 0.60, Link 0.38).

The user, on Dual 0.59 in Pandora Ruins 1B: "Something is messin up the positioning on the mini-map", then "its shifting every
few frames". There layer 1 is drifting fog and the room is layer 2; MAP was built in layer 1's coordinates, so at each
rebuild (every 5 s) the room stood somewhere else under the party.

For each fog room (the core's FOG_ROOMS and Vampire's room): the room is reached once with warp.py and saved
(~/som-work/states/fog/fog_MAP.st). Then, the party standing still while the fog drifts:
  1. MAP is built again three times, 100 frames of game apart: the size is the room's (layer 2's, $C4/$C6), and the pictures
     are the same (an animated tile may differ: under 3% of the pixels);
  2. MAP under the game's own picture: the darkest of 16 frames 40 apart is the room with the fog drifted off most of it. The
     place where MAP agrees with it best, looked for 40 px round, must be the one the party's own records give (their map
     place less their screen place) and layer 2's camera, each to 1 px, at least half the pixels agreeing;
  3. a control: the Haunted Forest's mist and three ordinary maps are built as before (layer 1's size).
    python3 tests/fogcheck.py [--link] [--page DIR] [--only a2,198] [--part I/N]      (--page app/assets/link: the last build's page)
"""
import base64, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import page_live_server as pls  # noqa: E402
from dualdrive import Drive, W  # noqa: E402
from warp import warp  # noqa: E402

FOG = [0x0A2, 0x0A3, 0x0A4, 0x0A7, 0x191, 0x192, 0x193, 0x194, 0x195, 0x198]
argv = sys.argv[1:]


def arg(k, d=None):
    return argv[argv.index(k) + 1] if k in argv else d


LINK, PAGE = '--link' in argv, arg('--page')
todo = [int(x, 16) for x in arg('--only').split(',')] if arg('--only') else FOG
if arg('--part'):
    i, n = map(int, arg('--part').split('/')); todo = todo[i::n]
DIR = os.path.join(W, 'states', 'fog'); os.makedirs(DIR, exist_ok=True)
fails, checks = [], 0


def check(ok, what):
    global checks
    checks += 1
    print(('ok   ' if ok else 'FAIL ') + what, flush=True)
    if not ok:
        fails.append(what)


def stay(d, n):
    """n frames with the heroes' HP kept up: the first save's lone boy doesn't last in Northtown Ruins."""
    while n > 0:
        for k in range(3):
            d.poke(0xE182 + 0x200 * k, 0xE7, 3, 0xE7, 3)       # HP and its most: 999
        d.run(min(n, 5)); n -= 5


for m in todo:
    fn = os.path.join(DIR, 'fog_%03x.st' % m)
    if not os.path.exists(fn):
        d = Drive(opts={'dual_wide': 'on', 'dual_oc': 'on'})
        d.load(os.path.join(W, 'states', 'srm', '1_Potos_s1.st')); d.run(5)
        got = warp(d, m, settle=120, verbose=False); stay(d, 160)
        print('made fog_%03x: reached %03x, control %02x event %02x' % (m, got, d.u8(0xD9), d.u8(0xD0)), flush=True)
        if got == m and d.u8(0xD9) & 7 and not d.u8(0xD0):
            tmp = fn + '.%d' % os.getpid(); d.save(tmp); os.replace(tmp, fn)
        d.close()

srv = pls.Server(link=LINK, opts={'dual_wide': 'off', 'dual_oc': 'on', 'dual_allies': 'on', 'dual_hx': 'on'}, page=PAGE and os.path.abspath(PAGE))
tmp = '/tmp/fogcheck_%d.ppm' % os.getpid()


def frame(d):
    w, h, px = d.shot_ppm(tmp)
    a = np.frombuffer(px, np.uint8).reshape(h, w, 3).astype(np.int32)
    return a[:, ::2] if w >= 512 else a


def built(pg):
    """MAP built again now: its whole picture, and what it was built from."""
    pg.evaluate("window.__was = __som.mapPixels(0, 0, 1, 1); __som.set('remap')")
    for _ in range(60):
        pg.wait_for_timeout(100)
        m = pg.evaluate('__som.mapPixels(0, 0, 1, 1)')
        if m:
            break
    if not m:
        return None, None
    g = pg.evaluate('__som.mapPixels(0, 0, %d, %d)' % (m['W'], m['H']))
    return np.frombuffer(base64.b64decode(g['rgb']), np.uint8).reshape(m['H'], m['W'], 3).astype(np.int32), g


with srv.browser([(640, 480)]) as pages:
    pg = pages[0][2]
    pg.evaluate("__som.set('tab', 'map')")
    for m in todo:
        name = 'fog_%03x' % m
        if not os.path.exists(os.path.join(DIR, name + '.st')):
            check(False, '%03x: not reached' % m); continue
        srv.load_state(name)
        pg.wait_for_timeout(2600)
        d = srv.d
        pics, drift = [], []
        for k in range(3):
            pic, g = built(pg)
            pics.append(pic)
            with srv.lock:
                drift.append((d.u16(0xA8), d.u16(0xAA), d.u16(0xAC), d.u16(0xAE))); stay(d, 100)
            pg.wait_for_timeout(400)
        if any(p is None for p in pics):
            check(False, '%03x: MAP not built' % m); continue
        with srv.lock:
            size = (d.u16(0xC4), d.u16(0xC6)); one = (d.u16(0xC0), d.u16(0xC2))
        check((g['W'], g['H']) == size, '%03x: MAP is %dx%d; the room (layer 2) %dx%d, the fog %dx%d; io %s; fog at %s' % (
            m, g['W'], g['H'], size[0], size[1], one[0], one[1], g['io'], [x[:2] for x in drift]))
        same = pics[0].shape == pics[1].shape == pics[2].shape
        off = max(float((np.abs(pics[0] - p).max(2) > 12).mean()) for p in pics[1:]) if same else 1.0
        check(same and off < 0.03, '%03x: built three times while the fog drifts: at most %.1f%% of the pixels differ' % (m, off * 100))
        with srv.lock:
            low = None
            for k in range(16):
                f = frame(d); low = f if low is None else np.minimum(low, f); stay(d, 40)
            s16 = lambda a: (lambda v: v - 0x10000 if v > 0x7FFF else v)(d.u16(a))
            lead = d.u8(0xD9); b = 0xE000 if lead & 1 else 0xE200 if lead & 2 else 0xE400
            tlx, tly = d.u16(b + 2) - s16(b + 0x20), d.u16(b + 4) - s16(b + 0x22)
            cam2 = (d.u16(0xAC), d.u16(0xAE))
        fr, img = low[24:176], pics[2]
        lum = lambda a: a.sum(2)
        res = {}
        H, Wd = img.shape[:2]
        for oy in range(-40, 41):
            for ox in range(-40, 41):
                y0, x0 = cam2[1] + 24 + oy, cam2[0] + ox
                ys, xs = np.arange(0, fr.shape[0], 3), np.arange(0, fr.shape[1], 3)
                yy, xx = y0 + ys, x0 + xs
                ky, kx = (yy >= 0) & (yy < H), (xx >= 0) & (xx < Wd)
                if ky.sum() < 20 or kx.sum() < 30:
                    continue
                a = img[np.ix_(yy[ky], xx[kx])]; c = fr[np.ix_(ys[ky], xs[kx])]
                lit = lum(c) > 60          # the dark round the room agrees anywhere: only what's lit counts
                if lit.sum() < 60:
                    continue
                res[(ox, oy)] = float((np.abs(a - c).max(2) <= 12)[lit].mean())
        if not res:
            check(False, '%03x: nothing lit to compare' % m); continue
        best = max(res, key=res.get)
        near = max(v for (ox, oy), v in res.items() if abs(ox) <= 1 and abs(oy) <= 1)
        # a hero's screen place can lag the camera by 1 px (0x193), so the party's camera is held to 1 px on its own
        check(abs(tlx - cam2[0]) <= 1 and abs(tly - cam2[1]) <= 1 and near >= 0.5 and near >= res[best] - 0.02, '%03x: MAP against the game at the party\'s own place: %.2f agree (best %.2f at %s; the party\'s camera %d,%d, layer 2\'s %d,%d)' % (
            m, near, res[best], best, tlx, tly, cam2[0], cam2[1]))
    if not arg('--only') and not (arg('--part') and not arg('--part').startswith('0/')):
        for st in ('2_Water_Palace_s1', '1_Potos_s1', '10_Kakkra_Desert_s1', '13_Lofty_Mountain_pt_2_s3'):
            if not os.path.exists(os.path.join(W, 'states', 'srm', st + '.st')):
                continue
            f, mp = srv.load_state(st); pg.wait_for_timeout(2600); pic, g = built(pg)
            with srv.lock:
                one = (srv.d.u16(0xC0), srv.d.u16(0xC2))
            check(g and (g['W'], g['H']) == one, '%s (%03x): built as before, layer 1\'s size %s' % (st, mp, one))
for e in srv.close():
    check(False, 'page error: ' + e)
if os.path.exists(tmp):
    os.remove(tmp)
print('FOGCHECK%s: %d checks, %d failed' % (' --link' if LINK else '', checks, len(fails)))
sys.exit(1 if fails else 0)
