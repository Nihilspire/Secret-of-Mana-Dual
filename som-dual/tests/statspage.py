#!/usr/bin/env python3
"""PARTY's stats card and the AI grid's own tap (Dual 0.29 / Link 0.22). The user: "When tapping a character card in PARTY
tab let's have it display their stats (like Strenght, Agility, ETC) AI can be a small grid icon that you tap to set, which
brings up the current ai card".
In the Dual's mode and the Link's, at the Duo's lower screen (640 x 480), the side panel (277 x 468) and since Dual 0.40 the
AYN Thor's lower screen (826 x 720: tests/thorfit.py has the card's layout and scrolling there), at four saves
(one with a fight on, where the columns can go compact), for each hero in the party, by real taps (the mouse at a page
pixel):
  1. a tap on the column away from its grid opens the stats card for that hero, and no AI card;
  2. the card's numbers are the hero's record as the game's STAT. screen reads it (RAM-MAP.md, "The status screen"):
     Strength to Wisdom +$188-$18C, Attack +$198, Hit % +$197, Defense +$1A5 (16 bits), Evade % +$1A4, Magic Def +$1A8
     (16 bits), the experience +$18D (24 bits), and the next level's need from the ROM's table at 0x104B58 less it;
     every label and number drawn, all ten stats shown, the card inside the screen;
  3. a tap on the card closes it;
  4. the grid's tap box is at least 20 x 20 page px and inside the column, the column's own tap under it everywhere else;
     a tap in the box's corner (off the grid itself) and one on the grid open the AI card (the Dual's grid card with its
     16 cells; the Link's card with the way to the ACT. screen), and no stats card;
  5. no page errors.
Pictures (game art) to OUT under ..\\Renders.
    python3 tests/statspage.py OUT [--page DIR]
"""
import os, sys, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from page_live_server import Server  # noqa: E402
from dualdrive import W  # noqa: E402

a = sys.argv[1:]
PAGE = a[a.index('--page') + 1] if '--page' in a else None
OUT = [x for i, x in enumerate(a) if not x.startswith('--') and (i == 0 or a[i - 1] != '--page')]
OUT = OUT[0] if OUT else os.path.join(HERE, '..', '..', 'Renders', 'checks-0.29', 'statspage')
os.makedirs(OUT, exist_ok=True)
OPTS = {'dual_oc': 'on', 'dual_wide': 'on', 'dual_allies': 'on'}
STATES = ['10_Kakkra_Desert_s1', '15_Pure_Land_s1', '13_Lofty_Mountain_pt_2_s3', '1_Potos_s1']
NAMES = ['Strength', 'Agility', 'Constitution', 'Intelligence', 'Wisdom', 'Attack', 'Hit %', 'Defense', 'Evade %', 'Magic Def']
ROM = open(os.path.join(W, 'rom', 'som.sfc'), 'rb').read()
fails = []


def check(ok, what):
    print(('ok   ' if ok else 'FAIL ') + what, flush=True)
    if not ok:
        fails.append(what)


def exp_for(lv):
    o = 0x104B58 + 3 * (lv - 2)
    return ROM[o] | ROM[o + 1] << 8 | ROM[o + 2] << 16


def fmt(n):
    return '{:,}'.format(n)


def record(srv, k):
    """What the game's STAT. screen shows for hero k, from the driver's memory."""
    with srv.lock:
        r = srv.d.peek(0xE000 + 0x200 * k + 0x180, 0x30)
    u16 = lambda o: r[o - 0x180] | r[o - 0x180 + 1] << 8
    stats = [r[o - 0x180] for o in (0x188, 0x189, 0x18A, 0x18B, 0x18C, 0x198, 0x197)] + [u16(0x1A5), r[0x1A4 - 0x180], u16(0x1A8)]
    lv = r[1] + 1
    exp = u16(0x18D) | r[0x18F - 0x180] << 16
    return {'stats': stats, 'exp': exp, 'next': exp_for(lv + 1) - exp if lv < 99 else None, 'lv': lv}


def geom(pg):
    return pg.evaluate("(function () { var r = document.getElementById('c').getBoundingClientRect(), i = __som.info();"
                       " return [r.left, r.top, r.width, r.height, i.W, i.H]; })()")


def click(pg, x, y):
    l, t, w, h, W_, H_ = geom(pg)
    pg.mouse.click(l + x * w / W_, t + y * h / H_)


