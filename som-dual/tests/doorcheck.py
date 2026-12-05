#!/usr/bin/env python3
"""Doors don't dim the page (Dual 0.37 / Link 0.28). The user, on Dual 0.36: "Exiting and entering an area causes the
link screen to flash the dim for a second before fixing itself".
The game runs on its own (a thread at 60 frames a second, as on a device). The party is stood on a way out in one frame
with the game held, so the page never sees it there before the game takes the door. The page (640 x 480) is sampled
every few ms (info(), and a sum of the picture above the tabs) from 1 s before the door until 1.5 s after the party is
back in hand:
  1. the quiet screen never shows (until 0.36 it showed from the first sign of the door until control came back);
  2. while the door is 'held', the picture above the tabs doesn't change, and it was drawn before the door began;
  3. once the load is over ('live'), the page has the new map, and its picture isn't the held one;
  4. within 0.6 s of the party being free again, no door: the page's own rules.
The ways out: Potos's inn (19 frames of walking in after the fade), the inn's exit pointed at 0x018 (87 frames) and at
0x157 (none), the Upper Land's edge (control taken 7 frames before the map changes), Matango and the Lofty Mountain
(72 frames). MAP and PARTY.
With the game held still:
  5. a dialogue begun ($D0 = 0x81): quiet within 0.3 s, no door; back when it ends;
  6. $D0 = 1 with no load (a chest's first step, held there): held 1.5 s at most, then the page's own rules (quiet);
  7. the map changed with no load, the game free (a test's poke; the Link: a state loaded in RetroArch): held 0.25 s
     at most, then the page's own rules, the new place drawn within 2.5 s;
  8. (the Dual) a state loaded (counted): no door.
    python3 tests/doorcheck.py [--link | --java] [--page DIR]
"""
import os, sys, threading, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import page_live_server as pls  # noqa: E402
import warp as WP  # noqa: E402

JAVA = '--java' in sys.argv
LINK = '--link' in sys.argv or JAVA
PAGE = sys.argv[sys.argv.index('--page') + 1] if '--page' in sys.argv else None
MODE = 'java' if JAVA else 'link' if LINK else 'dual'
CASES = [('1_Potos_s1', None, 'map'), ('1_Potos_s1', 0x018, 'map'), ('1_Potos_s1', 0x157, 'party'),
         ('7_The_Upper_Land_s3', None, 'map'), ('8_Matango_s1', None, 'party'), ('13_Lofty_Mountain_pt_2_s3', None, 'map')]
SNAP = ("(function () { var i = __som.info(), c = document.getElementById('c'), d = c.getContext('2d').getImageData(0, 0,"
        " c.width, c.height - 24).data, h = 0; for (var k = 0; k < d.length; k += 4) h = (h * 31 + d[k] + d[k + 1] * 3 +"
        " d[k + 2] * 7) | 0; return { quiet: i.quiet, door: i.door, drawn: i.doorDrawn, heldAt: i.heldAt, map: i.map,"
        " field: i.field, stale: i.stale, err: i.drawErr, sum: h, now: Date.now() }; })()")
fails = []


def check(ok, what):
    print(('ok   ' if ok else 'FAIL ') + '%s %s' % (MODE, what), flush=True)
    if not ok:
        fails.append(what)


srv = pls.Server(link=LINK, java=JAVA, opts={'dual_wide': 'on', 'dual_oc': 'on', 'dual_allies': 'on'}, page=PAGE)
d = srv.d


def settle(pg, tab, most=8.0):
    """The page in play at the game's map, for 0.5 s running: the field, not quiet, not stale, no door, a picture kept
    for a door. (The Link isn't told of a state load: until its next poll the page still shows the last place, calm.)"""
    pg.evaluate("__som.set('overlay', null); __som.set('tab', '%s')" % tab)
    with srv.lock:
        m = d.u16(0xDC)
    t0, calm = time.time(), None
    while time.time() - t0 < most:
        s = pg.evaluate(SNAP)
        ok = (s['map'] == m and s['field'] and not s['quiet'] and not s['stale'] and not s['door'] and not s['drawn']
              and (s['heldAt'] is None or 0 < s['now'] - s['heldAt'] < 300))    # None: a page before 0.37 (--page)
        calm = (calm or time.time()) if ok else None
        if calm and time.time() - calm >= 0.5:
            return True
        pg.wait_for_timeout(50)
    return False


