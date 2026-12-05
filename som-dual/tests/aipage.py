#!/usr/bin/env python3
"""The AI card on PARTY (Dual 0.21 / Link 0.17). The user: "In DUAL only, can we have just the grid on click, removing
weapon text. Have it so you can tap and change the ai grid right there".
In the Dual's mode (N.aiSet; page_live_server's /aiset is the driver's `aiset`), at the Duo's lower screen (640 x 480)
and its side panel (277 x 468), for each hero at the Pure Land:
  1. a tap on a hero's small grid on the column (since Dual 0.29; before, anywhere on the column) opens the card: the grid, its four words, the name, the setting in words; no weapons, magic
     or way to the ACT. screen; each cell at least 14 px (30 CSS px on the Duo) and inside the card;
  2. a tap on a cell, as a finger makes it (the mouse at its middle): N.aiSet(k, cell) once, the cell gold at once, and
     after the game runs a few frames the game's own memory has it ($CC7A + k, $CC73 + k's quarter, $A257 + k) and the
     card goes on showing it from memory;
  3. a tap off the grid closes the card, and nothing is set;
  4. the Link's mode: no N.aiSet, the card as before (the words, the way to the ACT. screen), no cells.
Pictures (game art) to OUT under ..\\Renders.
    python3 tests/aipage.py OUT
"""
import os, sys, time, json
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from page_live_server import Server  # noqa: E402

OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, '..', '..', 'Renders', 'checks-0.21', 'aipage')
os.makedirs(OUT, exist_ok=True)
OPTS = {'dual_oc': 'on', 'dual_wide': 'on', 'dual_allies': 'on'}
ST = '15_Pure_Land_s1'
fails = []


def check(ok, what):
    print(('ok   ' if ok else 'FAIL ') + what, flush=True)
    if not ok:
        fails.append(what)


def geom(pg):
    return pg.evaluate("(function () { var r = document.getElementById('c').getBoundingClientRect(), i = __som.info();"
                       " return [r.left, r.top, r.width, r.height, i.W, i.H]; })()")


def click(pg, x, y):
    """A finger at page pixel (x, y): the mouse there, down and up."""
    l, t, w, h, W, H = geom(pg)
    pg.mouse.click(l + x * w / W, t + y * h / H)


def card(pg):
    return pg.evaluate('__som.ai().card')


def frames(srv, n):
    with srv.lock:
        srv.d.run(n)


def mem(srv):
    with srv.lock:
        return srv.d.peek(0xCC73, 13), srv.d.peek(0xA257, 3)


QUARTER = [0, 0, 2, 2, 0, 0, 2, 2, 1, 1, 3, 3, 1, 1, 3, 3]     # the ACT. screen's table at $C7:6D8B