def run(link):
    mode = 'link' if link else 'dual'
    print('--- the %s' % ('Link' if link else 'Dual'), flush=True)
    srv = Server(link=link, opts=OPTS, page=PAGE)
    seen = set()
    with srv.browser([(640, 480), (277, 468), (826, 720)]) as pages:
        for st in STATES:
            srv.load_state(st)
            time.sleep(1.5)
            for w, h, pg in pages:
                tag = '%s %s %dx%d' % (mode, st, w, h)
                pg.evaluate("__som.set('overlay', null); __som.set('sel', null); __som.set('tab', 'party')")
                pg.wait_for_timeout(400)
                joined = pg.evaluate('__som.S.chars ? __som.S.chars.map(function (c) { return c.joined; }) : []')
                W_, H_ = geom(pg)[4:]
                for k in range(3):
                    if not (k < len(joined) and joined[k]):
                        continue
                    pg.evaluate("__som.set('sel', null)")
                    pg.wait_for_timeout(150)
                    s0 = pg.evaluate('__som.stats()')
                    col = s0['cols'].get(str(k))
                    if not col:
                        check(False, '%s: hero %d has a column' % (tag, k)); continue
                    seen.add(col[4])
                    # 1. a tap on the column away from the grid: its left bottom corner
                    cx, cy = col[0] + 10, col[1] + col[3] - 6
                    where = pg.evaluate('__som.hitAt(%f, %f)' % (cx, cy))
                    click(pg, cx, cy)
                    pg.wait_for_timeout(250)
                    s = pg.evaluate('__som.stats()'); c = s['card']
                    aic = pg.evaluate('__som.ai().card')
                    check(c is not None and c['k'] == k and aic is None,
                          '%s: hero %d: a tap on the %s column (%s) opens the stats card and no AI card' % (tag, k, col[4], where))
                    if not c:
                        continue
                    # 2. the numbers
                    rec = record(srv, k)
                    vals = c['values']
                    check(vals['stats'] == rec['stats'] and vals['exp'] == rec['exp'] and vals['next'] == rec['next'],
                          '%s: hero %d: the numbers are the record\'s: %s, exp %s, next %s' % (tag, k, vals['stats'], vals['exp'], vals['next']))
                    lines = c['lines']
                    shown = all(n in lines for n in NAMES) and all(str(v) in lines for v in rec['stats'])
                    foot = fmt(rec['exp']) in lines and (rec['next'] is None or fmt(rec['next']) in lines)
                    bx, by, bw, bh = c['box']
                    check(shown and 0 <= bx and bx + bw <= W_ and 0 <= by and by + bh <= H_ and ('Level %d' % rec['lv']) in lines,
                          '%s: hero %d: all ten stats drawn (%s, %d rows), the level, the card inside the screen%s' % (
                              tag, k, 'two columns' if c['two'] else 'one column', c['rows'], '' if foot else ' (the experience left off: short pane)'))
                    if (w, h) == (640, 480):
                        check(foot and c['two'], '%s: hero %d: two columns and the experience on the Duo\'s lower screen' % (tag, k))
                    pg.screenshot(path=os.path.join(OUT, '%s_%s_%dx%d_stats%d.png' % (mode, st, w, h, k)))
                    # 3. a tap on the card closes it
                    click(pg, bx + bw / 2, by + bh / 2)
                    pg.wait_for_timeout(250)
                    check(pg.evaluate('__som.stats().card') is None, '%s: hero %d: a tap on the card closes it' % (tag, k))
                    # 4. the grid's own tap
                    ai = pg.evaluate('__som.ai()')
                    box, chip = ai['hits'].get(str(k)), ai['chips'].get(str(k))
                    if not chip:
                        check(False, '%s: hero %d: the grid drawn on the column' % (tag, k)); continue
                    inside = box and box[0] >= col[0] and box[0] + box[2] <= col[0] + col[2] and box[1] >= col[1] and box[1] + box[3] <= col[1] + col[3]
                    check(box and box[2] >= 20 and box[3] >= 20 and inside,
                          '%s: hero %d: the grid\'s tap box %s (the grid %s) at least 20 x 20, inside the column %s' % (tag, k, box, chip[:4], col[:4]))
                    for px, py, what in ((box[0] + 2, box[1] + 2, 'the box\'s corner'), (chip[0] + chip[2] / 2, chip[1] + chip[3] / 2, 'the grid')):
                        pg.evaluate("__som.set('sel', null)")
                        pg.wait_for_timeout(150)
                        click(pg, px, py)
                        pg.wait_for_timeout(250)
                        aic = pg.evaluate('__som.ai().card'); sc = pg.evaluate('__som.stats().card')
                        ok = aic is not None and aic['k'] == k and sc is None and (
                            (aic.get('set') and len(aic.get('cells') or []) == 16) if not link
                            else any(l.startswith('To change it') for l in aic['lines']))
                        check(bool(ok), '%s: hero %d: a tap on %s opens the AI card (%s), no stats card' % (
                            tag, k, what, aic and ('grid' if aic.get('set') else aic['lines'][:2])))
                    pg.screenshot(path=os.path.join(OUT, '%s_%s_%dx%d_ai%d.png' % (mode, st, w, h, k)))
                    pg.evaluate("__som.set('sel', null)")
        errs = list(srv.errors)
    srv.close()
    check(not errs, 'the %s: no page errors %s' % (mode, errs[:3]))
    print('   columns seen: %s' % sorted(seen), flush=True)


run(False)
run(True)
print('STATSPAGE %s' % ('PASS' if not fails else 'FAIL: %d' % len(fails)))
sys.exit(1 if fails else 0)