def exit_cell():
    here = d.u16(0xDC)
    hp = WP.w16(0x087000 + 2 * here)
    tbase = 0xC0 - (WP.ROM[0x080000 + hp + 3] & 3)
    hx, hy = d.u16(0xE002), d.u16(0xE004)
    cells = []
    for n in (0, 1):
        base = 0x10000 + d.u16(0xC8 + 2 * n)
        mw, mh = d.u16(0xC0 + 4 * n) >> 4, d.u16(0xC2 + 4 * n) >> 4
        grid = d.peek(base, 128 * mh)
        cells += [(x, y) for y in range(mh) for x in range(mw) if grid[y * 128 + x] >= tbase]
    return min(cells, key=lambda c: (c[0] * 16 + 8 - hx) ** 2 + (c[1] * 16 + 8 - hy) ** 2) if cells else None


def game_state():
    ev, ctl, e4, e6 = d.u8(0xD0), d.u8(0xD9), d.u8(0xE4), d.u8(0xE6)
    loading = e6 != 0x0F or e4 != 1
    return {'map': d.u16(0xDC), 'ev': ev, 'loading': loading, 'free': not (ctl & 0x80) and not ev and not loading}


with srv.browser([(640, 480)]) as pages:
    pg = pages[0][2]
    for st, to, tab in CASES:
        name = '%s%s %s' % (st, ' -> %03x' % to if to is not None else '', tab.upper())
        srv.load_state(st)
        if not settle(pg, tab):
            check(False, '%s: the page never settled in play' % name)
            continue
        with srv.lock:
            here = d.u16(0xDC)
            exits = WP.trigger_doors(here)
            if to is not None:
                tgt = WP.doors_into(to)[0]
                for n in exits:
                    d.cmd('rompoke %x %s' % (0x083000 + 4 * n, ' '.join('%02x' % v for v in tgt['raw'])))
            cell = exit_cell()
        if not cell:
            check(False, '%s: no way out found' % name)
            continue
        log, stop = [], [False]

        def game():
            i = 0
            while not stop[0]:
                t0 = time.time()
                with srv.lock:
                    if i == 0:                  # on the way out and the first frame run, in one hold of the game
                        for k in range(3):
                            x, y = cell[0] * 16 + 8, cell[1] * 16 + 8
                            d.poke(0xE002 + k * 0x200, x & 255, x >> 8, y & 255, y >> 8)
                    d.run(1, 'D' if i < 4 else '')
                    g = game_state()
                g['t'] = time.time()
                log.append(g)
                i += 1
                time.sleep(max(0, 1 / 60.0 - (time.time() - t0)))
        samples = []
        t_start = time.time()
        while time.time() - t_start < 1.0:              # 1 s of play before the door, the game held still
            s = pg.evaluate(SNAP); s['t'] = time.time(); samples.append(s)
            pg.wait_for_timeout(10)
        th = threading.Thread(target=game)
        th.start()
        t_sign = time.time()
        t_free = None
        try:
            while time.time() - t_sign < 8:
                s = pg.evaluate(SNAP); s['t'] = time.time(); samples.append(s)
                if t_free is None and len(log) > 5:
                    started = [g for g in log if not g['free'] or g['map'] != here]
                    if started and log[-1]['free'] and log[-1]['map'] != here:
                        t_free = log[-1]['t']
                if t_free is not None and time.time() - t_free > 1.5:
                    break
                pg.wait_for_timeout(5)
        finally:
            stop[0] = True
            th.join()
        with srv.lock:
            for n in exits:
                d.cmd('rompoke %x %s' % (0x083000 + 4 * n, ' '.join('%02x' % v for v in WP.door(n)['raw'])))
        new = log[-1]['map']
        sign = next((g['t'] for g in log if not g['free'] or g['map'] != here), None)
        load_end = None
        for i, g in enumerate(log):
            if g['loading'] and i + 1 < len(log) and not log[i + 1]['loading']:
                load_end = log[i + 1]['t']
        if t_free is None or new == here:
            check(False, '%s: the door wasn\'t taken (map %03x, %d frames)' % (name, new, len(log)))
            continue
        quiet = [round(s['t'] - sign, 2) for s in samples if s['quiet']]
        errs = sorted(set(s['err'] for s in samples if s['err']))
        held = [s for s in samples if s['drawn'] == 'held']
        live = [s for s in samples if s['drawn'] == 'live']
        check(not quiet and not errs, '%s: %03x -> %03x, %.2f s to the load\'s end, %.2f s to control back: never quiet '
              '(%d samples; quiet at %s; errors %s)' % (name, here, new, (load_end or sign) - sign, t_free - sign, len(samples),
                                                        quiet[:6] or 'none', errs or 'none'))
        # the held picture: one, drawn in play at most 0.6 s before the page held it; the game was held still before
        # the door, so it's the picture sampled then, unless MAP's pulsing marks made those differ
        sums = sorted(set(s['sum'] for s in held))
        kept = max((s['heldAt'] for s in held), default=0) / 1000.0
        first = held[0]['t'] if held else 0
        pre = set(s['sum'] for s in samples if s['t'] < sign)
        check(held and len(sums) == 1 and 0 <= first - kept <= 0.6 and (sums[0] in pre or len(pre) > 1),
              '%s: held %d samples (%.2f s), one picture (%d), drawn %.3f s before it was held, %s' % (
                  name, len(held), (held[-1]['t'] - first) if held else 0, len(sums), first - kept,
                  'as drawn before the door' if held and sums[0] in pre else '%d pictures before the door' % len(pre)))
        arrive = t_free - (load_end or t_free)
        if arrive > 0.15:
            check(live and all(s['map'] == new for s in live) and all(s['sum'] not in sums for s in live),
                  '%s: %.2f s of walking in, drawn live %d samples, the new map %03x, not the held picture' % (
                      name, arrive, len(live), new))
        late = [round(s['t'] - t_free, 2) for s in samples if s['t'] > t_free + 0.6 and (s['door'] or s['drawn'])]
        check(not late, '%s: no door 0.6 s after control came back (%s)' % (name, late[:4] or 'none'))

    # 5-8: the game held still
    def watch(secs):
        out, t0 = [], time.time()
        while time.time() - t0 < secs:
            s = pg.evaluate(SNAP); s['t'] = time.time() - t0; out.append(s)
            pg.wait_for_timeout(10)
        return out

    srv.load_state('1_Potos_s1')
    settle(pg, 'map')
    with srv.lock:
        d.poke(0xD0, 0x81)
    w = watch(1.0)
    q = next((s['t'] for s in w if s['quiet']), None)
    check(q is not None and q <= 0.3 and all(s['quiet'] for s in w if s['t'] > 0.3) and not any(s['door'] or s['drawn'] == 'held' for s in w),
          '5 a dialogue ($D0 = 0x81): quiet from %s s, no door' % (q and round(q, 2)))
    with srv.lock:
        d.poke(0xD0, 0)
    w = watch(1.5)
    check(not w[-1]['quiet'], '5 the dialogue over: the page back (%s)' % (not w[-1]['quiet']))

    settle(pg, 'map')
    with srv.lock:
        d.poke(0xD0, 1)
    w = watch(2.3)
    held = [s['t'] for s in w if s['drawn'] == 'held']
    check(held and max(held) <= 1.65 and w[-1]['quiet'] and not w[-1]['door'],
          '6 $D0 = 1 with no load: held %s s, then quiet' % (held and round(max(held), 2)))
    with srv.lock:
        d.poke(0xD0, 0)
    watch(1.0)

    srv.load_state('1_Potos_s1')
    settle(pg, 'map')
    with srv.lock:
        m = d.u16(0xDC)
        d.poke(0xDC, 0x83, 0x00)                        # another place's number, nothing loaded
    w = watch(3.0)
    held = [s['t'] for s in w if s['drawn'] == 'held']
    back = next((s['t'] for s in w if not s['quiet'] and not s['door'] and s['map'] == 0x83 and s['t'] > 0.6), None)
    check((not held or max(held) <= 0.4) and back is not None and back <= 2.5,
          '7 the map changed with no load: held %s s, the page drawn by its own rules from %s s' % (
              held and round(max(held), 2), back and round(back, 2)))
    with srv.lock:
        d.poke(0xDC, m & 255, m >> 8)

    if not LINK:
        settle(pg, 'map')
        srv.load_state('8_Matango_s1')
        w = watch(1.5)
        check(not any(s['door'] or s['drawn'] for s in w), '8 a state loaded (counted): no door (%d samples)' % len(w))
errs = srv.close()
for e in errs:
    print('ERROR', e); fails.append(e)
fails = list(dict.fromkeys(fails))
print('DOORCHECK', MODE, 'FAIL: %d' % len(fails) if fails else 'PASS')
sys.exit(1 if fails else 0)