print('--- the Dual', flush=True)
srv = Server(link=False, opts=OPTS)
with srv.browser([(640, 480), (277, 468)]) as pages:
    srv.load_state(ST)
    time.sleep(1.5)
    for w, h, pg in pages:
        tag = 'dual_%dx%d' % (w, h)
        pg.evaluate("__som.set('overlay', null); __som.set('sel', null); __som.set('tab', 'party')")
        pg.wait_for_timeout(500)
        for k, cell in ((1, 14), (2, 3), (0, 9), (1, 6)):
            # 1. open the card with a tap on the hero's grid (its own hit since Dual 0.29; the column's opens the stats)
            pg.evaluate("__som.set('sel', null)")
            pg.wait_for_timeout(200)
            chip = pg.evaluate('__som.ai().chips')
            r = chip.get(str(k))
            check(r is not None, '%s: hero %d has its grid on PARTY' % (tag, k))
            if not r:
                continue
            click(pg, r[0] + 2, r[1] + 2)
            pg.wait_for_timeout(300)
            c = card(pg)
            ok = c and c.get('set') and c['k'] == k and len(c.get('cells') or []) == 16
            check(bool(ok), '%s: hero %d: the tap on the grid opens the grid card' % (tag, k))
            if not ok:
                continue
            lines = c['lines']
            bad = [l for l in lines if l.startswith(('Weapons', 'Magic', 'To change it'))]
            check(not bad and all(x in lines for x in ('APPROACH', 'ATTACK', 'GUARD', 'KEEP AWAY')) and len(lines) >= 6,
                  '%s: hero %d: the grid\'s words, the name and the setting, no weapons or how-to: %s' % (tag, k, lines))
            W_, H_ = geom(pg)[4:]
            cs = c['cells'][0][2]
            check(cs >= 14 and all(0 <= x[0] and x[0] + x[2] <= W_ and 0 <= x[1] and x[1] + x[3] <= H_ for x in c['cells']),
                  '%s: hero %d: cells %d px (at least 14), all on the screen' % (tag, k, cs))
            pg.screenshot(path=os.path.join(OUT, '%s_card%d.png' % (tag, k)))
            # 2. a tap on a cell
            before = pg.evaluate('(window.__aiSets || []).length')
            x = [q for q in c['cells'] if q[4] == cell][0]
            click(pg, x[0] + x[2] / 2, x[1] + x[3] / 2)
            pg.wait_for_timeout(150)
            sets = pg.evaluate('(window.__aiSets || []).slice(%d)' % before)
            c2 = card(pg)
            check(sets == [[k, cell]] and c2 and c2['grid'] and c2['grid'][4] == cell,
                  '%s: hero %d: a tap on cell %d calls N.aiSet once (%s) and shows it gold at once (%s)' % (
                      tag, k, cell, sets, c2 and c2['grid']))
            frames(srv, 3)
            cc, a257 = mem(srv)
            check(cc[7 + k] == cell and cc[k] & 0x7F == QUARTER[cell] and a257[k] == cell,
                  '%s: hero %d: the game has it ($CC7A+k %d, quarter %d, cursor %d)' % (tag, k, cc[7 + k], cc[k], a257[k]))
            pg.wait_for_timeout(1800)                        # the page reads $CC00 again
            c3 = card(pg)
            tapped = pg.evaluate('Object.keys(__som.ai().tapped || {})')
            check(c3 and c3['grid'] and c3['grid'][4] == cell and str(k) not in tapped,
                  '%s: hero %d: the card shows cell %d from memory (%s, taps held %s)' % (tag, k, cell, c3 and c3['grid'], tapped))
            pg.screenshot(path=os.path.join(OUT, '%s_card%d_set%d.png' % (tag, k, cell)))
        # 3. a tap off the grid closes the card, nothing set
        pg.evaluate("__som.set('sel', {kind: 'ai', k: 2})")
        pg.wait_for_timeout(300)
        c = card(pg)
        before = pg.evaluate('(window.__aiSets || []).length')
        cc0 = mem(srv)
        if c:
            gx, gy, G = c['grid'][0], c['grid'][1], c['grid'][2]
            click(pg, max(2, gx - 40), gy + G + 4)              # under ATTACK: in the card, off the grid
        pg.wait_for_timeout(300)
        frames(srv, 3)
        check(card(pg) is None and pg.evaluate('(window.__aiSets || []).length') == before and mem(srv) == cc0,
              '%s: a tap off the grid closes the card and sets nothing' % tag)
    errs = list(srv.errors)                             # before the driver closes: the pages poll on till the browser does
srv.close()
check(not errs, 'the Dual: no page errors %s' % errs[:3])

print('--- the Link', flush=True)
srv = Server(link=True, opts=OPTS)
with srv.browser([(640, 480)]) as pages:
    srv.load_state(ST)
    time.sleep(1.5)
    for w, h, pg in pages:
        pg.evaluate("__som.set('overlay', null); __som.set('tab', 'party'); __som.set('sel', {kind: 'ai', k: 1})")
        pg.wait_for_timeout(500)
        c = card(pg)
        has = pg.evaluate('!!(window.Native && Native.aiSet)')
        check(c and not c.get('set') and not c.get('cells') and any(l.startswith('To change it') for l in c['lines']),
              'the Link: N.aiSet %s; the card as before, the way to the ACT. screen, no cells: %s' % (has, c and c['lines']))
        pg.screenshot(path=os.path.join(OUT, 'link_640x480_card1.png'))
    errs = list(srv.errors)
srv.close()
check(not errs, 'the Link: no page errors %s' % errs[:3])
print('AIPAGE %s' % ('PASS' if not fails else 'FAIL: %d' % len(fails)))
sys.exit(1 if fails else 0)
