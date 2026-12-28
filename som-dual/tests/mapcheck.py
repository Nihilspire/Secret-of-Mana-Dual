#!/usr/bin/env python3
"""MAP against the game's own picture: at each test state the Link page (the Dual's mode) builds MAP, and the window of it
under the game's camera (from the leader's map and screen places) is compared with the core's frame, pixel by pixel (each
channel within 12; the rows above the HUD). Sprites, the HUD and animated tiles differ by nature, so it isn't 100%.
Since 0.5 the page composes the layers as the PPU does (order, priority, colour maths from the Dual's io()): 0.4's way
averaged 74% here and 0.5's checks for a mean of at least 90% and no state under 60%.
With --link the page has the Link's bridge (no vram(), no io()): MAP's tiles come from the ROM (rom.js bgTiles, animate) and
the colour maths from the game's own copies at $21-$23 (Link 0.7). Then the page's tiles are also compared with video
memory (tiles 0-$37F, 32 bytes each): at most 8 may differ (an animation slot moved on in WRAM whose copy the NMI hasn't
made yet: the page reads the WRAM, the picture has the copy before).
    python3 tests/mapcheck.py [--link] [STATE ...]  (default: every _s1 and _s3 state; the title's file select is skipped)
"""
import base64, glob, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import page_live_server as pls  # noqa: E402
from dualdrive import W, read_ppm  # noqa: E402

LINK = '--link' in sys.argv
states = [a for a in sys.argv[1:] if not a.startswith('--')] or \
    [os.path.basename(p)[:-3] for p in sorted(glob.glob(os.path.join(W, 'states', 'srm', '*_s[13].st')))]
srv = pls.Server(link=LINK, opts={'dual_wide': 'off', 'dual_oc': 'on'})
scores, fails = [], []
with srv.browser([(640, 480)]) as pages:
    pg = pages[0][2]
    pg.evaluate("__som.set('tab', 'map')")
    for st in states:
        flags, mp = srv.load_state(st)
        if mp in (0, 8):
            print('skip %s (map %d)' % (st, mp)); continue
        pg.wait_for_timeout(1600)
        with srv.lock:
            d = srv.d
            u16 = lambda a: d.u16(a)
            s16 = lambda a: (lambda v: v - 0x10000 if v > 0x7FFF else v)(d.u16(a))
            tlx, tly = u16(0xE002) - s16(0xE020), u16(0xE004) - s16(0xE022)
            tmp = '/tmp/mapcheck_%d' % os.getpid()      # gone as soon as it's read: /tmp is memory in WSL
            w, h, px = d.shot_ppm(tmp + '.ppm')
            os.unlink(tmp + '.ppm')
            vr = None
            if LINK:
                vr = d.dump(tmp + '.bin')[0x20000:0x27000]
                os.unlink(tmp + '.bin')
        fr = np.frombuffer(px, np.uint8).reshape(h, w, 3).astype(np.int32)
        if w >= 512:
            fr = fr[:, ::2]
        fr = fr[16:180]
        m = pg.evaluate('__som.mapPixels(0, 0, 1, 1)')
        if not m:
            fails.append('%s: no map built' % st); print('FAIL', st, 'no map'); continue
        Wp, Hp = m['W'], m['H']
        x0, y0 = max(0, tlx - 12), max(0, tly + 16 - 12)
        ww, hh = min(Wp - x0, 256 + 24), min(Hp - y0, fr.shape[0] + 24)
        got = pg.evaluate('__som.mapPixels(%d, %d, %d, %d)' % (x0, y0, ww, hh))
        img = np.frombuffer(base64.b64decode(got['rgb']), np.uint8).reshape(hh, ww, 3).astype(np.int32)
        best = 0.0
        for oy in range(-12, 13):
            for ox in range(-12, 13):
                yy, xx = tly + 16 + oy - y0, tlx + ox - x0
                if yy < 0 or xx < 0 or yy + fr.shape[0] > hh or xx + fr.shape[1] > ww:
                    continue
                sub = img[yy:yy + fr.shape[0]:2, xx:xx + fr.shape[1]:2]
                best = max(best, float((np.abs(sub - fr[::2, ::2]).max(2) <= 12).mean()))
        tiles = ''
        if LINK:
            tl = base64.b64decode(pg.evaluate('__som.tiles()') or '')
            bad = [t for t in range(0x380) if tl[t * 32:t * 32 + 32] != vr[t * 32:t * 32 + 32]]
            tiles = '  tiles %d differ%s' % (len(bad), (' (' + ' '.join('%03x' % t for t in bad[:12]) + ')') if bad else '')
            if len(tl) < 0x7000 or len(bad) > 8:
                fails.append('%s: %d tiles differ from video memory' % (st, len(bad)))
        cga = int(got['io'].split()[3])
        mist = not got['l2'] and cga & 2
        print('%-28s map %3d  io %s  layer 2 %s  agree %.3f%s%s' % (st, mp, got['io'], 'on' if got['l2'] else 'off', best, tiles,
              '  (a drifting blended layer left out by design: the game shows it, MAP doesn\'t)' if mist else ''), flush=True)
        if mist:
            continue
        scores.append(best)
        if best < 0.6:
            fails.append('%s: %.3f' % (st, best))
errs = srv.close()
mean = sum(scores) / max(1, len(scores))
print('mean %.3f over %d states%s' % (mean, len(scores), ' (the Link: tiles from the ROM)' if LINK else ''))
if mean < 0.9:
    fails.append('mean %.3f' % mean)
for e in errs:
    print('ERROR', e); fails.append(e)
print('MAPCHECK', 'FAIL: %s' % fails if fails else 'PASS')
sys.exit(1 if fails else 0)
